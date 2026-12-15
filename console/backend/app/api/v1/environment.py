# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_permission
from app.db import get_db
from app.models import User
from app.services.env_reset import reset_test_environment

router = APIRouter()


@router.post("/reset")
def reset_environment(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("evaluation:run")),
):
    try:
        return reset_test_environment(db, user_id=user.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
