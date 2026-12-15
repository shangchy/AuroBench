# -*- coding: utf-8 -*-
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    access,
    auth,
    calibrations,
    criteria,
    datasets,
    environment,
    eval,
    evaluations,
    logs,
    mcp,
    models,
    permissions,
    users,
)
from app.core.config import settings
from app.db import SessionLocal
from app.models import ModelConfig

logger = logging.getLogger("uvicorn.error")

app = FastAPI(title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=f"{_prefix}/auth", tags=["auth"])
app.include_router(users.router, prefix=f"{_prefix}/users", tags=["users"])
app.include_router(permissions.router, prefix=f"{_prefix}", tags=["permissions"])
app.include_router(models.router, prefix=f"{_prefix}/models", tags=["models"])
app.include_router(mcp.router, prefix=f"{_prefix}/mcp", tags=["mcp"])
app.include_router(eval.router, prefix=f"{_prefix}/eval", tags=["eval"])
app.include_router(datasets.router, prefix=f"{_prefix}/datasets", tags=["datasets"])
app.include_router(criteria.router, prefix=f"{_prefix}/criteria", tags=["criteria"])
app.include_router(evaluations.router, prefix=f"{_prefix}/evaluations", tags=["evaluations"])
app.include_router(environment.router, prefix=f"{_prefix}/environment", tags=["environment"])
app.include_router(calibrations.router, prefix=f"{_prefix}/calibrations", tags=["calibrations"])
app.include_router(access.router, prefix=f"{_prefix}/api-keys", tags=["access"])
app.include_router(logs.router, prefix=f"{_prefix}/logs", tags=["logs"])


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.PROJECT_NAME}


@app.get("/v1/models")
def openai_models(request: Request):
    """OpenAI 兼容的只读模型列表（用于外部健康探测 / 兼容客户端）。

    该接口不鉴权，只返回模型名称等非敏感信息；同时记录调用方，便于确认返回内容是否被使用。
    """
    db = SessionLocal()
    try:
        rows = db.query(ModelConfig).order_by(ModelConfig.id).all()
        data = [
            {
                "id": r.name,
                "object": "model",
                "created": int(r.created_at.timestamp()) if r.created_at else 0,
                "owned_by": r.backend or "aurbench",
            }
            for r in rows
        ]
    finally:
        db.close()
    logger.info(
        "GET /v1/models client=%s ua=%s -> %d models",
        request.client,
        request.headers.get("user-agent"),
        len(data),
    )
    return {"object": "list", "data": data}
