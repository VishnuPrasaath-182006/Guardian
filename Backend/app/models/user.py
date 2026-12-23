import uuid
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from datetime import datetime
from app.db.base import Base

class User(Base):
    __tablename__ = "Users"
    id=Column(Integer,primary_key=True,index=True)
    name=Column(String,nullable=False)
    region=Column(String,nullable=False)
    email=Column(String,nullable=False,unique=True)
    phone=Column(String,nullable=False)
    password=Column(String,nullable=False)
    aadhar=Column(String,nullable=False)
    costPreferences=Column(String,nullable=False)
    image=Column(String,nullable=False,default="/download.jpg")
    is_active = Column(Boolean, default=True)
    created_at=Column(DateTime,default=datetime.utcnow)

    
