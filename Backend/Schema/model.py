import enum
from datetime import datetime
from sqlalchemy import TIMESTAMP, Column, Integer, String, Boolean, Enum, BigInteger, Text
from db.db import Base

class UserRole(enum.Enum):
    Advocate = "Advocate"
    Client = "Client"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(20), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.Client)
    is_verified_Advocate = Column(Boolean, nullable=False, default=False)
    created_at = Column(TIMESTAMP, nullable=False, default=datetime.utcnow)
    area = Column(String(50))

class DirectConversation(Base):
    __tablename__ = "direct_conversations"
    id = Column(Integer, primary_key=True, index=True)
    conv_key = Column(String(150), unique=True, index=True, nullable=False)
    user_id = Column(String(150), index=True, nullable=False)
    user_name = Column(String(150), nullable=False)
    user_role = Column(String(50), default="User")
    user_avatar = Column(String(255), default="/download.jpg")
    lawyer_id = Column(String(150), index=True, nullable=False)
    lawyer_name = Column(String(150), nullable=False)
    lawyer_role = Column(String(50), default="Advocate")
    lawyer_avatar = Column(String(255), default="/download.jpg")
    last_message = Column(String(500), nullable=True)
    last_message_time = Column(TIMESTAMP, default=datetime.utcnow)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

class DirectMessage(Base):
    __tablename__ = "direct_messages"
    id = Column(Integer, primary_key=True, index=True)
    conv_key = Column(String(150), index=True, nullable=False)
    sender_id = Column(String(150), nullable=False)
    sender_name = Column(String(150), nullable=False)
    sender_role = Column(String(50), default="User")
    recipient_id = Column(String(150), nullable=False)
    recipient_name = Column(String(150), nullable=False)
    text = Column(Text, nullable=True)
    file_url = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_type = Column(String(100), nullable=True)
    file_size = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

class ChatbotHistory(Base):
    __tablename__ = "chatbot_history"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(150), index=True, nullable=False)
    user_id = Column(String(150), nullable=True, index=True)
    user_query = Column(Text, nullable=False)
    bot_response = Column(Text, nullable=False)
    category = Column(String(100), nullable=True)
    speed = Column(String(50), default="Detailed")
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

