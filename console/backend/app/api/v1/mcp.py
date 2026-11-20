# -*- coding: utf-8 -*-
import httpx
from fastapi import APIRouter, Depends

from app.core.deps import get_current_user, require_permission
from app.models import User

router = APIRouter()

MCP_HTTP_URL = "http://localhost:8000"
MCP_TOOLS = [
    {"name": "chat", "description": "调用模型进行对话生成"},
    {"name": "list_models", "description": "列出 LiteLLM 网关中可用的模型"},
    {"name": "run_eval", "description": "触发脚本评测并返回结果摘要"},
]


@router.get("/status")
def mcp_status(_: User = Depends(require_permission("mcp:read"))):
    try:
        r = httpx.get(f"{MCP_HTTP_URL}/health", timeout=3)
        running = r.status_code == 200
    except Exception:
        running = False
    return {"running": running, "endpoint": MCP_HTTP_URL}


@router.get("/tools")
def mcp_tools(_: User = Depends(require_permission("mcp:read"))):
    return MCP_TOOLS
