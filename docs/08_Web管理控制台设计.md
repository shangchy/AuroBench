# 08 LLM 管理控制台 Web 界面设计

> 为 AuroBench 设计可视化 Web 管理界面，统一管理模型接入、MCP 接入、脚本执行、用户、权限、访问控制与日志。
> 状态：设计稿，待确认后实施。

## 1. 概述

将当前分散的「LiteLLM 网关 + MCP Server + 评测脚本 + 模型」统一到一个 Web 控制台，提供可视化管理与审计能力。

**8 大功能模块**：模型接入、MCP 接入、脚本执行、用户信息、权限配置、访问控制、访问日志、操作日志。

## 2. 总体架构

```
┌──────────────────────────────────────────────────────────┐
│                     前端 SPA（Vue3 + Element Plus）        │
│   模型 · MCP · 脚本 · 用户 · 权限 · 访问控制 · 日志         │
└────────────────────────────┬─────────────────────────────┘
                             │ HTTPS / JWT
┌────────────────────────────▼─────────────────────────────┐
│                  后端 API（FastAPI）                       │
│   /api/models · /api/mcp · /api/eval · /api/users ·       │
│   /api/permissions · /api/access · /api/logs              │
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

对接 LiteLLM 网关，管理 `model_list`：

| 能力 | 说明 |
|------|------|
| 模型列表 | 展示网关中已配置模型（名称、后端、状态） |
| 添加模型 | 配置模型名 + 后端（ollama/云 API）+ `api_base` |
| 编辑/删除 | 修改或移除模型配置 |
| 连通性测试 | 调用模型发一条测试消息，验证可用 |
| 同步 | 与 `litellm_config.yaml` 双向同步 |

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

### 3.4 用户信息

用户 CRUD 管理：

| 能力 | 说明 |
|------|------|
| 用户列表 | 用户名、角色、状态、创建时间 |
| 添加/编辑/删除 | 用户管理 |
| 角色分配 | 为用户绑定角色 |
| 状态管理 | 启用/禁用 |

### 3.5 权限配置

RBAC 权限体系：

| 能力 | 说明 |
|------|------|
| 角色管理 | 内置角色（admin / evaluator / viewer）+ 自定义 |
| 权限点 | 按功能模块定义权限点（模型管理、脚本执行、日志查看…） |
| 角色-权限映射 | 为角色分配权限 |
| 用户-角色绑定 | 用户关联角色 |

### 3.6 访问控制

API 访问安全：

| 能力 | 说明 |
|------|------|
| API Key 管理 | 生成/撤销 API Key（对接 LiteLLM 虚拟 Key） |
| 限流配置 | 每 Key 的 RPM / TPM 限制 |
| 白名单 | IP / 网段白名单 |
| 模型授权 | 每 Key 允许访问的模型范围 |

### 3.7 访问日志

API 调用审计：

| 能力 | 说明 |
|------|------|
| 日志列表 | 时间、用户、Key、模型、token 用量、状态码、耗时 |
| 过滤查询 | 按时间/用户/模型/状态过滤 |
| 统计 | 调用量、token 消耗趋势 |
| 导出 | CSV/JSON 导出 |

### 3.8 操作日志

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
    ├── 仪表盘（概览：模型数、任务数、今日调用量）
    ├── 模型接入
    ├── MCP 接入
    ├── 脚本执行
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
| `models` | id, name, backend, api_base, status |
| `eval_tasks` | id, type, params, status, progress, result_path, created_by |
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

> 详细解决方案见《09 Web 控制台解决方案》。
