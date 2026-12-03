# -*- coding: utf-8 -*-
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import require_permission
from app.db import get_db
from app.models import Calibration, User
from app.services.eval_runner import cohens_kappa

router = APIRouter()


class CalibrationItem(BaseModel):
    id: str
    prompt: str = ""
    answer: str = ""
    score_a: int
    score_b: int


class CalibrationCreate(BaseModel):
    name: str
    evaluation_id: int | None = None
    items: list[CalibrationItem] = []


class CalibrationOut(BaseModel):
    id: int
    name: str
    evaluation_id: int | None
    items: list[Any] | None
    kappa: float
    agreement: float
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("", response_model=list[CalibrationOut])
def list_calibrations(
    db: Session = Depends(get_db), _: User = Depends(require_permission("evaluation:read"))
):
    return db.query(Calibration).order_by(Calibration.id.desc()).all()


@router.post("", response_model=CalibrationOut)
def create_calibration(
    body: CalibrationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("evaluation:create")),
):
    if not body.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="校准项不能为空")
    scores_a = [it.score_a for it in body.items]
    scores_b = [it.score_b for it in body.items]
    kappa, agreement = cohens_kappa(scores_a, scores_b)
    cal = Calibration(
        name=body.name,
        evaluation_id=body.evaluation_id,
        items=[it.model_dump() for it in body.items],
        kappa=kappa,
        agreement=agreement,
        created_by=user.id,
    )
    db.add(cal)
    db.commit()
    db.refresh(cal)
    return cal


@router.delete("/{calibration_id}")
def delete_calibration(
    calibration_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:delete")),
):
    cal = db.get(Calibration, calibration_id)
    if not cal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="校准不存在")
    db.delete(cal)
    db.commit()
    return {"ok": True}
