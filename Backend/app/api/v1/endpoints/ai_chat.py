from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Body, Query
from sqlalchemy.orm import Session
from app.db.init_db import get_db
from app.services.chat_service import chat_service
from app.ai.rag_engine import rag_engine
from app.schemas.ai_chat import (
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    ChatSessionDetailResponse,
    ChatResponse
)
from app.models.ai_history import ChatSession, ChatMessage

router = APIRouter()

@router.post("/chat")
async def send_chat_message(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    message = payload.get("message") or payload.get("prompt") or payload.get("content", "")
    speed = payload.get("speed", "Detailed")
    api_key = payload.get("api_key")
    history = payload.get("history", [])
    session_id = payload.get("session_id")
    user_id = payload.get("user_id")
    language = payload.get("language", "en-IN")

    if not message:
        raise HTTPException(status_code=400, detail="Message is required")

    ai_result = await rag_engine.query_with_meta(
        prompt=message,
        history=history,
        custom_api_key=api_key,
        speed=speed
    )
    response_text = ai_result["response"]

    user_msg_resp = None
    assistant_msg_resp = None

    if session_id:
        try:
            session = chat_service.get_ai_session(db, session_id)
            user_msg = chat_service.add_ai_message(db, session_id, "user", message)
            bot_msg = chat_service.add_ai_message(db, session_id, "assistant", response_text)
            user_msg_resp = ChatMessageResponse.model_validate(user_msg) if hasattr(ChatMessageResponse, "model_validate") else None
            assistant_msg_resp = ChatMessageResponse.model_validate(bot_msg) if hasattr(ChatMessageResponse, "model_validate") else None
        except Exception:
            pass

    return {
        "response": response_text,
        "reply": response_text,
        "provider": ai_result.get("provider"),
        "model": ai_result.get("model"),
        "session_id": session_id,
        "user_message": user_msg_resp,
        "assistant_message": assistant_msg_resp
    }

@router.post("/clear_history")
def clear_history(
    payload: Optional[Dict[str, Any]] = Body(None),
    db: Session = Depends(get_db)
):
    user_id = payload.get("user_id") if payload else None
    chat_service.clear_ai_history(db, user_id=user_id)
    return {"status": "cleared", "message": "History cleared successfully"}

@router.post("/sessions", response_model=ChatSessionResponse)
def create_session(
    payload: ChatSessionCreate,
    user_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    session = chat_service.create_ai_session(
        db=db,
        user_id=user_id,
        title=payload.title or "New Legal Consultation",
        language=payload.language.value if hasattr(payload.language, "value") else str(payload.language)
    )
    return session

@router.get("/sessions", response_model=List[ChatSessionResponse])
def get_sessions(
    user_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    return chat_service.get_ai_sessions(db, user_id=user_id)

@router.get("/sessions/{session_id}", response_model=ChatSessionDetailResponse)
def get_session_detail(
    session_id: int,
    db: Session = Depends(get_db)
):
    return chat_service.get_ai_session(db, session_id)

@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    db: Session = Depends(get_db)
):
    session = chat_service.get_ai_session(db, session_id)
    db.delete(session)
    db.commit()
    return {"status": "deleted"}
