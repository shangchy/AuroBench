# 17 新規 Harness 運用手順書

> 目標：**まったく新しい harness**（新しい agent CLI、新しいモデル呼び出しプロトコル、または新しい実行/検証方式）を AuraBench 評価フレームワークに組み込み、Web コンソールから選択できるようにする。
> 対象コード：`console/backend/app/services/eval_runner.py`、`console/backend/app/api/v1/`、`console/backend/app/core/config.py`、`console/backend/app/models/__init__.py`。

---

## 0. まずどのタイプに該当するかを判断する

現在フレームワークには 3 種類の「harness」形式があり、組み込み方が異なる：

| タイプ | 特徴 | 例 | コード変更の要否 |
|---|---|---|---|
| **A. コマンド型 harness（bench 検証のみ）** | 指定コマンドでタスクを実行でき、成果物は `verify`（pytest/verify スクリプト）で判定；steps/tokens を気にしない | opencode で C 軸のコード bench を実行 | **通常 0 行**（タスクデータのみ変更） |
| **B. コマンド型 harness（出力解析が必要）** | steps/tokens/cost/completed を集計したい、またはタスクに `verify` がなく出力から回答を取得する | opencode NDJSON、dsh `--json` | 解析関数 1 個 + 分岐 1 個を追加（~40–80 行） |
| **C. テキストプロトコルバックエンド** | HTTP/API で直接対話するモデルサービス（ollama でも OpenAI 互換でもない） | プライベート推論ゲートウェイ | `_generate_xxx` を追加 + backend を登録（~30–60 行） |

> 判断の合言葉：**コマンドラインエージェントがある → A/B；モデル API である → C；bench 判定だけ → A。**

---

## 1. 共通の前提（3 タイプいずれも必要）

1. **評価マシンに harness をインストール**し、コマンドラインから直接実行できること（`myagent --version` が正常動作）。インストール手順を `scripts/deploy.sh`、`scripts/wsl/wsl_setup.sh`、`scripts/deploy.bat`（または運用スクリプト）に追記する。
2. **モデルルーティング**：コマンド型 harness は通常 `--model litellm/{model}` で LiteLLM ゲートウェイを経由する；この harness が `settings.LITELLM_BASE_URL` を指定できることを確認する（デフォルトは `scripts/gateway/litellm_config.yaml` を参照）。環境変数を使う場合は §4 のプレースホルダ置換の説明を参照。
3. **bench ディレクトリは必ず git に含める**：コマンド型タスクの実行前に `git checkout -- .` でリセットされるため、**未コミットのファイルは正しくリセットされない**。新規 bench リポジトリは `git add` してコミットすること。
4. モデル設定の取得元を把握する：Web「モデル」ページ → DB テーブル `model_configs`（`name / model_id / backend / api_base / input_price / output_price`）、評価時は `name` で選択される。

---

## 2. 方案 A：コマンド型 harness（bench 検証のみ、最も簡単）

**コード変更は一切不要**、タスクデータのみ設定する：

```json
{
  "id": "H-04",
  "type": "code",
  "difficulty": "medium",
  "prompt": "修复 solution.py 中的 add 函数，使 pytest 通过。",
  "harness": "myagent",
  "command": ["myagent", "run", "--model", "litellm/{model}", "{prompt}"],
  "cwd": "D:\\workspace\\ttt\\_gencoderepo\\harness\\bench\\h01_01_add",
  "verify": ["python", "-m", "pytest", "-q"],
  "timeout_min": 10
}
```

- `{prompt}`、`{model}` は `_run_command_task` によりタスクのプロンプトと実際のモデル名に自動置換される。
- 判定：コマンド成功（`returncode==0` または完了イベント）+ 失敗シグナルなし → `verify` を実行し、`exit 0` の場合のみ成功とする。
- 制約：`steps/tokens/cost` は 0 と記録される（出力が opencode JSON 形式でない場合）；成功率の判定には影響しない。

---

## 3. 方案 B：コマンド型 harness（出力解析が必要）

仮に新 agent `myagent` が NDJSON を出力する例とする（`{"type":"status"/"text"/"final", ...}`）。

### 3.1 解析関数の追加

`console/backend/app/services/eval_runner.py` の `_parse_dsh_events` 付近に追加する（`_parse_dsh_events` をコピーしてフィールドを変更）：

```python
def _parse_myagent_events(stdout: str) -> dict[str, Any]:
    """解析 myagent 的 NDJSON 事件，提取 steps/tokens/completed/answer。"""
    steps = 0
    tokens_in = tokens_out = 0
    completed = False
    texts: list[str] = []
    ctx: dict[str, int] = {}
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        t = obj.get("type")
        if t:
            ctx[t] = ctx.get(t, 0) + 1
        if t == "step":
            steps += 1
        elif t == "usage":
            tokens_in += int(obj.get("input_tokens") or 0)
            tokens_out += int(obj.get("output_tokens") or 0)
        elif t == "done":
            completed = bool(obj.get("completed"))
        elif t == "text":
            txt = str(obj.get("text") or "").strip()
            if txt:
                texts.append(txt)
    return {
        "steps": steps, "tokens_in": tokens_in, "tokens_out": tokens_out,
        "completed": completed, "answer": "\n".join(texts).strip(),
        "context": ctx,
    }
```

> 出力規約の推奨：返却辞書は少なくとも `steps / tokens_in / tokens_out / completed / answer / context` を含む（`cost` を追加してもよい）。
> harness に JSON イベントがなくプレーンテキストのみの場合は、最も簡素な解析を書けばよい：`completed=True, answer=stdout.strip()`、その他は 0。

### 3.2 `_run_command_task` に分岐を追加

`_run_command_task` 内の既存の `if harness == "dsh": ... else: ...` の箇所に分岐を追加する：

```python
    if harness == "dsh":
        ev = _parse_dsh_events(r.stdout or "")
        answer = ev["answer"]
    elif harness == "myagent":
        ev = _parse_myagent_events(r.stdout or "")
        answer = ev["answer"]
    else:
        ev = _parse_command_events(r.stdout or "")
        answer = _extract_opencode_text(r.stdout or "")
```

その他のロジック（`_detect_command_failure`、`ok` 判定、`verify` 実行）は変更せずそのまま再利用できる。

### 3.3 （任意）失敗シグナルキーワードの補充

この harness に特有のエラー/聞き返し文言がある場合、`_detect_command_failure` のキーワードリストに追加して、成功と誤判定されるのを防ぐ：

```python
    for kw in ("permission", "rejected", "denied", "auto-reject", "请提供", "无法提供", "不能提供"):
        ...
    for kw in ("failed", "error:", "exception", "traceback", "syntax error", "失败", "错误"):
        ...
```

### 3.4 タスクデータ

```json
{
  "id": "H-04",
  "type": "general",
  "harness": "myagent",
  "command": ["myagent", "run", "--json", "--model", "litellm/{model}", "{prompt}"],
  "verify": [],
  "expected": ["答案关键词"],
  "timeout_min": 10
}
```

- `verify` がある場合：verify を基準とする（方案 A と同じ）。
- `verify` がない場合：`expected` のキーワード検証を行う（`answer` は解析関数から得る）；どちらもない場合は `format_error` と判定される。

---

## 4. 方案 C：テキストプロトコルバックエンド（新しいモデル呼び出し方式）

### 4.1 生成関数の追加

`_generate_openai` を参照して `eval_runner.py` に追加する：

```python
def _generate_mybackend(client, model, prompt, params, api_base, api_key=None):
    url = f"{api_base.rstrip('/')}/v1/infer"
    payload = {"model": model, "input": prompt,
               "max_tokens": params.get("num_predict"),
               "temperature": params.get("temperature")}
    t0 = time.time()
    resp = client.post(url, json=payload, timeout=settings.EVAL_TIMEOUT_SECONDS)
    resp.raise_for_status()
    data = resp.json()
    meta = {
        "latency_ms": round((time.time() - t0) * 1000),
        "tokens_in": int((data.get("usage") or {}).get("input_tokens") or 0),
        "tokens_out": int((data.get("usage") or {}).get("output_tokens") or 0),
    }
    return _clean(str(data.get("output") or "")), meta
```

### 4.2 `_generate` に backend を登録

```python
OPENAI_BACKENDS = {"openai", "openai_chat", "litellm", "saas", "vllm"}

def _generate(client, model, prompt, params, cfg=None):
    cfg = cfg or {}
    backend = cfg.get("backend") or "ollama_chat"
    api_base = cfg.get("api_base") or None
    model_id = cfg.get("model_id") or model
    if backend == "mybackend" and api_base:
        return _generate_mybackend(client, model_id, prompt, params, api_base, cfg.get("api_key"))
    if backend in OPENAI_BACKENDS and api_base:
        return _generate_openai(...)
    return _generate_ollama(...)
```

### 4.3 Web コンソールでモデルを登録

「モデル」ページで新規作成：`name`（表示名）、`model_id`（バックエンドのモデル ID）、`backend=mybackend`、`api_base=...`。

> 注意：`ModelConfig` には現在 **`api_key` フィールドがない**ため、OpenAI 互換バックエンドはグローバルな `settings.LITELLM_MASTER_KEY` を使用する。新バックエンドに独立した key が必要な場合は、`models.ModelConfig` + `models.py`（schema）にフィールドを追加してマイグレーションするか、環境変数を使う。

### 4.4 （任意）タスク側の profile

このバックエンドをコマンドライン profile 経由でも使う場合（`--patch` のように）、タスクの `command` にパラメータを直接書けば追加コードは不要。

---

## 5. タスクデータの定義と登録

1. **タスクを定義**：タスク JSON のフィールド仕様は `docs/05_评测方法及打分规则.md` を参照（`id/type/difficulty/prompt/expected/verify/command/cwd/harness/timeout_min/match/judge`）。
2. **データセットを登録**（2 通りのいずれか）：
   - **Web コンソール**：データセットページ → 新規/編集 → 「タスク（JSON 配列）」に自分のタスクを追加 → 保存（保存時に重複 ID 検証 E-02 が行われる）。
   - **スクリプト**：`console/backend/app/data/validation_datasets.py` にタスクを追記（または独立した `manifest.json`）、その後実行：
     ```bash
     cd scripts
     python register_validation.py      # 验证集
     # 或
     python register_corpus.py          # 140 语料
     ```
3. **bench ディレクトリ**：`_gencoderepo/` 下の対応位置に配置し git にコミットする（`git checkout -- .` によるリセットを保証するため）。

---

## 6. バージョンベースライン / 証跡チェーン（任意の拡張）

- 証跡は `export_evidence` が統一的にエクスポートする：`runs.jsonl`、`events/*.jsonl`、`manifest.json`、`summary.md`。
- `manifest.baseline` は現在 `opencode_version / ollama_version` を記録する。新 harness のバージョンも記録したい場合は、`eval_runner.py` に追加する：
  ```python
  def _get_myagent_version():
      try:
          return _run_subprocess(["myagent", "--version"], 10).stdout.strip()
      except Exception:
          return None
  ```
  そして `manifest["baseline"]` に 1 項目追加する。

---

## 7. 検証と回帰（リリース前に必ず実施）

1. **解析のセルフテスト**：固定の出力サンプルを `_parse_myagent_events` に渡し、`steps/tokens/completed/answer` が正しいことを確認する。
2. **単一タスクのスモークテスト**：コンソールで小さなデータセット（1 タスク）を作成し、モデル 1 個のみ、`repeats=1` で 1 回評価を実行し、次を確認する：
   - タスクの `status=success/fail` が期待どおりか；
   - `runs.jsonl` / `events/` に出力が確認できるか；
   - `manifest.json` にベースライン情報があるか。
3. **失敗パス**：意図的に harness をエラー/拒否させ、`_detect_command_failure` が `fail` と判定できる（成功と誤判定しない）ことを確認する。
4. **再現性**：同一タスクを `repeats=3` で実行し、bench のリセットが正常に機能する（前回の変更に汚染されない）ことを確認する。
5. **回帰**：既存の `pytest` と既存 harness（opencode/dsh）のタスクを実行し、既存フローを壊していないことを確認する：
   ```bash
   cd console/backend && python -m pytest tests/ -q
   ```

---

## 8. デプロイ / 運用上の注意事項

- 新 harness のインストール依存をデプロイスクリプト（`deploy.sh` / `wsl_setup.sh` / `deploy.bat`）に書き込み、デプロイ手順書 `docs/部署包/` に 1 節追加する。
- コマンド型 harness は実行マシンから LiteLLM（`LITELLM_BASE_URL`）とモデルにアクセスできる必要がある；オフライン環境では事前にイメージ/モデルを取得しておく。
- harness がファイルを書き込む/リポジトリを変更する場合は、必ず**独立した bench ディレクトリ**で実行し、そのディレクトリが git のトラッキング対象であることを保証してリセットできるようにする。
- この harness のセキュリティ境界（任意のコマンドを実行しうる）を記録する；正式な評価は管理されたマシン/コンテナ内で実行することを推奨する。

---

## 9. トラブルシューティング

| 現象 | 調査の方向 |
|---|---|
| コマンド型タスクが `success` だが結果が誤り | `verify` が不足していないか；`_detect_command_failure` がこの harness のエラー文言を漏らしていないか |
| `answer` が空 / `steps=0` | 解析関数が出力形式にマッチしていない；まず実際の stdout を 1 部取得してフィールドと照合する |
| `tokens/cost` が 0 | 解析関数が usage を取得していない；または harness の出力にこれらフィールドが含まれない（致命ではない） |
| 毎回の結果が前回の影響を受ける | bench ディレクトリが git に含まれず、`git checkout -- .` によるリセットが失効している |
| 新バックエンドで 401/500 | `api_key`（グローバル `LITELLM_MASTER_KEY`）または `api_base` の設定誤り；評価マシンのログを確認する |
| 評価ページで新モデルが選択できない | モデル設定の保存に失敗、または `status` が未启用；`model_configs` テーブルを確認する |

---

## 10. エンドツーエンドの例（`myagent` を組み込むと仮定）

1. 評価マシンにインストール：`npm i -g myagent`（または該当する方法）、`myagent --version` が正常。
2. コード：§3.1 に従い `_parse_myagent_events` を追加、§3.2 に従い `_run_command_task` に `elif harness == "myagent"` を追加。
3. bench ディレクトリとコードをコミット：`git add` して push。
4. コンソールでタスクを作成（§3.4）→ データセットに保存。
5. コンソールの評価ページ：そのデータセット + 対象モデル + `repeats=1` を選択 → 実行。
6. 証跡 `evidence/eval_<id>/` を確認：`runs.jsonl`、`manifest.json` が完全であることを確認。
7. `pytest` の回帰が通ったら、リリース。

---

## 付：変更箇所クイックリファレンス

| ファイル | 変更時期 | 変更内容 |
|---|---|---|
| `console/backend/app/services/eval_runner.py` | B/C タイプ | `_parse_xxx_events` + `_run_command_task` 分岐を追加；または `_generate_xxx` + `_generate` 分岐；任意で `_detect_command_failure`/`_get_xxx_version` |
| `console/backend/app/models/__init__.py` + `api/v1/models.py` | 新バックエンドに独立した `api_key` が必要な場合のみ | `ModelConfig` にフィールドを追加 |
| タスクデータセット（Web または `validation_datasets.py`） | すべてのタイプ | タスクの `command/harness/verify/expected` を定義し、`register_*.py` で登録 |
| `scripts/deploy.*`、`docs/部署包/` | すべてのタイプ | harness のインストールと設定を追加 |
| `_gencoderepo/**`（bench） | A/B タイプ | 固定の初期コードを配置し git にコミット（リセット用） |
