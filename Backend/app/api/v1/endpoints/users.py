from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.db.init_db import get_db
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter()

@router.get("", response_model=List[UserResponse])
@router.get("/", response_model=List[UserResponse])
def get_users(
    region: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    try:
        query = db.query(User).filter(User.is_active == True)
        if region:
            query = query.filter(User.region.ilike(f"%{region}%"))
        if search:
            query = query.filter(
                (User.name.ilike(f"%{search}%")) |
                (User.region.ilike(f"%{search}%")) |
                (User.costPreferences.ilike(f"%{search}%"))
            )
        return query.order_by(User.created_at.desc(), User.id.desc()).all()
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database service is temporarily unavailable.")

@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    for key, value in payload.items():
        if hasattr(user, key) and value is not None and key != "id":
            setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return user

@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    db.commit()
    return {"status": "deleted"}
