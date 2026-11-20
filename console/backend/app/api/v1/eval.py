# -*- coding: utf-8 -*-
import subprocess
import sys
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import EvalTask, User

router = APIRouter()

EVAL_DIR = "../../../scripts/eval"


class TaskCreate(BaseModel):
    type: str = "scripts-eval"
    params: dict | None = None


class TaskOut(BaseModel):
    id: int
    type: str
    params: dict | None
    status: str
    progress: int
    result_path: str | None
    created_at: datetime

    class Config:
        from_attributes = True


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    db: Session = Depends(get_db), _: User = Depends(require_permission("eval:read"))
):
    return db.query(EvalTask).order_by(EvalTask.id.desc()).all()


@router.post("/tasks", response_model=TaskOut)
def create_task(
    body: TaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("eval:run")),
):
    task = EvalTask(type=body.type, params=body.params, created_by=user.id, status="pending")
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("eval:read")),
):
    task = db.get(EvalTask, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    return task


@router.post("/tasks/{task_id}/run")
def run_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("eval:run")),
):
    task = db.get(EvalTask, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="任务不存在")
    task.status = "running"
    task.progress = 0
    db.commit()
    try:
        result = subprocess.run(
            [sys.executable, "main.py"],
            cwd=EVAL_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=3600,
        )
        task.status = "completed" if result.returncode == 0 else "failed"
        task.progress = 100
        task.result_path = f"{EVAL_DIR}/results/report.md"
    except Exception as e:
        task.status = "failed"
        task.result_path = str(e)[:250]
    db.commit()
    db.refresh(task)
    return task
