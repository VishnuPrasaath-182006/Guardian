from typing import Optional, Dict, Any, Union
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, Depends
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core.config import settings
from app.core.security import hash_password, verify_password, create_access_token
from app.models.user import User
from app.models.advocate_profile import Advocate
from app.schemas.user import UserSignUp
from app.schemas.advocate import AdvocateSignUp
from app.db.init_db import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

class AuthService:
    def register_user(self, db: Session, user_data: Union[UserSignUp, Dict[str, Any]]) -> Dict[str, Any]:
        data = user_data.dict() if hasattr(user_data, "dict") else dict(user_data)
        email = data.get("email")

        existing_user = db.query(User).filter(User.email == email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")

        hashed_pwd = hash_password(data.get("password", ""))
        user = User(
            name=data.get("name") or data.get("username", "User"),
            region=str(data.get("region", "Chennai")),
            email=email,
            phone=data.get("phone", ""),
            password=hashed_pwd,
            aadhar=data.get("aadhar", ""),
            costPreferences=data.get("costPreferences", "Rs. 25,000"),
            image=data.get("image") or "/download.jpg",
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token({"sub": str(user.id), "email": user.email, "role": "User"})
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "phone": user.phone,
            "role": "User",
            "region": user.region,
            "costPreferences": user.costPreferences,
            "image": user.image,
            "token": token,
            "access_token": token,
            "token_type": "bearer"
        }

    def register_advocate(self, db: Session, adv_data: Union[AdvocateSignUp, Dict[str, Any]]) -> Dict[str, Any]:
        data = adv_data.dict() if hasattr(adv_data, "dict") else dict(adv_data)
        email = data.get("email")
        barcouncilno = data.get("barcouncilno") or data.get("barCouncilNumber", "")

        existing_adv = db.query(Advocate).filter(
            (Advocate.email == email) | (Advocate.barcouncilno == barcouncilno)
        ).first()
        if existing_adv:
            raise HTTPException(status_code=400, detail="Advocate email or Bar Council Number already registered")

        hashed_pwd = hash_password(data.get("password", ""))
        advocate = Advocate(
            name=data.get("name") or data.get("username", "Advocate"),
            region=str(data.get("region", "Chennai")),
            email=email,
            phone=data.get("phone", ""),
            password=hashed_pwd,
            aadhar=data.get("aadhar", ""),
            barcouncilno=barcouncilno,
            case=data.get("case") or data.get("cases", "General Practice"),
            description=data.get("description", "Legal Advocate"),
            image=data.get("image") or "/download.jpg",
            is_active=True,
            is_verified=True
        )
        db.add(advocate)
        db.commit()
        db.refresh(advocate)

        token = create_access_token({"sub": str(advocate.id), "email": advocate.email, "role": "Advocate"})
        return {
            "id": advocate.id,
            "name": advocate.name,
            "email": advocate.email,
            "phone": advocate.phone,
            "role": "Advocate",
            "region": advocate.region,
            "barcouncilno": advocate.barcouncilno,
            "case": advocate.case,
            "description": advocate.description,
            "image": advocate.image,
            "is_verified": advocate.is_verified,
            "token": token,
            "access_token": token,
            "token_type": "bearer"
        }

    def login(self, db: Session, email: str, password: str, requested_role: Optional[str] = None) -> Dict[str, Any]:
        advocate = db.query(Advocate).filter(Advocate.email == email).first()
        if advocate and verify_password(password, advocate.password):
            token = create_access_token({"sub": str(advocate.id), "email": advocate.email, "role": "Advocate"})
            return {
                "id": advocate.id,
                "name": advocate.name,
                "email": advocate.email,
                "phone": advocate.phone,
                "role": "Advocate",
                "region": advocate.region,
                "barcouncilno": advocate.barcouncilno,
                "case": advocate.case,
                "description": advocate.description,
                "image": advocate.image,
                "is_verified": advocate.is_verified,
                "token": token,
                "access_token": token,
                "token_type": "bearer"
            }

        user = db.query(User).filter(User.email == email).first()
        if user and verify_password(password, user.password):
            token = create_access_token({"sub": str(user.id), "email": user.email, "role": "User"})
            return {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "phone": user.phone,
                "role": "User",
                "region": user.region,
                "costPreferences": user.costPreferences,
                "image": user.image,
                "token": token,
                "access_token": token,
                "token_type": "bearer"
            }

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

auth_service = AuthService()

def get_current_user_token(
    token: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        role: str = payload.get("role", "User")
        if user_id is None:
            return None
        return {"id": int(user_id) if user_id.isdigit() else user_id, "role": role, "email": payload.get("email")}
    except JWTError:
        return None
