from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class LanguageCode(str, Enum):
    ENGLISH = "en-IN"
    HINDI = "hi-IN"
    TAMIL = "ta-IN"
    TELUGU = "te-IN"
    KANNADA = "kn-IN"
    MALAYALAM = "ml-IN"
    MARATHI = "mr-IN"
    BENGALI = "bn-IN"

class ChatMessageCreate(BaseModel):
    role:str
    content: str


class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str  
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    title: Optional[str] = None
    language: LanguageCode = LanguageCode.ENGLISH


class ChatSessionResponse(BaseModel):
    id: int
    user_id: int
    title: str
    language: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatSessionDetailResponse(ChatSessionResponse):
    messages: List[ChatMessageResponse] = []


class ChatResponse(BaseModel):
    response:str
    reply: Optional[str] = None
    session_id: Optional[int] = None
    user_message: Optional[ChatMessageResponse]=None
    assistant_message: Optional[ChatMessageResponse]=None