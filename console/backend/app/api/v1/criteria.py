# -*- coding: utf-8 -*-
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.core.deps import require_permission
from app.db import get_db
from app.models import Evaluation, JudgeCriteria, User

router = APIRouter()

WEIGHT_TOLERANCE = 0.001


class DimensionIn(BaseModel):
    code: str
    name: str
    weight: float = Field(default=0.0, ge=0, le=1)
    description: str = ""


def _check_weights(dims: list[DimensionIn] | None) -> None:
    if not dims:
        return
    total = sum(d.weight for d in dims)
    if abs(total - 1.0) > WEIGHT_TOLERANCE:
        raise ValueError(f"维度权重之和须为 1，当前为 {round(total, 3)}")


class CriteriaCreate(BaseModel):
    name: str
    description: str | None = None
    dimensions: list[DimensionIn] = []
    template: str | None = None
    is_default: bool = False

    @model_validator(mode="after")
    def check_weights(self) -> "CriteriaCreate":
        _check_weights(self.dimensions)
        return self


class CriteriaUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    dimensions: list[DimensionIn] | None = None
    template: str | None = None
    is_default: bool | None = None

    @model_validator(mode="after")
    def check_weights(self) -> "CriteriaUpdate":
        if self.dimensions is not None:
            _check_weights(self.dimensions)
        return self


class CriteriaOut(BaseModel):
    id: int
    name: str
    description: str | None
    dimensions: list[Any] | None
    template: str | None
    is_default: bool
    created_at: datetime

    class Config:
        from_attributes = True


def _dims_to_dicts(dims: list[DimensionIn]) -> list[dict]:
    return [d.model_dump() for d in dims]


def _apply_default(db: Session, criteria: JudgeCriteria) -> None:
    if criteria.is_default:
        for c in db.query(JudgeCriteria).filter(JudgeCriteria.id != criteria.id):
            c.is_default = False


@router.get("", response_model=list[CriteriaOut])
def list_criteria(
    db: Session = Depends(get_db), _: User = Depends(require_permission("criteria:read"))
):
    return db.query(JudgeCriteria).order_by(JudgeCriteria.id).all()


@router.post("", response_model=CriteriaOut)
def create_criteria(
    body: CriteriaCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("criteria:create")),
):
    if db.query(JudgeCriteria).filter(JudgeCriteria.name == body.name).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评测标准已存在")
    c = JudgeCriteria(
        name=body.name,
        description=body.description,
        dimensions=_dims_to_dicts(body.dimensions),
        template=body.template,
        is_default=body.is_default,
        created_by=user.id,
    )
    db.add(c)
    db.flush()
    _apply_default(db, c)
    db.commit()
    db.refresh(c)
    return c


@router.get("/{criteria_id}", response_model=CriteriaOut)
def get_criteria(
    criteria_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("criteria:read")),
):
    c = db.get(JudgeCriteria, criteria_id)
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测标准不存在")
    return c


@router.put("/{criteria_id}", response_model=CriteriaOut)
def update_criteria(
    criteria_id: int,
    body: CriteriaUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("criteria:update")),
):
    c = db.get(JudgeCriteria, criteria_id)
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测标准不存在")
    if body.name is not None:
        c.name = body.name
    if body.description is not None:
        c.description = body.description
    if body.dimensions is not None:
        c.dimensions = _dims_to_dicts(body.dimensions)
    if body.template is not None:
        c.template = body.template
    if body.is_default is not None:
        c.is_default = body.is_default
    db.flush()
    _apply_default(db, c)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/{criteria_id}")
def delete_criteria(
    criteria_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("criteria:delete")),
):
    c = db.get(JudgeCriteria, criteria_id)
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测标准不存在")
    if db.query(Evaluation).filter(Evaluation.criteria_id == criteria_id).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该评测标准已被评测引用，无法删除"
        )
    db.delete(c)
    db.commit()
    return {"ok": True}
