# -*- coding: utf-8 -*-
import threading
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import require_permission
from app.db import SessionLocal, get_db
from app.models import Dataset, Evaluation, JudgeCriteria, ModelConfig, User
from app.services.context_insights import build_context_insights
from app.services.eval_runner import export_evidence, run_evaluation, run_task_evaluation

router = APIRouter()


class EvaluationCreate(BaseModel):
    name: str
    dataset_id: int
    models: list[str] = []
    judge_model: str | None = None
    criteria_id: int | None = None
    repeats: int = 3


class EvaluationUpdate(BaseModel):
    name: str | None = None
    dataset_id: int | None = None
    models: list[str] | None = None
    judge_model: str | None = None
    criteria_id: int | None = None
    repeats: int | None = None


class EvaluationOut(BaseModel):
    id: int
    name: str
    dataset_id: int | None
    criteria_id: int | None
    models: list[Any] | None
    judge_model: str | None
    repeats: int
    status: str
    progress: int
    result: dict[str, Any] | None
    created_at: datetime

    class Config:
        from_attributes = True


def _run_background(eval_id: int) -> None:
    db = SessionLocal()
    try:
        ev = db.get(Evaluation, eval_id)
        if not ev:
            return
        ds = db.get(Dataset, ev.dataset_id) if ev.dataset_id else None
        models = ev.models or []
        judge_model = ev.judge_model or "qwen2.5:7b"
        crit = db.get(JudgeCriteria, ev.criteria_id) if ev.criteria_id else None
        criteria = {"dimensions": crit.dimensions, "template": crit.template} if crit else None
        model_configs = {
            m.name: {
                "backend": m.backend,
                "api_base": m.api_base,
                "model_id": m.model_id,
                "input_price": m.input_price or 0,
                "output_price": m.output_price or 0,
            }
            for m in db.query(ModelConfig).all()
        }
        ev.status = "running"
        ev.progress = 0
        db.commit()

        def on_progress(done: int, total: int) -> None:
            db2 = SessionLocal()
            try:
                row = db2.get(Evaluation, eval_id)
                if row:
                    row.progress = int(done / total * 100) if total else 100
                    db2.commit()
            finally:
                db2.close()

        try:
            if ds and ds.type == "task":
                tasks = ds.tasks or []
                result = run_task_evaluation(tasks, models, model_configs=model_configs, repeats=ev.repeats or 3, progress_cb=on_progress)
            else:
                questions = ds.questions if ds and ds.questions else []
                result = run_evaluation(questions, models, judge_model, criteria=criteria, model_configs=model_configs, progress_cb=on_progress)
            dataset_snapshot = {"id": ds.id, "name": ds.name, "type": ds.type, "questions": ds.questions, "tasks": ds.tasks} if ds else None
            evidence_dir = export_evidence(eval_id, ev.name, dataset_snapshot, criteria, result, models=models, price_map=model_configs)
            result["evidence_dir"] = evidence_dir
            ev.result = result
            ev.status = "completed"
            ev.progress = 100
        except Exception as e:  # noqa: BLE001
            ev.status = "failed"
            ev.result = {"error": str(e)}
        db.commit()
    finally:
        db.close()


@router.get("", response_model=list[EvaluationOut])
def list_evaluations(
    db: Session = Depends(get_db), _: User = Depends(require_permission("evaluation:read"))
):
    return db.query(Evaluation).order_by(Evaluation.id.desc()).all()


@router.post("", response_model=EvaluationOut)
def create_evaluation(
    body: EvaluationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("evaluation:create")),
):
    ds = db.get(Dataset, body.dataset_id)
    if not ds:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="数据集不存在")
    if body.criteria_id and not db.get(JudgeCriteria, body.criteria_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评测标准不存在")
    ev = Evaluation(
        name=body.name,
        dataset_id=body.dataset_id,
        criteria_id=body.criteria_id,
        models=body.models,
        judge_model=body.judge_model,
        repeats=body.repeats,
        created_by=user.id,
        status="pending",
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev


@router.get("/{evaluation_id}", response_model=EvaluationOut)
def get_evaluation(
    evaluation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:read")),
):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    return ev


@router.post("/{evaluation_id}/run", response_model=EvaluationOut)
def run_evaluation_task(
    evaluation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:run")),
):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    if ev.status == "running":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评测正在运行中")
    ev.status = "queued"
    ev.result = None
    db.commit()
    db.refresh(ev)
    threading.Thread(target=_run_background, args=(evaluation_id,), daemon=True).start()
    return ev


@router.put("/{evaluation_id}", response_model=EvaluationOut)
def update_evaluation(
    evaluation_id: int,
    body: EvaluationUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:create")),
):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    if ev.status in ("running", "queued"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评测运行中，无法编辑")
    if body.name is not None:
        ev.name = body.name
    if body.dataset_id is not None:
        if not db.get(Dataset, body.dataset_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="数据集不存在")
        ev.dataset_id = body.dataset_id
    if body.models is not None:
        ev.models = body.models
    if body.judge_model is not None:
        ev.judge_model = body.judge_model
    if body.criteria_id is not None:
        if body.criteria_id and not db.get(JudgeCriteria, body.criteria_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="评测标准不存在")
        ev.criteria_id = body.criteria_id
    if body.repeats is not None:
        ev.repeats = max(1, body.repeats)
    db.commit()
    db.refresh(ev)
    return ev


@router.delete("/{evaluation_id}")
def delete_evaluation(
    evaluation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:delete")),
):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    db.delete(ev)
    db.commit()
    return {"ok": True}


@router.get("/{evaluation_id}/context-insights")
def get_context_insights(
    evaluation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:read")),
):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    return build_context_insights(ev)


@router.get("/{evaluation_id}/evidence")
def list_evidence(
    evaluation_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:read")),
):
    import os

    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    ev_dir = (ev.result or {}).get("evidence_dir") if ev.result else None
    if not ev_dir or not os.path.isdir(ev_dir):
        return {"files": [], "evidence_dir": ev_dir}
    files = []
    for root, _dirs, names in os.walk(ev_dir):
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, ev_dir).replace("\\", "/")
            files.append({"path": rel, "size": os.path.getsize(full)})
    files.sort(key=lambda f: f["path"])
    return {"evidence_dir": ev_dir, "files": files}


@router.get("/{evaluation_id}/evidence/file")
def read_evidence_file(
    evaluation_id: int,
    path: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("evaluation:read")),
):
    import os

    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评测不存在")
    ev_dir = (ev.result or {}).get("evidence_dir") if ev.result else None
    if not ev_dir:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="证据目录不存在")
    full = os.path.abspath(os.path.join(ev_dir, path))
    if not full.startswith(os.path.abspath(ev_dir)) or not os.path.isfile(full):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文件不存在")
    try:
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            return {"path": path, "content": f.read()}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
