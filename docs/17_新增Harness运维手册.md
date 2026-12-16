# 17 新增 Harness 运维手册

> 目标：把一种**全新的 harness**（新的 agent CLI、新的模型调用协议、或新的执行/校验方式）接入 AuraBench 评测框架，并能在 Web 控制台选用。
> 适用代码：`console/backend/app/services/eval_runner.py`、`console/backend/app/api/v1/`、`console/backend/app/core/config.py`、`console/backend/app/models/__init__.py`。

---

## 0. 先判断你属于哪一类

当前框架里有三类「harness」形态，接入方式不同：

| 类型 | 特征 | 例子 | 是否需改代码 |
|---|---|---|---|
| **A. 命令式 harness（仅 bench 校验）** | 给定命令能跑任务、产物由 `verify`（pytest/verify 脚本）判定；不关心 steps/tokens | opencode 跑 C 轴代码 bench | **通常 0 行**（只改任务数据） |
| **B. 命令式 harness（需解析输出）** | 想统计 steps/tokens/cost/completed，或任务无 `verify` 需从输出取答案 | opencode NDJSON、dsh `--json` | 需加 1 个解析函数 + 1 个分支（~40–80 行） |
| **C. 文本协议后端** | 走 HTTP/API 直接对话的模型服务（非 ollama、非 OpenAI 兼容） | 私有推理网关 | 需加 `_generate_xxx` + 注册 backend（~30–60 行） |

> 判断口诀：**有命令行 agent → A/B；是模型 API → C；只做 bench 判定 → A。**

---

## 1. 通用前置（三类都要做）

1. **在评测机安装 harness**，确保命令行可直接运行（`myagent --version` 正常）。把安装步骤补进 `scripts/deploy.sh`、`scripts/wsl/wsl_setup.sh`、`scripts/deploy.bat`（或运维脚本）。
2. **模型路由**：命令式 harness 一般通过 `--model litellm/{model}` 走 LiteLLM 网关；确认该 harness 能指向 `settings.LITELLM_BASE_URL`（默认见 `scripts/gateway/litellm_config.yaml`）。若用环境变量，见 §4 的占位替换说明。
3. **bench 目录必须纳入 git**：命令式任务执行前会 `git checkout -- .` 复位，**未提交的文件不会被正确复位**。新增的 bench 仓库要 `git add` 提交。
4. 知道你的模型配置来源：Web「模型」页 → DB 表 `model_configs`（`name / model_id / backend / api_base / input_price / output_price`），评测时按 `name` 选择。

---

## 2. 方案 A：命令式 harness（仅 bench 校验，最省事）

**不做任何代码改动**，只配置任务数据：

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

- `{prompt}`、`{model}` 会被 `_run_command_task` 自动替换为任务提示与实际模型名。
- 判定：命令成功（`returncode==0` 或完成事件）+ 无失败信号 → 执行 `verify`，`exit 0` 才算成功。
- 局限：`steps/tokens/cost` 会记为 0（若输出非 opencode JSON 格式）；不影响成功率判定。

---

## 3. 方案 B：命令式 harness（需要解析输出）

以假设的新 agent `myagent` 输出 NDJSON 为例（`{"type":"status"/"text"/"final", ...}`）。

### 3.1 新增解析函数

在 `console/backend/app/services/eval_runner.py` 里、`_parse_dsh_events` 附近新增（照抄 `_parse_dsh_events` 改字段）：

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

> 输出约定建议：返回字典至少含 `steps / tokens_in / tokens_out / completed / answer / context`（可加 `cost`）。
> 若你的 harness 没有 JSON 事件、只有纯文本，可写最简解析：`completed=True, answer=stdout.strip()`，其余为 0。

### 3.2 在 `_run_command_task` 加分支

在 `_run_command_task` 里现有的 `if harness == "dsh": ... else: ...` 处增加分支：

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

其余逻辑（`_detect_command_failure`、`ok` 判定、`verify` 执行）保持不变即可复用。

### 3.3 （可选）补充失败信号关键字

若该 harness 有特有报错/反问文案，在 `_detect_command_failure` 的关键字列表里补充，避免误判成功：

```python
    for kw in ("permission", "rejected", "denied", "auto-reject", "请提供", "无法提供", "不能提供"):
        ...
    for kw in ("failed", "error:", "exception", "traceback", "syntax error", "失败", "错误"):
        ...
```

### 3.4 任务数据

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

- 若有 `verify`：以 verify 为准（同方案 A）。
- 若无 `verify`：走 `expected` 关键词校验（`answer` 来自你的解析函数）；两者都无则判 `format_error`。

---

## 4. 方案 C：文本协议后端（新增模型调用方式）

### 4.1 新增生成函数

参照 `_generate_openai` 在 `eval_runner.py` 增加：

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

### 4.2 在 `_generate` 注册 backend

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

### 4.3 在 Web 控制台登记模型

「模型」页新建：`name`（显示名）、`model_id`（后端模型 ID）、`backend=mybackend`、`api_base=...`。

> 注意：`ModelConfig` 目前**没有 `api_key` 字段**，OpenAI 兼容后端用全局 `settings.LITELLM_MASTER_KEY`。若新后端需要独立 key，需要在 `models.ModelConfig` + `models.py`（schema）里加字段并迁移，或走环境变量。

### 4.4 （可选）任务侧的 profile

若该后端也通过命令行 profile 使用（像 `--patch`），可在任务的 `command` 中直接写死参数，无需额外代码。

---

## 5. 任务数据定义与注册

1. **定义任务**：任务 JSON 字段规范见 `docs/05_评测方法及打分规则.md`（`id/type/difficulty/prompt/expected/verify/command/cwd/harness/timeout_min/match/judge`）。
2. **注册数据集**（两种方式任选）：
   - **Web 控制台**：数据集页 → 新建/编辑 → 在「任务（JSON 数组）」里加入你的任务 → 保存（保存时会做重复 ID 校验 E-02）。
   - **脚本**：在 `console/backend/app/data/validation_datasets.py` 追加任务（或独立 `manifest.json`），然后运行：
     ```bash
     cd scripts
     python register_validation.py      # 验证集
     # 或
     python register_corpus.py          # 140 语料
     ```
3. **bench 目录**：放 `_gencoderepo/` 下对应位置并在 git 提交（保证 `git checkout -- .` 可复位）。

---

## 6. 版本基线 / 证据链（可选增强）

- 证据由 `export_evidence` 统一导出：`runs.jsonl`、`events/*.jsonl`、`manifest.json`、`summary.md`。
- `manifest.baseline` 目前记录 `opencode_version / ollama_version`。若希望记录新 harness 版本，在 `eval_runner.py` 增加：
  ```python
  def _get_myagent_version():
      try:
          return _run_subprocess(["myagent", "--version"], 10).stdout.strip()
      except Exception:
          return None
  ```
  并在 `manifest["baseline"]` 里加一项。

---

## 7. 验证与回归（上线前必做）

1. **解析自测**：用固定输出样本喂给 `_parse_myagent_events`，确认 `steps/tokens/completed/answer` 正确。
2. **单任务冒烟**：在控制台建一个小数据集（1 个任务），只选 1 个模型、`repeats=1`，跑一次评测，检查：
   - 任务 `status=success/fail` 是否符合预期；
   - `runs.jsonl` / `events/` 里能看到输出；
   - `manifest.json` 有基线信息。
3. **失败路径**：故意让 harness 报错/被拒，确认 `_detect_command_failure` 能判 `fail`（而不是误判成功）。
4. **可复现**：同一任务跑 `repeats=3`，确认 bench 复位正常（结果不被上一次改动污染）。
5. **回归**：跑既有 `pytest` 与一个已存在的 harness（opencode/dsh）任务，确认没破坏原流程：
   ```bash
   cd console/backend && python -m pytest tests/ -q
   ```

---

## 8. 部署 / 运维注意事项

- 新 harness 的安装依赖写进部署脚本（`deploy.sh` / `wsl_setup.sh` / `deploy.bat`），部署手册 `docs/部署包/` 补一节。
- 命令式 harness 在执行机上需能访问 LiteLLM（`LITELLM_BASE_URL`）与模型；离线环境需预先拉好镜像/模型。
- 若 harness 会写文件/改仓库，务必在**独立 bench 目录**运行，并保证该目录在 git 跟踪中以便复位。
- 记录该 harness 的安全边界（可能执行任意命令）；正式评测建议在受控机器/容器内运行。

---

## 9. 故障排查

| 现象 | 排查方向 |
|---|---|
| 命令式任务 `success` 但结果不对 | 是否缺 `verify`；`_detect_command_failure` 是否漏了该 harness 的报错词 |
| `answer` 为空 / `steps=0` | 解析函数没匹配到输出格式；先抓一份真实 stdout 对照字段 |
| `tokens/cost` 为 0 | 解析函数未取 usage；或 harness 输出不含这些字段（不致命） |
| 每次结果都受上次影响 | bench 目录未纳入 git，`git checkout -- .` 复位失效 |
| 新后端 401/500 | `api_key`（全局 `LITELLM_MASTER_KEY`）或 `api_base` 配错；查看评测机日志 |
| 评测页选不到新模型 | 模型配置未保存成功或 `status` 未启用；检查 `model_configs` 表 |

---

## 10. 端到端示例（假设接入 `myagent`）

1. 评测机安装：`npm i -g myagent`（或对应方式），`myagent --version` 正常。
2. 代码：按 §3.1 加 `_parse_myagent_events`，按 §3.2 在 `_run_command_task` 加 `elif harness == "myagent"`。
3. 提交 bench 目录与代码：`git add` 并 push。
4. 控制台建任务（§3.4）→ 保存到数据集。
5. 控制台评测页：选该数据集 + 目标模型 + `repeats=1` → 运行。
6. 查看证据 `evidence/eval_<id>/`：确认 `runs.jsonl`、`manifest.json` 完整。
7. 回归 `pytest` 通过，上线。

---

## 附：改动点速查

| 文件 | 何时改 | 改什么 |
|---|---|---|
| `console/backend/app/services/eval_runner.py` | B/C 类 | 加 `_parse_xxx_events` + `_run_command_task` 分支；或 `_generate_xxx` + `_generate` 分支；可选 `_detect_command_failure`/`_get_xxx_version` |
| `console/backend/app/models/__init__.py` + `api/v1/models.py` | 仅当新后端需独立 `api_key` | 给 `ModelConfig` 加字段 |
| 任务数据集（Web 或 `validation_datasets.py`） | 所有类 | 定义任务 `command/harness/verify/expected`，并 `register_*.py` 注册 |
| `scripts/deploy.*`、`docs/部署包/` | 所有类 | 加入 harness 安装与配置 |
| `_gencoderepo/**`（bench） | A/B 类 | 放固定初始代码并 git 提交（供复位） |
