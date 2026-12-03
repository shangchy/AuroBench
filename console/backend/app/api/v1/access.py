# -*- coding: utf-8 -*-
import hashlib
import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import ApiKey, User

router = APIRouter()


class ApiKeyCreate(BaseModel):
    name: str
    rpm_limit: int = 0
    tpm_limit: int = 0
    models: str | None = None


class ApiKeyUpdate(BaseModel):
    name: str | None = None
    rpm_limit: int | None = None
    tpm_limit: int | None = None
    models: str | None = None


class ApiKeyOut(BaseModel):
    id: int
    name: str
    rpm_limit: int
    tpm_limit: int
    models: str | None
    status: bool
    created_at: datetime

    class Config:
        from_attributes = True


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


@router.get("", response_model=list[ApiKeyOut])
def list_keys(
    db: Session = Depends(get_db), _: User = Depends(require_permission("apikey:read"))
):
    return db.query(ApiKey).order_by(ApiKey.id.desc()).all()


@router.post("")
def create_key(
    body: ApiKeyCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("apikey:create")),
):
    raw = "sk-" + secrets.token_urlsafe(32)
    key = ApiKey(
        key_hash=_hash(raw),
        name=body.name,
        user_id=user.id,
        rpm_limit=body.rpm_limit,
        tpm_limit=body.tpm_limit,
        models=body.models,
    )
    db.add(key)
    db.commit()
    db.refresh(key)
    return {"id": key.id, "name": key.name, "api_key": raw}


@router.put("/{key_id}", response_model=ApiKeyOut)
def update_key(
    key_id: int,
    body: ApiKeyUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("apikey:create")),
):
    key = db.get(ApiKey, key_id)
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key 不存在")
    if body.name is not None:
        key.name = body.name
    if body.rpm_limit is not None:
        key.rpm_limit = body.rpm_limit
    if body.tpm_limit is not None:
        key.tpm_limit = body.tpm_limit
    if body.models is not None:
        key.models = body.models
    db.commit()
    db.refresh(key)
    return key


@router.delete("/{key_id}")
def revoke_key(
    key_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("apikey:delete")),
):
    key = db.get(ApiKey, key_id)
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key 不存在")
    key.status = False
    db.commit()
    return {"ok": True}
