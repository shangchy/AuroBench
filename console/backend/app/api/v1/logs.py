# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import AccessLog, OperationLog, User

router = APIRouter()


@router.get("/access")
def list_access_logs(
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("log:read")),
):
    logs = db.query(AccessLog).order_by(AccessLog.id.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "ts": l.ts.isoformat(),
            "user_id": l.user_id,
            "model": l.model,
            "tokens_in": l.tokens_in,
            "tokens_out": l.tokens_out,
            "status_code": l.status_code,
            "latency_ms": l.latency_ms,
        }
        for l in logs
    ]


@router.get("/operation")
def list_operation_logs(
    limit: int = Query(100, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("log:read")),
):
    logs = db.query(OperationLog).order_by(OperationLog.id.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "ts": l.ts.isoformat(),
            "user_id": l.user_id,
            "action": l.action,
            "resource": l.resource,
            "resource_id": l.resource_id,
            "detail": l.detail,
        }
        for l in logs
    ]
