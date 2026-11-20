# 09 Web 管理控制台解决方案与架构设计

> 企业级 LLM 管理控制台（AuroBench Console）的解决方案、架构与详细设计。技术栈已确定：React + FastAPI + PostgreSQL + Docker。

## 1. 项目概述

将「模型接入、MCP 接入、脚本执行、用户、权限、访问控制、访问日志、操作日志」统一到一个企业级 Web 控制台，提供可视化、可审计、可扩展的管理能力。

**目标**：
- 统一管理本地/云模型、MCP、评测脚本
- 企业级安全：JWT + RBAC + API Key + 双日志（访问/操作）
- 可部署：Docker Compose 一键起，PostgreSQL 独立数据层

## 2. 总体架构

```
┌────────────────────────────────────────────────────────────┐
│              前端 SPA（React 18 + TS + Ant Design）          │
│   登录 · 仪表盘 · 模型 · MCP · 脚本 · 用户 · 权限 · 日志      │
└──────────────────────────┬─────────────────────────────────┘
                           │ HTTPS（Nginx）+ JWT
┌──────────────────────────▼─────────────────────────────────┐
│                  后端 API（FastAPI，分层架构）               │
│  Controller 层 → Service 层 → Repository 层 → ORM           │
│  认证中间件 · RBAC 鉴权 · 审计日志 · 异常处理                 │
└──────────────┬───────────────────────────┬──────────────────┘
               │ SQLAlchemy                │ HTTP/子进程
        ┌──────▼──────────┐        ┌───────▼──────────────────┐
        │  PostgreSQL     │        │  外部系统集成             │
        │ （WSL 构建）     │        │  LiteLLM · ollama · MCP   │
        └─────────────────┘        │  scripts/eval · promptfoo │
                                   │  browser-use             │
                                   └──────────────────────────┘
```

## 3. 技术选型（已确定）

| 层 | 选型 | 版本 | 说明 |
|----|------|------|------|
| 前端框架 | React + TypeScript | 18.x | 企业级 SPA |
| UI 组件 | Ant Design | 5.x | 企业级组件库 |
| 前端构建 | Vite | 5.x | 快速构建 |
| 状态管理 | Zustand | 4.x | 轻量状态 |
| 后端框架 | FastAPI | 0.11x | 异步 API |
| ORM | SQLAlchemy 2.x + Alembic | 2.x | 模型 + 迁移 |
| 数据库 | PostgreSQL | 16.x | WSL 内构建 |
| 认证 | JWT（python-jose）+ bcrypt | — | 无状态认证 |
| 部署 | Docker Compose + Nginx | — | 容器化 |

## 4. 项目结构（Monorepo）

```
aurbench-console/
├── backend/                    # 后端
│   ├── app/
│   │   ├── main.py             # FastAPI 入口
│   │   ├── core/               # 配置、安全、依赖
│   │   ├── api/v1/             # Controller 层（路由）
│   │   ├── services/           # Service 层（业务逻辑）
│   │   ├── repositories/       # Repository 层（数据访问）
│   │   ├── models/             # ORM 模型
│   │   └── schemas/            # Pydantic Schema
│   ├── alembic/                # 数据库迁移
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # 前端
│   ├── src/
│   │   ├── api/                # 请求封装
│   │   ├── layouts/            # 布局
│   │   ├── pages/              # 页面（8 模块）
│   │   ├── router/             # 路由 + 权限守卫
│   │   ├── store/              # Zustand 状态
│   │   ├── components/         # 通用组件
│   │   └── types/              # TS 类型
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── nginx/                      # 反向代理
├── docker-compose.yml
└── README.md
```

## 5. 后端架构设计

### 5.1 分层架构（Controller → Service → Repository）

```
api/v1/（路由，仅参数校验 + 鉴权） → services/（业务逻辑） → repositories/（SQL） → models/（ORM）
```

- **Controller 层**：接收请求、校验、鉴权、调用 Service，返回响应。
- **Service 层**：业务规则、事务、跨 Repository 编排。
- **Repository 层**：封装数据库操作，与 ORM 隔离。
- **依赖注入**：通过 FastAPI `Depends` 注入 Service/Repository。

### 5.2 认证与鉴权

- **登录**：用户名 + 密码 → bcrypt 校验 → 签发 JWT（access + refresh）。
- **鉴权中间件**：校验 `Authorization: Bearer <token>`，解析用户身份。
- **RBAC**：中间件根据「用户 → 角色 → 权限」校验接口权限。

### 5.3 RBAC 权限模型

```
用户(user) ──多对多──▶ 角色(role) ──多对多──▶ 权限(permission)
```

- 内置角色：`admin`（全部权限）、`evaluator`（模型/脚本/日志查看）、`viewer`（只读）。
- 权限点按模块定义，如 `model:create`、`model:delete`、`eval:run`、`log:read`。

### 5.4 异常处理

- 统一异常处理器，返回 `{code, message, detail}` 结构化错误。
- 业务异常、权限异常、数据库异常分层捕获。

### 5.5 日志与审计

- **访问日志**：API 中间件记录每次调用（用户、模型、token、状态码、耗时）。
- **操作日志**：写操作（增删改）记录操作者、资源、动作、详情，追加写不可删。

## 6. 前端架构设计

### 6.1 目录与路由

- 路由：`/login`、`/dashboard`、`/models`、`/mcp`、`/eval`、`/users`、`/permissions`、`/access`、`/logs/access`、`/logs/operation`。
- **权限守卫**：路由级鉴权，无权限跳 403。
- **懒加载**：各页面按需加载，减小首屏体积。

### 6.2 状态管理（Zustand）

- `authStore`：用户信息、token、权限。
- `modelStore`、`evalStore`：业务数据缓存。

### 6.3 请求封装

- axios 实例统一封装：baseURL、token 注入、401 跳登录、错误提示。

## 7. 数据库设计（PostgreSQL）

### 7.1 表结构

| 表 | 关键字段 | 说明 |
|----|----------|------|
| `users` | id, username, password_hash, email, status, created_at | 用户 |
| `roles` | id, name, code, description | 角色 |
| `permissions` | id, code, name, module | 权限点 |
| `user_roles` | user_id, role_id | 用户-角色 |
| `role_permissions` | role_id, permission_id | 角色-权限 |
| `api_keys` | id, key_hash, name, user_id, rpm_limit, tpm_limit, models, status, expires_at | API Key |
| `models` | id, name, backend, api_base, status, created_at | 模型配置 |
| `eval_tasks` | id, type, params(json), status, progress, result_path, created_by | 评测任务 |
| `access_logs` | id, ts, user_id, key_id, model, tokens_in, tokens_out, status_code, latency_ms | 访问日志 |
| `operation_logs` | id, ts, user_id, action, resource, resource_id, detail | 操作日志 |

### 7.2 迁移

- Alembic 管理 schema 版本，`alembic upgrade head` 建表。
- 初始种子数据：admin 用户、内置角色、权限点。

## 8. API 接口设计（RESTful）

| 模块 | 端点 |
|------|------|
| 认证 | `POST /api/v1/auth/login`、`POST /api/v1/auth/refresh` |
| 模型 | `GET/POST /api/v1/models`、`GET/PUT/DELETE /api/v1/models/{id}`、`POST /api/v1/models/{id}/test` |
| MCP | `GET /api/v1/mcp/status`、`GET /api/v1/mcp/tools`、`POST /api/v1/mcp/start`、`POST /api/v1/mcp/stop` |
| 脚本 | `GET/POST /api/v1/eval/tasks`、`GET /api/v1/eval/tasks/{id}`、`POST /api/v1/eval/tasks/{id}/run` |
| 用户 | `GET/POST /api/v1/users`、`GET/PUT/DELETE /api/v1/users/{id}` |
| 权限 | `GET/POST /api/v1/roles`、`GET/POST /api/v1/permissions`、`PUT /api/v1/roles/{id}/permissions` |
| 访问控制 | `GET/POST /api/v1/api-keys`、`DELETE /api/v1/api-keys/{id}` |
| 日志 | `GET /api/v1/logs/access`、`GET /api/v1/logs/operation` |

## 9. 部署设计（Docker Compose + WSL PostgreSQL）

### 9.1 容器编排

```yaml
services:
  postgres:      # PostgreSQL 16（数据卷持久化）
  backend:       # FastAPI + Uvicorn（依赖 postgres）
  frontend:      # Nginx 托管 React 构建产物
  nginx:         # 反向代理（/ → frontend，/api → backend）
```

### 9.2 WSL PostgreSQL 方案

- 本机已装 WSL（Ubuntu-24.04，WSL2）。
- 方案 A：WSL 内安装 PostgreSQL，Docker 容器通过主机网络访问。
- 方案 B：PostgreSQL 直接用 Docker 容器运行（更简单，推荐）。
- 数据卷 `pgdata` 持久化，避免数据丢失。

### 9.3 启动流程

```bash
docker compose up -d          # 一键启动 postgres + backend + frontend + nginx
docker compose exec backend alembic upgrade head   # 初始化数据库
```

## 10. 开发规范（企业级）

- **代码规范**：后端 Ruff + Black；前端 ESLint + Prettier。
- **类型安全**：后端 Pydantic；前端 TypeScript 严格模式。
- **Git 规范**：feature 分支 + Conventional Commits。
- **测试**：后端 Pytest（单测 + 接口测试）；前端 Vitest。

## 11. 实施计划

| 阶段 | 内容 | 交付 |
|------|------|------|
| 1 | 解决方案与设计文档（本文档） | ✅ |
| 2 | 后端项目骨架（分层 + ORM + 迁移 + 认证） | 可运行的空框架 |
| 3 | 后端功能模块（8 模块 API） | 完整后端 API |
| 4 | 前端项目骨架（React + AntD + 路由 + 鉴权） | 可登录的壳 |
| 5 | 前端功能页面（8 模块） | 完整前端 |
| 6 | Docker 部署 + 联调 | 一键部署 |
