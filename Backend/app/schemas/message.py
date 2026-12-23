from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict, Field, AliasChoices


class MessageSendRequest(BaseModel):
    conv_key: str
    sender_id: int
    sender_name: Optional[str] = None
    sender_role: str 
    recipient_id: int
    recipient_name: Optional[str] = None
    text: Optional[str] = None
    file_url: Optional[str] = None


class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    sender_id: int
    sender_role: str
    recipient_id: int
    text: Optional[str] = None
    file_url: Optional[str] = None
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationResponse(BaseModel):
    id: int
    conv_key: str
    user_id: int
    advocate_id: int
    peer_name: Optional[str] = None
    peer_role: Optional[str] = None
    last_message: Optional[str] = None
    last_message_at: Optional[datetime] = None
    unread_count: int = 0

    model_config = ConfigDict(from_attributes=True)