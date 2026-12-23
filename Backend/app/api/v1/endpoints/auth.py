from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from app.db.init_db import get_db
from app.services.auth_service import auth_service, get_current_user_token
from app.schemas.user import UserSignUp, UserLogin
from app.schemas.advocate import AdvocateSignUp, AdvocateLogin
from app.models.user import User
from app.models.advocate_profile import Advocate

router = APIRouter()

@router.post("/register")
@router.post("/signup")
def register(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    role = str(payload.get("role", "")).lower()
    if role == "advocate" or "barcouncilno" in payload or "barCouncilNumber" in payload:
        return auth_service.register_advocate(db, payload)
    else:
        return auth_service.register_user(db, payload)

@router.post("/register/user")
def register_user(
    payload: UserSignUp,
    db: Session = Depends(get_db)
):
    return auth_service.register_user(db, payload)

@router.post("/register/advocate")
def register_advocate(
    payload: AdvocateSignUp,
    db: Session = Depends(get_db)
):
    return auth_service.register_advocate(db, payload)

@router.post("/login")
def login(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    email = payload.get("email")
    password = payload.get("password")
    role = payload.get("role")
    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required"
        )
    return auth_service.login(db, email, password, role)

@router.get("/me")
def get_current_profile(
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user_token),
    db: Session = Depends(get_db)
):
    if not current_user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    user_id = current_user.get("id")
    role = current_user.get("role", "User")

    if role == "Advocate":
        adv = db.query(Advocate).filter(Advocate.id == user_id).first()
        if not adv:
            raise HTTPException(status_code=404, detail="Advocate not found")
        return adv
    else:
        usr = db.query(User).filter(User.id == user_id).first()
        if not usr:
            raise HTTPException(status_code=404, detail="User not found")
        return usr
