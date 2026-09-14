import os
import shutil
import uuid
import logging
from datetime import datetime
from typing import List, Optional, Dict
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, WebSocket, WebSocketDisconnect, Query, status
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from db.db import get_db, DirectMessageDAO

logger = logging.getLogger("GuardianDirectMessages")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

router = APIRouter(prefix="/api/direct_messages", tags=["WhatsApp-Style Direct Lawyer Messaging"])

# Secure Upload Directory
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads" / "direct_messages"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ----------------- Real-Time WebSocket Connection Manager -----------------

class ConnectionManager:
    def __init__(self):
        # Map user_id.lower() -> List[WebSocket]
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        key = str(user_id).strip().lower()
        if key not in self.active_connections:
            self.active_connections[key] = []
        self.active_connections[key].append(websocket)
        logger.info(f"WebSocket connected for user: {user_id} (active: {len(self.active_connections[key])})")

    def disconnect(self, user_id: str, websocket: WebSocket):
        key = str(user_id).strip().lower()
        if key in self.active_connections:
            if websocket in self.active_connections[key]:
                self.active_connections[key].remove(websocket)
            if not self.active_connections[key]:
                del self.active_connections[key]
        logger.info(f"WebSocket disconnected for user: {user_id}")

    async def send_personal_message(self, recipient_id: str, data: dict):
        key = str(recipient_id).strip().lower()
        if key in self.active_connections:
            for connection in self.active_connections[key]:
                try:
                    await connection.send_json(data)
                except Exception as e:
                    logger.warning(f"Failed to send WS message to {recipient_id}: {e}")

manager = ConnectionManager()

# ----------------- Request / Response Models -----------------

class ConnectRequest(BaseModel):
    user_id: str
    user_name: str
    user_role: Optional[str] = "User"
    lawyer_id: str
    lawyer_name: str
    lawyer_role: Optional[str] = "Advocate"
    user_avatar: Optional[str] = "/download.jpg"
    lawyer_avatar: Optional[str] = "/download.jpg"

class SendMessageRequest(BaseModel):
    conv_key: str
    sender_id: str
    sender_name: str
    sender_role: Optional[str] = "User"
    recipient_id: str
    recipient_name: str
    text: str

class MarkReadRequest(BaseModel):
    conv_key: str
    recipient_id: str

# ----------------- Sample Initial Data Initializer -----------------

ALLOWED_INDIVIDUALS = [
    {"name": "Udhayakumar", "slug": "udhayakumar"},
    {"name": "Vishnu prasaath S", "slug": "vishnu_prasaath"},
    {"name": "Sriraam", "slug": "sriraam"},
    {"name": "Sethumadhavan", "slug": "sethumadhavan"}
]

def get_canonical_identity(raw_val: str, role: str = "User"):
    """
    Returns (canonical_display_name, canonical_entity_id, canonical_role).
    Role is strictly either 'User' or 'Advocate'.
    Entity ID is 'user_<slug>' or 'advocate_<slug>'.
    """
    is_adv = "advocate" in str(role).lower() or (raw_val and "advocate" in str(raw_val).lower())
    clean_role = "Advocate" if is_adv else "User"
    role_prefix = "advocate" if is_adv else "user"

    s = str(raw_val or "").lower().replace("adv.", "").replace("advocate", "").replace("client", "").replace("user", "").strip()

    if "vishnu" in s or "prasaath" in s:
        name = "Vishnu prasaath S"
        slug = "vishnu_prasaath"
    elif "sriraam" in s or "sriram" in s:
        name = "Sriraam"
        slug = "sriraam"
    elif "sethu" in s:
        name = "Sethumadhavan"
        slug = "sethumadhavan"
    elif "udhay" in s:
        name = "Udhayakumar"
        slug = "udhayakumar"
    else:
        # Fallback to Vishnu prasaath S
        name = "Vishnu prasaath S"
        slug = "vishnu_prasaath"

    entity_id = f"{role_prefix}_{slug}"
    return name, entity_id, clean_role


def canonicalize_peer(raw_name_or_id: str, peer_role: str = "Advocate"):
    """Helper to canonicalize any peer entity."""
    return get_canonical_identity(raw_name_or_id, peer_role)


def ensure_initial_channels_for_user(db: Session, user_id: str, user_name: str = "Legal Client", user_role: str = "User"):
    """
    Ensures that default 1-to-1 consultation channels exist for the requesting user/lawyer
    with strictly isolated conversation keys.
    """
    from Schema.model import DirectMessage, DirectConversation

    c_name, c_id, c_role = get_canonical_identity(user_id or user_name, user_role)
    is_adv = c_role == "Advocate"

    # Counterparts are the 4 canonical individuals in the opposite role
    counterpart_role = "User" if is_adv else "Advocate"
    counterpart_prefix = "user" if is_adv else "advocate"

    for ind in ALLOWED_INDIVIDUALS:
        peer_name = ind["name"]
        peer_slug = ind["slug"]
        peer_id = f"{counterpart_prefix}_{peer_slug}"
        peer_display_name = f"Adv. {peer_name}" if counterpart_role == "Advocate" else peer_name

        user_part_id = peer_id if is_adv else c_id
        user_part_name = peer_name if is_adv else c_name
        lawyer_part_id = c_id if is_adv else peer_id
        lawyer_part_name = c_name if is_adv else peer_name

        conv = DirectMessageDAO.get_or_create_conversation(
            db=db,
            user_id=user_part_id,
            user_name=user_part_name,
            user_role="User",
            lawyer_id=lawyer_part_id,
            lawyer_name=lawyer_part_name,
            lawyer_role="Advocate",
            user_avatar="/download.jpg",
            lawyer_avatar="/download.jpg"
        )

        msg_count = db.query(DirectMessage).filter(DirectMessage.conv_key == conv.conv_key).count()
        if msg_count == 0:
            if is_adv:
                # Welcome seed from client to advocate
                intro_text = f"Hello Adv. {c_name}, I would like to consult regarding a legal matter."
                DirectMessageDAO.save_message(
                    db=db,
                    conv_key=conv.conv_key,
                    sender_id=peer_id,
                    sender_name=peer_name,
                    sender_role="User",
                    recipient_id=c_id,
                    recipient_name=c_name,
                    text=intro_text
                )
            else:
                # Welcome seed from advocate to client
                intro_text = f"Hello {c_name}, I am {peer_display_name}. How can I assist you with your legal matter today?"
                DirectMessageDAO.save_message(
                    db=db,
                    conv_key=conv.conv_key,
                    sender_id=peer_id,
                    sender_name=peer_display_name,
                    sender_role="Advocate",
                    recipient_id=c_id,
                    recipient_name=c_name,
                    text=intro_text
                )

    return DirectMessageDAO.get_user_conversations(db, c_id)


# ----------------- REST API Endpoints -----------------

@router.post("/connect")
def connect_lawyer(data: ConnectRequest, db: Session = Depends(get_db)):
    """
    Connect a specific user to a specific lawyer (or vice-versa).
    Creates or retrieves the private 1-to-1 conversation key.
    """
    try:
        from Schema.model import DirectMessage

        u_name, u_id, _ = get_canonical_identity(data.user_id or data.user_name, data.user_role or "User")
        l_name, l_id, _ = get_canonical_identity(data.lawyer_id or data.lawyer_name, data.lawyer_role or "Advocate")

        conv = DirectMessageDAO.get_or_create_conversation(
            db=db,
            user_id=u_id,
            user_name=u_name,
            user_role="User",
            lawyer_id=l_id,
            lawyer_name=l_name,
            lawyer_role="Advocate",
            user_avatar=data.user_avatar or "/download.jpg",
            lawyer_avatar=data.lawyer_avatar or "/download.jpg"
        )

        existing_count = db.query(DirectMessage).filter(DirectMessage.conv_key == conv.conv_key).count()
        if existing_count == 0:
            thank_you_text = f"Thank you for connecting with Adv. {l_name}! Your consultation channel is active."
            DirectMessageDAO.save_message(
                db=db,
                conv_key=conv.conv_key,
                sender_id=l_id,
                sender_name=f"Adv. {l_name}",
                sender_role="Advocate",
                recipient_id=u_id,
                recipient_name=u_name,
                text=thank_you_text
            )

        return {
            "status": "success",
            "message": "Connected to private direct channel",
            "conversation": {
                "id": conv.id,
                "conv_key": conv.conv_key,
                "user_id": conv.user_id,
                "user_name": conv.user_name,
                "lawyer_id": conv.lawyer_id,
                "lawyer_name": conv.lawyer_name,
                "last_message": conv.last_message,
                "last_message_time": conv.last_message_time.isoformat() if conv.last_message_time else None
            }
        }
    except Exception as e:
        logger.error(f"Error in connect_lawyer: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations")
def get_user_conversations(
    user_id: str = Query(..., description="ID or email of requesting user/lawyer"),
    user_name: Optional[str] = Query("Legal User", description="Display name"),
    user_role: Optional[str] = Query("User", description="User or Advocate"),
    db: Session = Depends(get_db)
):
    """
    Fetches all 1-to-1 direct conversations where requesting user is an authorized participant.
    Strictly filters to the 4 allowed names and deduplicates so no name is repeated.
    """
    try:
        c_name, c_id, c_role = get_canonical_identity(user_id or user_name, user_role or "User")
        conversations = ensure_initial_channels_for_user(db, c_id, c_name, c_role)

        result = []
        seen_peers = set()
        req = c_id.lower()

        for c in conversations:
            # Determine peer details relative to requesting user
            if str(c.user_id).strip().lower() == req:
                peer_id = c.lawyer_id
                raw_peer_name = c.lawyer_name
                peer_role = "Advocate"
                peer_avatar = c.lawyer_avatar
            elif str(c.lawyer_id).strip().lower() == req:
                peer_id = c.user_id
                raw_peer_name = c.user_name
                peer_role = "User"
                peer_avatar = c.user_avatar
            else:
                # Not a participant of this conversation
                continue

            peer_name, peer_canonical_id, _ = get_canonical_identity(peer_id or raw_peer_name, peer_role)

            if peer_name in seen_peers:
                continue
            seen_peers.add(peer_name)

            displayName = f"Adv. {peer_name}" if peer_role == "Advocate" else peer_name

            # Calculate unread messages count for requesting user
            from Schema.model import DirectMessage
            unread_count = db.query(DirectMessage).filter(
                DirectMessage.conv_key == c.conv_key,
                DirectMessage.is_read == False,
                DirectMessage.sender_id != c_id,
                DirectMessage.recipient_id.ilike(c_id)
            ).count()

            result.append({
                "id": c.id,
                "conv_key": c.conv_key,
                "peer_id": peer_canonical_id,
                "peer_name": displayName,
                "peer_role": peer_role,
                "peer_avatar": peer_avatar or "/download.jpg",
                "last_message": c.last_message,
                "last_message_time": c.last_message_time.isoformat() if c.last_message_time else None,
                "unread_count": unread_count,
                "user_id": c.user_id,
                "user_name": c.user_name,
                "lawyer_id": c.lawyer_id,
                "lawyer_name": c.lawyer_name
            })

        return {
            "status": "success",
            "count": len(result),
            "conversations": result
        }
    except Exception as e:
        logger.error(f"Error in get_user_conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/messages")
def get_messages(
    conv_key: str = Query(..., description="Unique conversation key"),
    requester_id: str = Query(..., description="ID or email of caller requesting history"),
    db: Session = Depends(get_db)
):
    """
    Fetch message history for a specific 1-to-1 conversation.
    STRICT PRIVACY ENFORCEMENT: If requester is not the user or lawyer of this conversation,
    access is rejected with 403 Forbidden.
    Automatically marks incoming messages as read for requester.
    """
    try:
        if not DirectMessageDAO.is_participant(db, conv_key, requester_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: You are not an authorized participant of this private channel."
            )

        # Mark messages as read when fetched by participant
        DirectMessageDAO.mark_as_read(db, conv_key, requester_id)

        messages = DirectMessageDAO.get_messages(db, conv_key, requester_id)
        result = []
        for m in messages:
            result.append({
                "id": m.id,
                "conv_key": m.conv_key,
                "sender_id": m.sender_id,
                "sender_name": m.sender_name,
                "sender_role": m.sender_role,
                "recipient_id": m.recipient_id,
                "recipient_name": m.recipient_name,
                "text": m.text,
                "file_url": m.file_url,
                "file_name": m.file_name,
                "file_type": m.file_type,
                "file_size": m.file_size,
                "is_read": m.is_read,
                "created_at": m.created_at.isoformat() if m.created_at else None
            })
        return {
            "status": "success",
            "count": len(result),
            "messages": result
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in get_messages: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/send")
async def send_message(data: SendMessageRequest, db: Session = Depends(get_db)):
    """
    Sends a 1-to-1 text message to a specific lawyer or client.
    Ensures message is saved and dispatched to recipient's WebSocket in real time.
    """
    try:
        s_name, s_id, s_role = get_canonical_identity(data.sender_id or data.sender_name, data.sender_role or "User")
        r_role = "Advocate" if s_role == "User" else "User"
        r_name, r_id, _ = get_canonical_identity(data.recipient_id or data.recipient_name, r_role)

        if not DirectMessageDAO.is_participant(db, data.conv_key, s_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: You are not authorized to send messages in this conversation."
            )

        msg = DirectMessageDAO.save_message(
            db=db,
            conv_key=data.conv_key,
            sender_id=s_id,
            sender_name=s_name,
            sender_role=s_role,
            recipient_id=r_id,
            recipient_name=f"Adv. {r_name}" if r_role == "Advocate" else r_name,
            text=data.text
        )

        payload = {
            "type": "new_message",
            "message": {
                "id": msg.id,
                "conv_key": msg.conv_key,
                "sender_id": msg.sender_id,
                "sender_name": msg.sender_name,
                "sender_role": msg.sender_role,
                "recipient_id": msg.recipient_id,
                "recipient_name": msg.recipient_name,
                "text": msg.text,
                "file_url": None,
                "file_name": None,
                "created_at": msg.created_at.isoformat() if msg.created_at else None
            }
        }

        # Dispatch real-time message to recipient
        await manager.send_personal_message(data.recipient_id, payload)

        return {
            "status": "success",
            "message": payload["message"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in send_message: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    conv_key: str = Form(...),
    sender_id: str = Form(...),
    sender_name: str = Form(...),
    sender_role: str = Form("User"),
    recipient_id: str = Form(...),
    recipient_name: str = Form(...),
    text: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Upload a confidential file (PDF, Docx, Image, Evidence) securely sent ONLY to the specific lawyer.
    Files are saved with unique UUIDs and protected by participant authorization checks.
    """
    try:
        if not DirectMessageDAO.is_participant(db, conv_key, sender_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: You are not authorized to upload files to this conversation."
            )

        # Generate secure unique file name
        ext = os.path.splitext(file.filename)[1]
        unique_file_id = f"doc_{uuid.uuid4().hex[:12]}{ext}"
        target_path = UPLOAD_DIR / unique_file_id

        # Save file to disk
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(target_path)
        file_url = f"/api/direct_messages/file/{unique_file_id}"

        # Save record in DB
        msg = DirectMessageDAO.save_message(
            db=db,
            conv_key=conv_key,
            sender_id=sender_id,
            sender_name=sender_name,
            sender_role=sender_role,
            recipient_id=recipient_id,
            recipient_name=recipient_name,
            text=text or f"Shared confidential file: {file.filename}",
            file_url=file_url,
            file_name=file.filename,
            file_type=file.content_type or ext,
            file_size=file_size
        )

        payload = {
            "type": "new_file_message",
            "message": {
                "id": msg.id,
                "conv_key": msg.conv_key,
                "sender_id": msg.sender_id,
                "sender_name": msg.sender_name,
                "sender_role": msg.sender_role,
                "recipient_id": msg.recipient_id,
                "recipient_name": msg.recipient_name,
                "text": msg.text,
                "file_url": msg.file_url,
                "file_name": msg.file_name,
                "file_type": msg.file_type,
                "file_size": msg.file_size,
                "created_at": msg.created_at.isoformat() if msg.created_at else None
            }
        }

        # Dispatch real-time notification to recipient lawyer/client
        await manager.send_personal_message(recipient_id, payload)

        return {
            "status": "success",
            "message": payload["message"]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in upload_file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/file/{filename}")
def download_file(
    filename: str,
    requester_id: str = Query(..., description="User ID requesting to view/download file"),
    db: Session = Depends(get_db)
):
    """
    Secure file download endpoint.
    STRICT ACCESS CONTROL: Verifies that requester_id is either the sender or recipient
    of the message containing this file. Unauthorized requests will be rejected with 403 Forbidden.
    """
    file_path = UPLOAD_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Requested file not found on server.")

    # Lookup message associated with this file
    msg = DirectMessageDAO.get_message_by_file(db, filename)
    if not msg:
        # Fallback check on conversation key
        raise HTTPException(status_code=404, detail="File metadata record not found.")

    # Strict permission check: only sender or recipient (or conversation participant)
    req = str(requester_id).strip().lower()
    is_sender = str(msg.sender_id).strip().lower() == req
    is_recipient = str(msg.recipient_id).strip().lower() == req
    is_part = DirectMessageDAO.is_participant(db, msg.conv_key, req)

    if not (is_sender or is_recipient or is_part):
        logger.warning(f"Security Alert: Unauthorized file access attempt by {requester_id} for file {filename}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: You do not have permission to view or download this private file."
        )

    # Return secure file response
    return FileResponse(
        path=str(file_path),
        filename=msg.file_name or filename,
        media_type=msg.file_type or "application/octet-stream"
    )


@router.post("/mark_read")
def mark_messages_read(data: MarkReadRequest, db: Session = Depends(get_db)):
    """Marks messages as read for recipient."""
    try:
        DirectMessageDAO.mark_as_read(db, data.conv_key, data.recipient_id)
        return {"status": "success", "message": "Marked as read"}
    except Exception as e:
        logger.error(f"Error in mark_messages_read: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ----------------- WebSocket Live Connection -----------------

@router.websocket("/ws/{user_id}")
async def direct_messages_websocket(websocket: WebSocket, user_id: str, db: Session = Depends(get_db)):
    """
    Live WebSocket for real-time 1-to-1 WhatsApp-style chat between users and lawyers.
    """
    await manager.connect(user_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            event_type = data.get("type")

            if event_type == "send_message":
                conv_key = data.get("conv_key")
                sender_id = data.get("sender_id", user_id)
                sender_name = data.get("sender_name", "Legal User")
                sender_role = data.get("sender_role", "User")
                recipient_id = data.get("recipient_id")
                recipient_name = data.get("recipient_name", "Advocate")
                text = data.get("text")

                if conv_key and recipient_id and text:
                    if DirectMessageDAO.is_participant(db, conv_key, sender_id):
                        msg = DirectMessageDAO.save_message(
                            db=db,
                            conv_key=conv_key,
                            sender_id=sender_id,
                            sender_name=sender_name,
                            sender_role=sender_role,
                            recipient_id=recipient_id,
                            recipient_name=recipient_name,
                            text=text
                        )
                        payload = {
                            "type": "new_message",
                            "message": {
                                "id": msg.id,
                                "conv_key": msg.conv_key,
                                "sender_id": msg.sender_id,
                                "sender_name": msg.sender_name,
                                "sender_role": msg.sender_role,
                                "recipient_id": msg.recipient_id,
                                "recipient_name": msg.recipient_name,
                                "text": msg.text,
                                "created_at": msg.created_at.isoformat() if msg.created_at else None
                            }
                        }
                        # Send to recipient and echo to sender
                        await manager.send_personal_message(recipient_id, payload)
                        await websocket.send_json(payload)

            elif event_type == "typing":
                recipient_id = data.get("recipient_id")
                if recipient_id:
                    await manager.send_personal_message(recipient_id, {
                        "type": "typing",
                        "sender_id": user_id,
                        "conv_key": data.get("conv_key")
                    })

    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
    except Exception as e:
        logger.warning(f"WebSocket error for user {user_id}: {e}")
        manager.disconnect(user_id, websocket)
