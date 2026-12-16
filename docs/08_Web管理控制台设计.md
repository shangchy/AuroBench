# 08 LLM 管理控制台 Web 界面设计

> 为 AuraBench 设计可视化 Web 管理界面，统一管理模型接入、MCP 接入、脚本执行、模型评测、数据集管理、评测标准、用户、权限、访问控制与日志。
> 状态：已实施（后端 FastAPI + 前端 React，Docker 部署），文档随实现同步更新。

## 1. 概述

将当前分散的「LiteLLM 网关 + MCP Server + 评测脚本 + 模型」统一到一个 Web 控制台，提供可视化管理与审计能力。

**12 大功能模块**：模型接入、MCP 接入、脚本执行、模型评测、数据集管理、评测标准、判定校准、用户信息、权限配置、访问控制、访问日志、操作日志。

## 2. 总体架构

```
┌──────────────────────────────────────────────────────────┐
│              前端 SPA（React 18 + Ant Design）            │
│ 模型 · MCP · 脚本 · 评测 · 数据集 · 标准 · 用户 · 权限 · 日志 │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTPS / JWT
┌────────────────────────────▼─────────────────────────────┐
│                  后端 API（FastAPI）                       │
│   /api/models · /api/mcp · /api/eval · /api/evaluations · │
│   /api/datasets · /api/criteria · /api/users ·            │
│   /api/permissions · /api/api-keys · /api/logs            │
└──────────────┬──────────────────────┬─────────────────────┘
               │                      │
        ┌──────▼──────┐        ┌──────▼──────────────────┐
        │ 数据库       │        │ 外部系统集成             │
        │ SQLite/PG   │        │ LiteLLM · ollama · MCP   │
        └─────────────┘        │ scripts/eval · promptfoo │
                               │ browser-use              │
                               └─────────────────────────┘
```

## 3. 功能模块设计

### 3.1 模型接入

对接 LiteLLM 网关 / ollama / 云 API，管理模型配置：

| 能力 | 说明 |
|------|------|
| 模型列表 | 展示已配置模型（名称、后端模型 ID、后端、api_base、定价、状态） |
| 添加模型 | 配置显示名 `name` + 后端模型 ID `model_id` + 后端 `backend`（ollama_chat / openai_chat·litellm·saas·vllm）+ `api_base` + 定价 |
| 编辑/删除 | 修改或移除模型配置 |
| 连通性测试 | 调用模型发一条测试消息，验证可用 |

> 同一后端模型可通过多个配置（不同 `backend`/`api_base`）区分形态（本地 vs 网关 vs 云），`model_id` 留空时默认用 `name`。

### 3.2 MCP 接入

管理 MCP Server：

| 能力 | 说明 |
|------|------|
| Server 状态 | 展示 MCP Server 运行状态（stdio/HTTP 模式） |
| 工具列表 | 列出 chat / list_models / run_eval 等工具 |
| 启停控制 | 启动/停止 MCP Server（HTTP 模式） |
| 工具测试 | 在界面上直接调用 MCP 工具验证 |

### 3.3 脚本执行

管理评测任务：

| 能力 | 说明 |
|------|------|
| 任务创建 | 选择评测类型（scripts/eval、promptfoo、browser-use） |
| 参数配置 | 指定模型、题集、维度范围 |
| 进度查看 | 实时进度（已完成/总数） |
| 结果查看 | 评测报告（排名、分维度分） |
| 任务历史 | 历史任务记录与重跑 |

### 3.4 模型评测

管理模型评测任务与结果，基于数据集对指定模型执行评测：

| 能力 | 说明 |
|------|------|
| 评测创建 | 选择数据集（题目型/任务型）+ 评测模型（可多选）+ 裁判模型 + 评测标准 |
| 评测执行 | 后台异步运行，实时进度（已完成/总数）；按数据集类型自动走题目或任务引擎 |
| 结果查看 | 题目型：排名、分维度平均分、逐题明细、性能成本；任务型：成功率排名、失败模式统计、逐任务明细、性能成本 |
| 证据查看 | 结果抽屉「证据文件」查看 runs.jsonl / events / manifest.json / summary.md |
| 任务管理 | 历史评测记录、删除、重跑 |

> 评测引擎内置为 `eval_runner` 服务，直接对接 ollama / LiteLLM 推理。题目型走「规则 + LLM 裁判」打分；任务型走「expected 命中 / verify 命令」判定成功失败，同步采集性能（延迟、token）与成本。

### 3.5 数据集管理

管理评测数据集（题目型 / 任务型两种形态）：

| 能力 | 说明 |
|------|------|
| 数据集列表 | 名称、类型、说明、题目数/任务数、创建时间 |
| 新建/编辑 | 维护题目（JSON：id/dimension/prompt/hints）或任务（JSON：id/type/difficulty/prompt/expected/verify/timeout_min） |
| 内容预览 | 查看题集题目与要点，或任务集任务与校验 |
| 删除 | 删除数据集（被评测引用时禁止删除） |

> 内置数据集随种子数据自动创建：默认「8 维度 24 题」（题目型）+ 7 套验证集（轴1 模型 M01~M06、轴2 形态 P01/P03、轴3 世代 G01/G02、轴4 实现 H01/H02、轴5 翻译 T01~T04、轴6 编码 C01~C06、S07 可行性 F01~F10），支持自定义题目集与任务集。

#### 3.5.1 数据集字段说明（每个字段的含义与填写方式）

**题目型（`type=question`）**：每条题目为一个 JSON 对象。

| 字段 | 必填 | 含义 | 如何填写 |
|------|:---:|------|----------|
| `id` | 是 | 题目唯一标识 | 数据集内唯一，建议如 `reasoning-01`；重复 ID 保存时会被拒绝（400） |
| `dimension` | 是 | 评测维度 | 取 8 维度之一（见下表）；决定裁判/归类口径 |
| `prompt` | 是 | 题目正文 | 给模型的完整提问，语义清晰、无歧义 |
| `hints` | 否 | 答案要点 | 关键词/数字数组，用于规则打分（命中率）+ 裁判参考；`[]` 表示纯 LLM 裁判 |

8 维度取值（`default_questions.py` 的 `DIMENSION_NAMES`）：

| dimension | 含义 | dimension | 含义 |
|-----------|------|-----------|------|
| `reasoning` | 推理/逻辑 | `longtext` | 长文本理解 |
| `code` | 代码生成 | `dialog` | 多轮对话 |
| `knowledge` | 通用问答/知识 | `extraction` | 信息抽取 |
| `translation` | 翻译（日中/中日） | `instruction` | 指令遵循/格式 |

**任务型（`type=task`）**：每条任务为一个 JSON 对象。

| 字段 | 必填 | 含义 | 如何填写 |
|------|:---:|------|----------|
| `id` | 是 | 任务唯一标识 | 数据集内唯一，如 `M-01`；重复 ID 保存时会被拒绝（400） |
| `type` | 是 | 任务类型 | `retrieval`/`extraction`/`code`/`tool`/`translation`/`summary`/`safety` 等，用于失败归类与审计 |
| `difficulty` | 是 | 难度 | `easy`/`medium`/`hard`，用于分层统计（易0.3/中0.4/难0.3 加权）；建议按 3:4:3 配比 |
| `prompt` | 是 | 给模型的指令 | 描述要完成的任务；`command` 型任务中支持 `{prompt}` 占位符替换 |
| `expected` | 三选一 | 关键词判定 | 答案中须**全部**出现（大小写不敏感）才判定成功，如 `["def","return"]`；适合客观结果 |
| `verify` | 三选一 | 校验命令 | 命令列表；执行前把模型答案写入临时文件（环境变量 `ANSWER_FILE`），`returncode=0` 即成功，如 `["python","-m","unittest","discover","-s","tests","-q"]` |
| `command` | 三选一 | 命令式任务 | 命令列表，命令内部自行调用模型；支持 `{prompt}`/`{model}` 替换，如 `["opencode","run","{prompt}","--format","json","--model","litellm/{model}"]` |
| `timeout_min` | 否 | 超时（分钟） | `verify`/`command` 的超时，默认 10 |
| `cwd` | 否 | 工作目录 | `verify` 命令执行目录，默认临时目录 |

判定优先级（`_verify_task`）：`expected` > `verify`；`command` 型任务走 `_run_command_task`（以 agent 完成事件 `step_finish` 为准，不只看退出码）。

> 说明：手册 07 表 bench 模板中的 `repo` / `forbid_paths` / `regression` / `setup` 字段，Web 引擎（`eval_runner`）当前**尚未实现**（无 git diff 禁止路径与回归检查），仅支持上表三类判定。代码/工具任务若需 forbid_paths 隔离，应在仓库副本/容器内执行。

### 3.6 评测标准

管理裁判评分标准（多维度 rubric），可视化维护、无需改代码：

| 能力 | 说明 |
|------|------|
| 标准列表 | 名称、说明、维度、是否默认 |
| 新建/编辑 | 维护评分维度（code / 名称 / 权重 / 说明） |
| 提示词模板 | 编辑裁判提示词模板（占位符 `{prompt}` `{hints}` `{answer}` `{criteria}` `{dim_output}`） |
| 设为默认 | 标记默认标准，新建评测自动选用 |
| 删除 | 删除标准（被评测引用时禁止删除） |

> 内置默认标准「正确性/完整性/流畅性/格式遵循」4 维度；裁判分 = Σ(维度权重×维度分)，详见《05 评测方法及打分规则》4.2 节。

### 3.7 判定校准

双人评分一致性校准（Cohen's κ）：

| 能力 | 说明 |
|------|------|
| 校准列表 | 名称、κ、一致率、校准项数、创建时间 |
| 新建校准 | 录入样例（id / prompt / answer / score_a / score_b），自动计算 κ 与一致率 |
| 判定 | κ ≥0.6 通过（绿色），0.4~0.6 警告（橙），<0.4 不通过（红） |
| 删除 | 删除历史校准记录 |

### 3.8 用户信息

用户 CRUD 管理：

| 能力 | 说明 |
|------|------|
| 用户列表 | 用户名、角色、状态、创建时间 |
| 添加/编辑/删除 | 用户管理 |
| 角色分配 | 为用户绑定角色 |
| 状态管理 | 启用/禁用 |

### 3.9 权限配置

RBAC 权限体系：

| 能力 | 说明 |
|------|------|
| 角色管理 | 内置角色（admin / evaluator / viewer）+ 自定义 |
| 权限点 | 按功能模块定义权限点（模型管理、脚本执行、日志查看…） |
| 角色-权限映射 | 为角色分配权限 |
| 用户-角色绑定 | 用户关联角色 |

### 3.10 访问控制

API 访问安全：

| 能力 | 说明 |
|------|------|
| API Key 管理 | 生成/撤销 API Key（对接 LiteLLM 虚拟 Key） |
| 限流配置 | 每 Key 的 RPM / TPM 限制 |
| 白名单 | IP / 网段白名单 |
| 模型授权 | 每 Key 允许访问的模型范围 |

### 3.11 访问日志

API 调用审计：

| 能力 | 说明 |
|------|------|
| 日志列表 | 时间、用户、Key、模型、token 用量、状态码、耗时 |
| 过滤查询 | 按时间/用户/模型/状态过滤 |
| 统计 | 调用量、token 消耗趋势 |
| 导出 | CSV/JSON 导出 |

### 3.12 操作日志

管理操作审计：

| 能力 | 说明 |
|------|------|
| 操作记录 | 谁、何时、对什么资源做了什么操作 |
| 过滤查询 | 按用户/操作类型/时间过滤 |
| 不可篡改 | 追加写，管理员只读 |

## 4. 页面设计

### 4.1 导航结构

```
登录页
└── 主布局（侧边栏）
    ├── 仪表盘（概览：模型数、数据集数、评测任务数、用户数）
    ├── 模型接入
    ├── MCP 接入
    ├── 脚本执行
    ├── 模型评测
    ├── 数据集管理
    ├── 评测标准
    ├── 判定校准
    ├── 用户信息
    ├── 权限配置
    ├── 访问控制
    ├── 访问日志
    └── 操作日志
```

### 4.2 关键页面布局

| 页面 | 布局 |
|------|------|
| 模型接入 | 表格 + 「添加模型」弹窗 + 操作按钮（测试/编辑/删除） |
| 脚本执行 | 任务列表 + 「新建任务」表单 + 进度条 + 结果面板 |
| 模型评测 | 评测列表 + 「新建评测」表单（选数据集/模型/裁判/评测标准）+ 运行 + 结果抽屉（排名/维度/明细含分维度裁判分） |
| 数据集管理 | 数据集列表 + 「新建/编辑」弹窗（JSON 题集）+ 题目预览 + 删除 |
| 评测标准 | 标准列表 + 「新建/编辑」弹窗（维度/权重/模板动态编辑）+ 设为默认 + 删除 |
| 权限配置 | 左侧角色树 + 右侧权限勾选矩阵 |
| 访问日志 | 顶部过滤栏 + 日志表格 + 分页 |

## 5. 技术栈

| 层 | 选型 | 说明 |
|----|------|------|
| 前端 | React 18 + TypeScript + Ant Design 5 | 企业级组件库 |
| 前端构建 | Vite + Zustand + axios | 快速构建、状态管理 |
| 后端 | FastAPI + SQLAlchemy 2 + Alembic | 异步 API、ORM、迁移 |
| 数据库 | PostgreSQL 16（WSL 构建） | 生产级关系型数据库 |
| 认证 | JWT + bcrypt + RBAC | 无状态认证 + 角色权限 |
| 实时 | WebSocket / SSE | 评测任务进度推送 |
| 部署 | Docker Compose + Nginx | 容器化部署 |

> 详细架构、分层设计、表结构、API 规范见《09 Web 控制台解决方案》。

## 6. 数据库设计（核心表）

| 表 | 关键字段 |
|----|----------|
| `users` | id, username, password_hash, status, created_at |
| `roles` | id, name, description |
| `permissions` | id, code, name, module |
| `user_roles` | user_id, role_id |
| `role_permissions` | role_id, permission_id |
| `api_keys` | id, key_hash, user_id, rpm_limit, tpm_limit, models, status |
| `models` | id, name, backend, api_base, status, input_price, output_price |
| `eval_tasks` | id, type, params, status, progress, result_path, created_by |
| `datasets` | id, name, description, type, questions(json), tasks(json), created_by, created_at |
| `judge_criteria` | id, name, description, dimensions(json), template, is_default, created_by |
| `evaluations` | id, name, dataset_id, criteria_id, models(json), judge_model, status, progress, result(json), created_by |
| `access_logs` | id, ts, user_id, key_id, model, tokens, status_code, latency |
| `operation_logs` | id, ts, user_id, action, resource, detail |

## 7. 安全设计

- 密码 bcrypt 哈希，JWT 过期刷新。
- API Key 仅存哈希，明文仅展示一次。
- 操作日志追加写，不可删除篡改。
- 后端默认内网绑定，对外加 HTTPS。
- 权限中间件：每接口校验「用户-角色-权限」。

## 8. 已确认项

1. 前端：**React 18 + TypeScript + Ant Design**（企业级风格）
2. 实施顺序：**先解决方案文档 → 后端 → 前端**
3. 数据库：**PostgreSQL**（本机 WSL 构建）
4. 部署：**Docker 方式**
5. 评测能力：**模型评测 + 数据集管理** 作为独立模块纳入控制台，评测引擎内置为后端 `eval_runner` 服务，直接对接 ollama/LiteLLM

> 详细解决方案见《09 Web 控制台解决方案》。
