# -*- coding: utf-8 -*-
import os
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import require_permission
from app.db import get_db
from app.models import Dataset, Evaluation, User

router = APIRouter()


class QuestionItem(BaseModel):
    id: str
    dimension: str = "general"
    prompt: str
    hints: list[str] = []


class TaskItem(BaseModel):
    id: str
    type: str = "general"
    difficulty: str = "medium"
    prompt: str
    expected: list[str] = []
    verify: list[str] = []
    command: list[str] = []
    timeout_min: int = 10
    forbid_paths: list[str] = []
    files: list[str] = []


class DatasetCreate(BaseModel):
    name: str
    description: str | None = None
    type: str = "question"
    questions: list[QuestionItem] = []
    tasks: list[TaskItem] = []


class DatasetUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    type: str | None = None
    questions: list[QuestionItem] | None = None
    tasks: list[TaskItem] | None = None


class DatasetOut(BaseModel):
    id: int
    name: str
    description: str | None
    type: str
    questions: list[Any] | None
    tasks: list[Any] | None
    created_at: datetime

    class Config:
        from_attributes = True


def _to_dict(q: QuestionItem | TaskItem) -> dict:
    return q.model_dump()


def _check_duplicate_ids(items: list[dict]) -> None:
    ids = [i.get("id") for i in items if isinstance(i, dict) and i.get("id")]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"存在重复 ID：{', '.join(dupes)}",
        )


@router.get("", response_model=list[DatasetOut])
def list_datasets(
    db: Session = Depends(get_db), _: User = Depends(require_permission("dataset:read"))
):
    return db.query(Dataset).order_by(Dataset.id).all()


@router.post("", response_model=DatasetOut)
def create_dataset(
    body: DatasetCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("dataset:create")),
):
    if db.query(Dataset).filter(Dataset.name == body.name).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="数据集已存在")
    questions = [_to_dict(q) for q in body.questions]
    tasks = [_to_dict(t) for t in body.tasks]
    _check_duplicate_ids(questions)
    _check_duplicate_ids(tasks)
    ds = Dataset(
        name=body.name,
        description=body.description,
        type=body.type,
        questions=questions,
        tasks=tasks,
        created_by=user.id,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


@router.get("/files")
def list_data_files(_: User = Depends(require_permission("dataset:read"))):
    """列出 DATA_ROOT 下所有可引用的数据文件（任务 files 字段的取值来源）。"""
    root = os.path.abspath(settings.DATA_ROOT)
    files: list[dict[str, Any]] = []
    if os.path.isdir(root):
        for dirpath, _dirs, names in os.walk(root):
            for n in names:
                full = os.path.join(dirpath, n)
                rel = os.path.relpath(full, root).replace("\\", "/")
                files.append({"path": rel, "size": os.path.getsize(full)})
    files.sort(key=lambda f: f["path"])
    return {"data_root": root, "files": files}


@router.get("/files/content")
def read_data_file(
    path: str,
    _: User = Depends(require_permission("dataset:read")),
):
    """预览 DATA_ROOT 下某个文件的内容（用于数据集准备时的文件浏览）。"""
    root = os.path.abspath(settings.DATA_ROOT)
    full = os.path.abspath(os.path.join(root, path))
    if full != root and not full.startswith(root + os.sep):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文件不存在")
    if not os.path.isfile(full):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文件不存在")
    try:
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            return {"path": path, "content": f.read()[:20000]}
    except OSError as e:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("dataset:read")),
):
    ds = db.get(Dataset, dataset_id)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="数据集不存在")
    return ds


@router.put("/{dataset_id}", response_model=DatasetOut)
def update_dataset(
    dataset_id: int,
    body: DatasetUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("dataset:update")),
):
    ds = db.get(Dataset, dataset_id)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="数据集不存在")
    if body.name is not None:
        ds.name = body.name
    if body.description is not None:
        ds.description = body.description
    if body.type is not None:
        ds.type = body.type
    if body.questions is not None:
        qs = [_to_dict(q) for q in body.questions]
        _check_duplicate_ids(qs)
        ds.questions = qs
    if body.tasks is not None:
        ts = [_to_dict(t) for t in body.tasks]
        _check_duplicate_ids(ts)
        ds.tasks = ts
    db.commit()
    db.refresh(ds)
    return ds


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("dataset:delete")),
):
    ds = db.get(Dataset, dataset_id)
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="数据集不存在")
    if db.query(Evaluation).filter(Evaluation.dataset_id == dataset_id).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该数据集已被评测引用，无法删除"
        )
    db.delete(ds)
    db.commit()
    return {"ok": True}
