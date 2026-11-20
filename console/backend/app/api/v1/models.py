# -*- coding: utf-8 -*-
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import ModelConfig

router = APIRouter()


class ModelCreate(BaseModel):
    name: str
    backend: str = "ollama_chat"
    api_base: str | None = None


class ModelOut(BaseModel):
    id: int
    name: str
    backend: str
    api_base: str | None
    status: bool

    class Config:
        from_attributes = True


@router.get("", response_model=list[ModelOut])
def list_models(
    db: Session = Depends(get_db), _: User = Depends(require_permission("model:read"))
):
    return db.query(ModelConfig).order_by(ModelConfig.id).all()


@router.post("", response_model=ModelOut)
def create_model(
    body: ModelCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("model:create")),
):
    if db.query(ModelConfig).filter(ModelConfig.name == body.name).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="模型已存在")
    model = ModelConfig(name=body.name, backend=body.backend, api_base=body.api_base)
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


@router.delete("/{model_id}")
def delete_model(
    model_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("model:delete")),
):
    model = db.get(ModelConfig, model_id)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型不存在")
    db.delete(model)
    db.commit()
    return {"ok": True}


@router.post("/{model_id}/test")
def test_model(
    model_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("model:read")),
):
    model = db.get(ModelConfig, model_id)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型不存在")
    try:
        r = httpx.post(
            f"{settings.LITELLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {settings.LITELLM_MASTER_KEY}"},
            json={
                "model": model.name,
                "messages": [{"role": "user", "content": "你好，请回复 ok"}],
                "max_tokens": 16,
            },
            timeout=60,
        )
        if r.status_code >= 400:
            return {"ok": False, "detail": r.text[:200]}
        return {"ok": True, "reply": r.json()["choices"][0]["message"]["content"]}
    except Exception as e:
        return {"ok": False, "detail": str(e)}
