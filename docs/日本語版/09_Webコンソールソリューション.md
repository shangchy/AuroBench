# 09 Web 管理コンソールソリューションとアーキテクチャ設計

> エンタープライズ向け LLM 管理コンソール（AuroBench Console）のソリューション、アーキテクチャ、詳細設計。技術スタック確定済み：React + FastAPI + PostgreSQL + Docker。

## 1. プロジェクト概要

「モデル接続、MCP 接続、スクリプト実行、モデル評価、データセット管理、評価基準、ユーザー、権限、アクセス制御、アクセスログ、操作ログ」を 1 つのエンタープライズ向け Web コンソールに統合し、可視化・監査可能・拡張可能な管理能力を提供する。

**目標**：
- ローカル/クラウドモデル、MCP、評価スクリプトの統合管理
- エンタープライズセキュリティ：JWT + RBAC + API Key + 二重ログ（アクセス/操作）
- 展開可能：Docker Compose でワンクリック起動、PostgreSQL 独立データレイヤー

## 2. 全体アーキテクチャ

```
┌────────────────────────────────────────────────────────────┐
│              前端 SPA（React 18 + TS + Ant Design）          │
│ ログイン · ダッシュボード · モデル · MCP · スクリプト · 評価 ·  │
│ データセット · 基準 · ユーザー · 権限 · ログ                   │
└──────────────────────────┬─────────────────────────────────┘
                           │ HTTPS（Nginx）+ JWT
┌──────────────────────────▼─────────────────────────────────┐
│                  バックエンド API（FastAPI、レイヤー構成）    │
│  Controller 層 → Service 層 → Repository 層 → ORM           │
│  認証ミドルウェア · RBAC 認可 · 監査ログ · 例外処理            │
└──────────────┬───────────────────────────┬──────────────────┘
               │ SQLAlchemy                │ HTTP/サブプロセス
        ┌──────▼──────────┐        ┌───────▼──────────────────┐
        │  PostgreSQL     │        │  外部システム統合         │
        │ （WSL ビルド）   │        │  LiteLLM · ollama · MCP   │
        └─────────────────┘        │  scripts/eval · promptfoo │
                                   │  browser-use             │
                                   └──────────────────────────┘
```

## 3. 技術選定（確定済み）

| レイヤー | 選定 | バージョン | 説明 |
|----|------|------|------|
| フロントエンドフレームワーク | React + TypeScript | 18.x | エンタープライズ向け SPA |
| UI コンポーネント | Ant Design | 5.x | エンタープライズ向けコンポーネントライブラリ |
| フロントエンドビルド | Vite | 5.x | 高速ビルド |
| 状態管理 | Zustand | 4.x | 軽量状態管理 |
| バックエンドフレームワーク | FastAPI | 0.11x | 非同期 API |
| ORM | SQLAlchemy 2.x + Alembic | 2.x | モデル + マイグレーション |
| データベース | PostgreSQL | 16.x | WSL 内ビルド |
| 認証 | JWT（python-jose）+ bcrypt | — | ステートレス認証 |
| 展開 | Docker Compose + Nginx | — | コンテナ化 |

## 4. プロジェクト構成（Monorepo）

```
aurbench-console/
├── backend/                    # バックエンド
│   ├── app/
│   │   ├── main.py             # FastAPI エントリ
│   │   ├── core/               # 設定、セキュリティ、依存
│   │   ├── api/v1/             # Controller 層（ルーティング）
│   │   ├── services/           # Service 層（業務ロジック、eval_runner 評価エンジン含む）
│   │   ├── repositories/       # Repository 層（データアクセス）
│   │   ├── models/             # ORM モデル
│   │   ├── schemas/            # Pydantic Schema
│   │   └── data/               # 内蔵データ（デフォルト評価問題集）
│   ├── alembic/                # データベースマイグレーション
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # フロントエンド
│   ├── src/
│   │   ├── api/                # リクエストラッパー
│   │   ├── layouts/            # レイアウト
│   │   ├── pages/              # ページ（11 モジュール）
│   │   ├── router/             # ルーティング + 権限ガード
│   │   ├── store/              # Zustand 状態
│   │   ├── components/         # 汎用コンポーネント
│   │   └── types/              # TS 型
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── nginx/                      # リバースプロキシ
├── docker-compose.yml
└── README.md
```

## 5. バックエンドアーキテクチャ設計

### 5.1 レイヤー構成（Controller → Service → Repository）

```
api/v1/（ルーティング、パラメータ検証 + 認可のみ） → services/（業務ロジック） → repositories/（SQL） → models/（ORM）
```

- **Controller 層**：リクエスト受付、検証、認可、Service 呼び出し、レスポンス返却。
- **Service 層**：業務ルール、トランザクション、Repository を跨ぐ編成。
- **Repository 層**：データベース操作をカプセル化し、ORM と分離。
- **依存注入**：FastAPI `Depends` により Service/Repository を注入。

### 5.2 認証と認可

- **ログイン**：ユーザー名 + パスワード → bcrypt 検証 → JWT（access + refresh）発行。
- **認可ミドルウェア**：`Authorization: Bearer <token>` を検証し、ユーザー識別子を解決。
- **RBAC**：ミドルウェアが「ユーザー → ロール → 権限」に基づき API 権限を検証。

### 5.3 RBAC 権限モデル

```
ユーザー(user) ──多対多──▶ ロール(role) ──多対多──▶ 権限(permission)
```

- 内蔵ロール：`admin`（全権限）、`evaluator`（モデル/スクリプト/ログ閲覧）、`viewer`（読み取り専用）。
- 権限ポイントはモジュール別に定義、例 `model:create`、`model:delete`、`eval:run`、`log:read`。

### 5.4 例外処理

- 統一例外ハンドラにより `{code, message, detail}` の構造化エラーを返す。
- 業務例外、権限例外、データベース例外を層別に捕捉。

### 5.5 ログと監査

- **アクセスログ**：API ミドルウェアが毎回の呼び出し（ユーザー、モデル、token、ステータスコード、所要時間）を記録。
- **操作ログ**：書き込み操作（追加・変更・削除）で操作者、リソース、アクション、詳細を記録し、追記のみで削除不可。

## 6. フロントエンドアーキテクチャ設計

### 6.1 ディレクトリとルーティング

- ルート：`/login`、`/dashboard`、`/models`、`/mcp`、`/eval`、`/evaluations`、`/datasets`、`/criteria`、`/users`、`/permissions`、`/access`、`/logs/access`、`/logs/operation`。
- **権限ガード**：ルートレベル認可、権限なしは 403 に遷移。
- **遅延ロード**：各ページを必要時に読み込み、初回表示サイズを削減。

### 6.2 状態管理（Zustand）

- `authStore`：ユーザー情報、token、権限。
- `modelStore`、`evalStore`：業務データキャッシュ。

### 6.3 リクエストラッパー

- axios インスタンスで統一的にカプセル化：baseURL、token 注入、401 でログインへ遷移、エラー表示。

## 7. データベース設計（PostgreSQL）

### 7.1 テーブル構造

| テーブル | 主要フィールド | 説明 |
|----|----------|------|
| `users` | id, username, password_hash, email, status, created_at | ユーザー |
| `roles` | id, name, code, description | ロール |
| `permissions` | id, code, name, module | 権限ポイント |
| `user_roles` | user_id, role_id | ユーザー-ロール |
| `role_permissions` | role_id, permission_id | ロール-権限 |
| `api_keys` | id, key_hash, name, user_id, rpm_limit, tpm_limit, models, status, expires_at | API Key |
| `models` | id, name, model_id, backend, api_base, status, input_price, output_price, created_at | モデル設定（表示名/バックエンドモデル ID 分離 + 100 万 token 単価） |
| `eval_tasks` | id, type, params(json), status, progress, result_path, created_by | スクリプト評価タスク |
| `datasets` | id, name, description, type(question/task), questions(json), tasks(json), created_by, created_at | データセット（問題型/タスク型） |
| `judge_criteria` | id, name, description, dimensions(json), template, is_default, created_by | ジャッジ採点基準（多次元 rubric） |
| `evaluations` | id, name, dataset_id, criteria_id, models(json), judge_model, repeats, status, progress, result(json), created_by | モデル評価タスクと結果 |
| `calibrations` | id, name, evaluation_id, items(json), kappa, agreement, created_by, created_at | 判定キャリブレーション（2 人採点 κ） |
| `access_logs` | id, ts, user_id, key_id, model, tokens_in, tokens_out, status_code, latency_ms | アクセスログ |
| `operation_logs` | id, ts, user_id, action, resource, resource_id, detail | 操作ログ |

### 7.2 マイグレーションと初期化

- テーブル作成：`Base.metadata.create_all` で新規 DB 作成（PostgreSQL / SQLite）。
- 増分マイグレーション：`seed.py` 内蔵の `_auto_migrate()` により起動時に既存テーブルの欠損カラムを自動補完（軽量方式、手動 ALTER TABLE の代替；将来 Alembic へ移行可）。
- 初期シードデータ：admin ユーザー、内蔵ロール、権限ポイント、デフォルトデータセット（8 次元 24 問）、デフォルト評価基準（4 次元）、3 セットの検証集（軸1 モデル / 軸5 翻訳 / 軸6 コーディング）。

## 8. API インターフェース設計（RESTful）

| モジュール | エンドポイント |
|------|------|
| 認証 | `POST /api/v1/auth/login`、`POST /api/v1/auth/refresh` |
| モデル | `GET/POST /api/v1/models`、`GET/PUT/DELETE /api/v1/models/{id}`、`POST /api/v1/models/{id}/test` |
| MCP | `GET /api/v1/mcp/status`、`GET /api/v1/mcp/tools`、`POST /api/v1/mcp/start`、`POST /api/v1/mcp/stop` |
| スクリプト | `GET/POST /api/v1/eval/tasks`、`GET /api/v1/eval/tasks/{id}`、`POST /api/v1/eval/tasks/{id}/run` |
| モデル評価 | `GET/POST /api/v1/evaluations`、`GET/PUT /api/v1/evaluations/{id}`、`POST /api/v1/evaluations/{id}/run`、`DELETE /api/v1/evaluations/{id}` |
| 評価エビデンス | `GET /api/v1/evaluations/{id}/evidence`（ファイル一覧）、`GET /api/v1/evaluations/{id}/evidence/file?path=`（ファイル内容） |
| データセット | `GET/POST /api/v1/datasets`、`GET/PUT/DELETE /api/v1/datasets/{id}` |
| 評価基準 | `GET/POST /api/v1/criteria`、`GET/PUT/DELETE /api/v1/criteria/{id}` |
| 判定キャリブレーション | `GET/POST /api/v1/calibrations`、`DELETE /api/v1/calibrations/{id}`（κ を自動計算） |
| ユーザー | `GET/POST /api/v1/users`、`GET/PUT/DELETE /api/v1/users/{id}` |
| 権限 | `GET/POST /api/v1/roles`、`GET/POST /api/v1/permissions`、`PUT /api/v1/roles/{id}/permissions` |
| アクセス制御 | `GET/POST /api/v1/api-keys`、`DELETE /api/v1/api-keys/{id}` |
| ログ | `GET /api/v1/logs/access`、`GET /api/v1/logs/operation` |

## 9. 展開設計（Docker Compose + WSL PostgreSQL）

### 9.1 コンテナオーケストレーション

```yaml
services:
  postgres:      # PostgreSQL 16（データボリューム永続化）
  backend:       # FastAPI + Uvicorn（postgres に依存）
  frontend:      # Nginx で React ビルド成果物を配信
  nginx:         # リバースプロキシ（/ → frontend、/api → backend）
```

### 9.2 WSL PostgreSQL 方式

- ローカルに WSL（Ubuntu-24.04、WSL2）導入済み。
- 方式 A：WSL 内に PostgreSQL を導入し、Docker コンテナはホストネットワーク経由でアクセス。
- 方式 B：PostgreSQL を Docker コンテナで直接稼働（より簡易、推奨）。
- データボリューム `pgdata` で永続化し、データ消失を回避。

### 9.3 起動フロー

```bash
docker compose up -d          # postgres + backend + frontend + nginx をワンクリック起動
docker compose exec backend alembic upgrade head   # データベース初期化
```

## 10. 開発規約（エンタープライズ向け）

- **コード規約**：バックエンド Ruff + Black；フロントエンド ESLint + Prettier。
- **型安全**：バックエンド Pydantic；フロントエンド TypeScript 厳格モード。
- **Git 規約**：feature ブランチ + Conventional Commits。
- **テスト**：バックエンド Pytest（単体 + インターフェーステスト）；フロントエンド Vitest。

## 11. 実施計画

| 段階 | 内容 | 成果物 |
|------|------|------|
| 1 | ソリューションと設計文書（本文書） | ✅ |
| 2 | バックエンドプロジェクト骨格（レイヤー構成 + ORM + マイグレーション + 認証） | ✅ |
| 3 | バックエンド機能モジュール（10 モジュール API） | ✅ |
| 4 | フロントエンドプロジェクト骨格（React + AntD + ルーティング + 認可） | ✅ |
| 5 | フロントエンド機能ページ（10 モジュール） | ✅ |
| 6 | Docker 展開 + 連携 | ✅ |
