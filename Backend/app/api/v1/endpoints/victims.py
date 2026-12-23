from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.db.init_db import get_db
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter()

@router.get("", response_model=List[UserResponse])
@router.get("/", response_model=List[UserResponse])
def get_victims(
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

@router.get("/{victim_id}", response_model=UserResponse)
def get_victim(
    victim_id: int,
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter(User.id == victim_id).first()
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database service is temporarily unavailable.")
    if not user:
        raise HTTPException(status_code=404, detail="Victim / User not found")
    return user
