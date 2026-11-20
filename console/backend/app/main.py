# -*- coding: utf-8 -*-
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import access, auth, eval, logs, mcp, models, permissions, users
from app.core.config import settings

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
app.include_router(access.router, prefix=f"{_prefix}/api-keys", tags=["access"])
app.include_router(logs.router, prefix=f"{_prefix}/logs", tags=["logs"])


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.PROJECT_NAME}
