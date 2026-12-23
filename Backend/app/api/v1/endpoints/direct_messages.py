from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Body
from sqlalchemy.orm import Session
from app.db.init_db import get_db
from app.services.chat_service import chat_service
from app.schemas.message import MessageSendRequest
from app.websockets.connection_manager import ws_manager

router = APIRouter()

@router.post("/connect")
def connect_lawyer(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    user_id = payload.get("user_id")
    user_name = payload.get("user_name")
    user_role = payload.get("user_role", "User")
    lawyer_id = payload.get("lawyer_id")
    lawyer_name = payload.get("lawyer_name")
    lawyer_role = payload.get("lawyer_role", "Advocate")
    lawyer_avatar = payload.get("lawyer_avatar", "/download.jpg")

    if not user_id or not lawyer_id:
        raise HTTPException(status_code=400, detail="user_id and lawyer_id are required")

    conv = chat_service.connect_or_get_conversation(
        db=db,
        user_id_raw=user_id,
        user_name=user_name,
        user_role=user_role,
        lawyer_id_raw=lawyer_id,
        lawyer_name=lawyer_name,
        lawyer_role=lawyer_role,
        lawyer_avatar=lawyer_avatar
    )
    return {"status": "connected", "conversation": conv}

@router.get("/conversations")
def get_conversations(
    user_id: Optional[str] = Query(None),
    user_name: Optional[str] = Query(None),
    user_role: str = Query("User"),
    entity_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    target_id = user_id or entity_id
    if not target_id:
        raise HTTPException(status_code=400, detail="user_id is required")

    conversations = chat_service.get_conversations_for_entity(
        db=db,
        entity_id_raw=target_id,
        entity_name=user_name,
        entity_role=user_role
    )
    return {"conversations": conversations}

@router.get("/messages")
def get_messages(
    conv_key: str = Query(...),
    requester_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    messages = chat_service.get_messages(
        db=db,
        conv_key=conv_key,
        requester_id_raw=requester_id
    )
    return {"messages": messages}

from datetime import datetime
import time

# In-memory notification store for real-time notifications
IN_MEMORY_NOTIFICATIONS: List[Dict[str, Any]] = []

@router.get("/notifications")
def get_notifications(
    user_id: str = Query(...),
    db: Session = Depends(get_db)
):
    norm_id = str(user_id).strip().lower()
    user_notifs = [
        n for n in IN_MEMORY_NOTIFICATIONS
        if str(n.get("recipient_id", "")).strip().lower() == norm_id or
           str(n.get("recipient_id", "")).strip().lower().endswith(f"_{norm_id}") or
           norm_id.endswith(f"_{str(n.get('recipient_id', '')).strip().lower()}")
    ]
    return {"notifications": user_notifs}

@router.post("/notify_connection")
async def notify_connection(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    recipient_id = payload.get("recipient_id")
    sender_id = payload.get("sender_id")
    sender_name = payload.get("sender_name", "Guardian User")
    sender_role = payload.get("sender_role", "User")
    sender_avatar = payload.get("sender_avatar", "/download.jpg")
    sender_headline = payload.get("sender_headline", "")
    notif_type = payload.get("type", "connection_request")

    if not recipient_id or not sender_id:
        raise HTTPException(status_code=400, detail="recipient_id and sender_id are required")

    notif_id = f"notif_{int(time.time() * 1000)}_{sender_id}"
    notif_item = {
        "id": notif_id,
        "type": notif_type,
        "recipient_id": str(recipient_id),
        "sender_id": str(sender_id),
        "sender_name": sender_name,
        "sender_role": sender_role,
        "sender_avatar": sender_avatar,
        "sender_headline": sender_headline or f"{sender_role} on Guardian Legal Network",
        "timestamp": datetime.utcnow().isoformat(),
        "read": False,
        "status": "pending"
    }

    # Avoid duplicate pending requests
    existing = next((n for n in IN_MEMORY_NOTIFICATIONS if n["recipient_id"] == str(recipient_id) and n["sender_id"] == str(sender_id) and n["status"] == "pending"), None)
    if not existing:
        IN_MEMORY_NOTIFICATIONS.insert(0, notif_item)

    # Broadcast real-time WebSocket notification to recipient
    ws_payload = {
        "type": "notification",
        "notif_type": "connection_request",
        "notification": notif_item
    }
    await ws_manager.send_personal_message(ws_payload, str(recipient_id))

    return {"status": "ok", "notification": notif_item}

@router.post("/accept_connection")
async def accept_connection(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    notif_id = payload.get("notif_id")
    recipient_id = payload.get("recipient_id") # Person accepting
    recipient_name = payload.get("recipient_name", "Guardian User")
    recipient_role = payload.get("recipient_role", "User")
    recipient_avatar = payload.get("recipient_avatar", "/download.jpg")
    sender_id = payload.get("sender_id") # Person who sent request
    sender_name = payload.get("sender_name", "Advocate / User")
    sender_role = payload.get("sender_role", "Advocate")

    if not recipient_id or not sender_id:
        raise HTTPException(status_code=400, detail="recipient_id and sender_id are required")

    # Connect in database
    if recipient_role.lower() == "advocate":
        conv = chat_service.connect_or_get_conversation(
            db=db,
            user_id_raw=sender_id,
            user_name=sender_name,
            user_role=sender_role or "User",
            lawyer_id_raw=recipient_id,
            lawyer_name=recipient_name,
            lawyer_role="Advocate",
            lawyer_avatar=recipient_avatar
        )
    else:
        conv = chat_service.connect_or_get_conversation(
            db=db,
            user_id_raw=recipient_id,
            user_name=recipient_name,
            user_role="User",
            lawyer_id_raw=sender_id,
            lawyer_name=sender_name,
            lawyer_role=sender_role or "Advocate",
            lawyer_avatar="/download.jpg"
        )

    # Update in-memory notification
    for n in IN_MEMORY_NOTIFICATIONS:
        if n.get("id") == notif_id or (n.get("recipient_id") == str(recipient_id) and n.get("sender_id") == str(sender_id)):
            n["status"] = "accepted"
            n["read"] = True

    # Create and send acceptance notification to the sender
    accept_notif = {
        "id": f"notif_acc_{int(time.time() * 1000)}",
        "type": "connection_accepted",
        "recipient_id": str(sender_id),
        "sender_id": str(recipient_id),
        "sender_name": recipient_name,
        "sender_role": recipient_role,
        "sender_avatar": recipient_avatar,
        "sender_headline": f"{recipient_role} on Guardian Legal Network",
        "timestamp": datetime.utcnow().isoformat(),
        "read": False,
        "status": "accepted",
        "conv_key": conv.get("conv_key") if isinstance(conv, dict) else getattr(conv, "conv_key", "")
    }
    IN_MEMORY_NOTIFICATIONS.insert(0, accept_notif)

    # Broadcast real-time WebSocket notification to original sender
    ws_payload = {
        "type": "notification",
        "notif_type": "connection_accepted",
        "notification": accept_notif
    }
    await ws_manager.send_personal_message(ws_payload, str(sender_id))

    return {"status": "accepted", "conversation": conv, "notification": accept_notif}

@router.post("/reject_connection")
async def reject_connection(
    payload: Dict[str, Any] = Body(...)
):
    notif_id = payload.get("notif_id")
    recipient_id = payload.get("recipient_id")
    sender_id = payload.get("sender_id")

    for n in IN_MEMORY_NOTIFICATIONS:
        if n.get("id") == notif_id or (n.get("recipient_id") == str(recipient_id) and n.get("sender_id") == str(sender_id)):
            n["status"] = "rejected"
            n["read"] = True

    return {"status": "rejected"}

@router.post("/notifications/mark_read")
def mark_notification_read(
    payload: Dict[str, Any] = Body(...)
):
    notif_id = payload.get("notif_id")
    user_id = payload.get("user_id")

    for n in IN_MEMORY_NOTIFICATIONS:
        if notif_id and n.get("id") == notif_id:
            n["read"] = True
        elif user_id and n.get("recipient_id") == str(user_id):
            n["read"] = True

    return {"status": "ok"}

@router.post("/send")
async def send_message(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    conv_key = payload.get("conv_key")
    sender_id = payload.get("sender_id")
    sender_name = payload.get("sender_name")
    sender_role = payload.get("sender_role", "User")
    recipient_id = payload.get("recipient_id")
    recipient_name = payload.get("recipient_name")
    text = payload.get("text")
    file_url = payload.get("file_url")

    if not conv_key or sender_id is None or recipient_id is None:
        raise HTTPException(status_code=400, detail="conv_key, sender_id and recipient_id are required")

    msg = chat_service.send_message(
        db=db,
        conv_key=conv_key,
        sender_id_raw=sender_id,
        sender_name=sender_name,
        sender_role=sender_role,
        recipient_id_raw=recipient_id,
        recipient_name=recipient_name,
        text=text,
        file_url=file_url
    )

    # Real-time WebSocket broadcasting to conversation room
    await ws_manager.broadcast_to_room({
        "type": "chat_message",
        "message": msg
    }, conv_key)

    # Real-time personal WebSocket notification to recipient
    notif_payload = {
        "type": "notification",
        "notif_type": "chat_message",
        "message": msg,
        "notification": {
            "id": f"msg_notif_{msg.get('id')}",
            "type": "chat_message",
            "sender_id": str(sender_id),
            "sender_name": sender_name or "Guardian Contact",
            "sender_role": sender_role,
            "sender_avatar": "/download.jpg",
            "recipient_id": str(recipient_id),
            "text": text or ("Attachment shared" if file_url else ""),
            "conv_key": conv_key,
            "timestamp": datetime.utcnow().isoformat(),
            "read": False
        }
    }
    await ws_manager.send_personal_message(notif_payload, str(recipient_id))

    return {"status": "sent", "message": msg}

@router.post("/upload")
async def upload_message_file(
    file: UploadFile = File(...),
    conv_key: str = Form(...),
    sender_id: str = Form(...),
    sender_name: Optional[str] = Form(None),
    sender_role: str = Form("User"),
    recipient_id: str = Form(...),
    recipient_name: Optional[str] = Form(None),
    text: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    file_url = await chat_service.save_uploaded_file(file)

    msg = chat_service.send_message(
        db=db,
        conv_key=conv_key,
        sender_id_raw=sender_id,
        sender_name=sender_name,
        sender_role=sender_role,
        recipient_id_raw=recipient_id,
        recipient_name=recipient_name,
        text=text,
        file_url=file_url
    )

    await ws_manager.broadcast_to_room({
        "type": "chat_message",
        "message": msg
    }, conv_key)

    notif_payload = {
        "type": "notification",
        "notif_type": "chat_message",
        "message": msg,
        "notification": {
            "id": f"msg_notif_{msg.get('id')}",
            "type": "chat_message",
            "sender_id": str(sender_id),
            "sender_name": sender_name or "Guardian Contact",
            "sender_role": sender_role,
            "sender_avatar": "/download.jpg",
            "recipient_id": str(recipient_id),
            "text": text or "Attachment shared",
            "conv_key": conv_key,
            "timestamp": datetime.utcnow().isoformat(),
            "read": False
        }
    }
    await ws_manager.send_personal_message(notif_payload, str(recipient_id))

    return {"status": "uploaded", "message": msg}

@router.post("/mark_read")
def mark_read(
    payload: Dict[str, Any] = Body(...),
    db: Session = Depends(get_db)
):
    conv_key = payload.get("conv_key")
    recipient_id = payload.get("recipient_id")
    if not conv_key or recipient_id is None:
        raise HTTPException(status_code=400, detail="conv_key and recipient_id are required")

    marked = chat_service.mark_as_read(db, conv_key, recipient_id)
    return {"status": "ok", "marked_read": marked}

