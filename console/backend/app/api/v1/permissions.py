# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_permission
from app.db import get_db
from app.models import Permission, Role, User

router = APIRouter()


class PermissionOut(BaseModel):
    id: int
    code: str
    name: str
    module: str

    class Config:
        from_attributes = True


class RoleCreate(BaseModel):
    name: str
    code: str
    description: str | None = None
    permission_codes: list[str] = []


class RoleOut(BaseModel):
    id: int
    name: str
    code: str
    description: str | None
    permissions: list[str]

    class Config:
        from_attributes = True


@router.get("/permissions", response_model=list[PermissionOut])
def list_permissions(
    db: Session = Depends(get_db), _: User = Depends(require_permission("role:read"))
):
    return db.query(Permission).order_by(Permission.module, Permission.id).all()


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    db: Session = Depends(get_db), _: User = Depends(require_permission("role:read"))
):
    roles = db.query(Role).all()
    return [
        RoleOut(
            id=r.id,
            name=r.name,
            code=r.code,
            description=r.description,
            permissions=[p.code for p in r.permissions],
        )
        for r in roles
    ]


@router.post("/roles", response_model=RoleOut)
def create_role(
    body: RoleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("role:create")),
):
    if db.query(Role).filter(Role.code == body.code).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="角色已存在")
    role = Role(name=body.name, code=body.code, description=body.description)
    if body.permission_codes:
        role.permissions = (
            db.query(Permission).filter(Permission.code.in_(body.permission_codes)).all()
        )
    db.add(role)
    db.commit()
    db.refresh(role)
    return RoleOut(
        id=role.id,
        name=role.name,
        code=role.code,
        description=role.description,
        permissions=[p.code for p in role.permissions],
    )


@router.put("/roles/{role_id}/permissions", response_model=RoleOut)
def update_role_permissions(
    role_id: int,
    body: RoleCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("role:update")),
):
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
    role.permissions = (
        db.query(Permission).filter(Permission.code.in_(body.permission_codes)).all()
    )
    db.commit()
    db.refresh(role)
    return RoleOut(
        id=role.id,
        name=role.name,
        code=role.code,
        description=role.description,
        permissions=[p.code for p in role.permissions],
    )
