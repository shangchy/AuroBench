# -*- coding: utf-8 -*-
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import ModelConfig, User

router = APIRouter()


class ModelCreate(BaseModel):
    name: str
    model_id: str | None = None
    backend: str = "ollama_chat"
    api_base: str
    input_price: float = 0.0
    output_price: float = 0.0


class ModelUpdate(BaseModel):
    name: str | None = None
    model_id: str | None = None
    backend: str | None = None
    api_base: str | None = None
    status: bool | None = None
    input_price: float | None = None
    output_price: float | None = None


class ModelOut(BaseModel):
    id: int
    name: str
    model_id: str | None
    backend: str
    api_base: str | None
    status: bool
    input_price: float
    output_price: float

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
    model = ModelConfig(
        name=body.name,
        model_id=body.model_id,
        backend=body.backend,
        api_base=body.api_base,
        input_price=body.input_price,
        output_price=body.output_price,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model


@router.put("/{model_id}", response_model=ModelOut)
def update_model(
    model_id: int,
    body: ModelUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("model:update")),
):
    model = db.get(ModelConfig, model_id)
    if not model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="模型不存在")
    if body.name is not None:
        dup = db.query(ModelConfig).filter(ModelConfig.name == body.name, ModelConfig.id != model_id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="模型名已存在")
        model.name = body.name
    if body.backend is not None:
        model.backend = body.backend
    if body.model_id is not None:
        model.model_id = body.model_id
    if body.api_base is not None:
        model.api_base = body.api_base
    if body.status is not None:
        model.status = body.status
    if body.input_price is not None:
        model.input_price = body.input_price
    if body.output_price is not None:
        model.output_price = body.output_price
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
