from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from app.models.advocate_profile import Advocate

class AdvocateService:
    def get_all(
        self,
        db: Session,
        region: Optional[str] = None,
        case: Optional[str] = None,
        search: Optional[str] = None
    ) -> List[Advocate]:
        try:
            query = db.query(Advocate).filter(Advocate.is_active == True)
            if region:
                query = query.filter(Advocate.region.ilike(f"%{region}%"))
            if case:
                query = query.filter(Advocate.case.ilike(f"%{case}%"))
            if search:
                query = query.filter(
                    (Advocate.name.ilike(f"%{search}%")) |
                    (Advocate.case.ilike(f"%{search}%")) |
                    (Advocate.region.ilike(f"%{search}%")) |
                    (Advocate.description.ilike(f"%{search}%"))
                )
            return query.order_by(Advocate.created_at.desc(), Advocate.id.desc()).all()
        except SQLAlchemyError:
            raise HTTPException(status_code=503, detail="Database service is temporarily unavailable.")

    def get_by_id(self, db: Session, advocate_id: int) -> Advocate:
        try:
            advocate = db.query(Advocate).filter(Advocate.id == advocate_id).first()
        except SQLAlchemyError:
            raise HTTPException(status_code=503, detail="Database service is temporarily unavailable.")
        if not advocate:
            raise HTTPException(status_code=404, detail="Advocate not found")
        return advocate

    def update(self, db: Session, advocate_id: int, update_data: Dict[str, Any]) -> Advocate:
        advocate = self.get_by_id(db, advocate_id)
        for key, value in update_data.items():
            if hasattr(advocate, key) and value is not None and key != "id":
                setattr(advocate, key, value)
        db.commit()
        db.refresh(advocate)
        return advocate

    def delete(self, db: Session, advocate_id: int) -> bool:
        advocate = self.get_by_id(db, advocate_id)
        advocate.is_active = False
        db.commit()
        return True

advocate_service = AdvocateService()
