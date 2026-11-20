# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permission
from app.core.security import hash_password
from app.db import get_db
from app.models import Role, User

router = APIRouter()


class UserCreate(BaseModel):
    username: str
    password: str
    email: str | None = None
    role_codes: list[str] = []


class UserUpdate(BaseModel):
    email: str | None = None
    status: bool | None = None
    role_codes: list[str] | None = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str | None
    status: bool
    roles: list[str]

    class Config:
        from_attributes = True


def _to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        status=user.status,
        roles=[r.code for r in user.roles],
    )


@router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db), _: User = Depends(require_permission("user:read"))
):
    return [_to_out(u) for u in db.query(User).order_by(User.id).all()]


@router.post("", response_model=UserOut)
def create_user(
    body: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("user:create")),
):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    user = User(username=body.username, password_hash=hash_password(body.password), email=body.email)
    if body.role_codes:
        user.roles = db.query(Role).filter(Role.code.in_(body.role_codes)).all()
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_out(user)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("user:update")),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    if body.email is not None:
        user.email = body.email
    if body.status is not None:
        user.status = body.status
    if body.role_codes is not None:
        user.roles = db.query(Role).filter(Role.code.in_(body.role_codes)).all()
    db.commit()
    db.refresh(user)
    return _to_out(user)


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("user:delete")),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    db.delete(user)
    db.commit()
    return {"ok": True}
