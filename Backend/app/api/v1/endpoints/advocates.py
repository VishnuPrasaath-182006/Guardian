from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from sqlalchemy.orm import Session
from app.db.init_db import get_db
from app.services.advocate_service import advocate_service
from app.schemas.advocate import AdvocateResponse
from app.models.advocate_profile import Advocate

router = APIRouter()

@router.get("", response_model=List[AdvocateResponse])
@router.get("/", response_model=List[AdvocateResponse])
def get_advocates(
    region: Optional[str] = Query(None),
    case: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    return advocate_service.get_all(db, region=region, case=case, search=search)

@router.get("/{advocate_id}", response_model=AdvocateResponse)
def get_advocate(
    advocate_id: int,
    db: Session = Depends(get_db)
):
    return advocate_service.get_by_id(db, advocate_id)

@router.put("/{advocate_id}", response_model=AdvocateResponse)
def update_advocate(
    advocate_id: int,
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    return advocate_service.update(db, advocate_id, payload)

@router.delete("/{advocate_id}")
def delete_advocate(
    advocate_id: int,
    db: Session = Depends(get_db)
):
    success = advocate_service.delete(db, advocate_id)
    return {"status": "deleted" if success else "failed"}
