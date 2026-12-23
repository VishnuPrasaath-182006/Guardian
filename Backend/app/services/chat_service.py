import os
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc
from fastapi import HTTPException, UploadFile
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.models.advocate_profile import Advocate
from app.models.ai_history import ChatSession, ChatMessage
from app.core.config import settings

def make_conv_key(id1: Any, id2: Any) -> str:
    a = str(id1).strip().lower()
    b = str(id2).strip().lower()
    first, second = sorted([a, b])
    return f"conv_{first}__{second}"

class ChatService:
    def resolve_entity(self, db: Session, raw: Any, default_role: str = "User") -> Dict[str, Any]:
        s = str(raw).strip()
        lower = s.lower()

        if "advocate" in lower or default_role.lower() == "advocate":
            digits = "".join(filter(str.isdigit, s))
            if digits:
                adv = db.query(Advocate).filter(Advocate.id == int(digits)).first()
                if adv:
                    return {"id": adv.id, "role": "Advocate", "name": adv.name, "avatar": adv.image, "obj": adv}

            name_query = lower.replace("advocate_", "").replace("adv.", "").replace("advocate", "").replace("_", " ").strip()
            if name_query:
                adv = db.query(Advocate).filter(
                    (Advocate.name.ilike(f"%{name_query}%")) |
                    (Advocate.email.ilike(f"%{name_query}%"))
                ).first()
                if adv:
                    return {"id": adv.id, "role": "Advocate", "name": adv.name, "avatar": adv.image, "obj": adv}

            first_adv = db.query(Advocate).first()
            if first_adv:
                return {"id": first_adv.id, "role": "Advocate", "name": first_adv.name, "avatar": first_adv.image, "obj": first_adv}

        digits = "".join(filter(str.isdigit, s))
        if digits:
            usr = db.query(User).filter(User.id == int(digits)).first()
            if usr:
                return {"id": usr.id, "role": "User", "name": usr.name, "avatar": usr.image, "obj": usr}

        name_query = lower.replace("user_", "").replace("client_", "").replace("user", "").replace("_", " ").strip()
        if name_query:
            usr = db.query(User).filter(
                (User.name.ilike(f"%{name_query}%")) |
                (User.email.ilike(f"%{name_query}%"))
            ).first()
            if usr:
                return {"id": usr.id, "role": "User", "name": usr.name, "avatar": usr.image, "obj": usr}

        first_usr = db.query(User).first()
        if first_usr:
            return {"id": first_usr.id, "role": "User", "name": first_usr.name, "avatar": first_usr.image, "obj": first_usr}

        return {"id": 1, "role": "User", "name": "User #1", "avatar": "/download.jpg", "obj": None}

    def resolve_conversation(self, db: Session, conv_key: str, u_num: Optional[int] = None, a_num: Optional[int] = None) -> Optional[Conversation]:
        conv = db.query(Conversation).filter(Conversation.conv_key == conv_key).first()
        if conv:
            return conv

        if "__" in conv_key:
            parts = conv_key.replace("conv_", "").split("__")
            if len(parts) == 2:
                rev_key = f"conv_{parts[1]}__{parts[0]}"
                conv = db.query(Conversation).filter(Conversation.conv_key == rev_key).first()
                if conv:
                    return conv

                e1 = self.resolve_entity(db, parts[0])
                e2 = self.resolve_entity(db, parts[1])
                user_id = e1["id"] if e1["role"] == "User" else e2["id"]
                advocate_id = e2["id"] if e2["role"] == "Advocate" else e1["id"]

                conv = db.query(Conversation).filter(
                    Conversation.user_id == user_id,
                    Conversation.advocate_id == advocate_id
                ).first()
                if conv:
                    return conv

        if u_num is not None and a_num is not None:
            conv = db.query(Conversation).filter(
                Conversation.user_id == u_num,
                Conversation.advocate_id == a_num
            ).first()
            if conv:
                return conv

        return None

    def connect_or_get_conversation(
        self,
        db: Session,
        user_id_raw: Any,
        user_name: Optional[str],
        user_role: str,
        lawyer_id_raw: Any,
        lawyer_name: Optional[str],
        lawyer_role: str = "Advocate",
        lawyer_avatar: str = "/download.jpg"
    ) -> Dict[str, Any]:
        e1 = self.resolve_entity(db, user_id_raw, default_role="User")
        e2 = self.resolve_entity(db, lawyer_id_raw, default_role="Advocate")

        user_id = e1["id"] if e1["role"] == "User" else e2["id"]
        advocate_id = e2["id"] if e2["role"] == "Advocate" else e1["id"]

        conv_key = make_conv_key(f"user_{user_id}", f"advocate_{advocate_id}")

        conv = self.resolve_conversation(db, conv_key, user_id, advocate_id)
        if not conv:
            conv = Conversation(
                conv_key=conv_key,
                user_id=user_id,
                advocate_id=advocate_id,
                last_message="Conversation connected",
                last_message_at=datetime.utcnow(),
                is_active=True
            )
            db.add(conv)
            db.commit()
            db.refresh(conv)

        return {
            "id": conv.id,
            "conv_key": conv.conv_key,
            "user_id": conv.user_id,
            "advocate_id": conv.advocate_id,
            "last_message": conv.last_message,
            "last_message_at": conv.last_message_at.isoformat() if conv.last_message_at else None
        }

    def get_conversations_for_entity(
        self,
        db: Session,
        entity_id_raw: Any,
        entity_name: Optional[str] = None,
        entity_role: str = "User"
    ) -> List[Dict[str, Any]]:
        entity = self.resolve_entity(db, entity_id_raw, default_role=entity_role)
        is_adv = entity["role"] == "Advocate"
        entity_id = entity["id"]

        if is_adv:
            conversations = db.query(Conversation).filter(
                Conversation.advocate_id == entity_id,
                Conversation.is_active == True
            ).order_by(desc(Conversation.last_message_at)).all()
        else:
            conversations = db.query(Conversation).filter(
                Conversation.user_id == entity_id,
                Conversation.is_active == True
            ).order_by(desc(Conversation.last_message_at)).all()

        results = []
        for conv in conversations:
            if is_adv:
                peer_usr = db.query(User).filter(User.id == conv.user_id).first()
                peer_name = peer_usr.name if peer_usr else f"Client #{conv.user_id}"
                peer_role = "User"
                peer_avatar = peer_usr.image if peer_usr and peer_usr.image else "/download.jpg"
                unread_count = db.query(Message).filter(
                    Message.conversation_id == conv.id,
                    Message.sender_role != "Advocate",
                    Message.is_read == False
                ).count()
            else:
                peer_adv = db.query(Advocate).filter(Advocate.id == conv.advocate_id).first()
                peer_name = f"Adv. {peer_adv.name}" if peer_adv and not peer_adv.name.lower().startswith("adv") else (peer_adv.name if peer_adv else f"Advocate #{conv.advocate_id}")
                peer_role = "Advocate"
                peer_avatar = peer_adv.image if peer_adv and peer_adv.image else "/download.jpg"
                unread_count = db.query(Message).filter(
                    Message.conversation_id == conv.id,
                    Message.sender_role != "User",
                    Message.is_read == False
                ).count()

            last_time_str = conv.last_message_at.strftime("%I:%M %p") if conv.last_message_at else "Recent"

            results.append({
                "id": conv.id,
                "conv_key": conv.conv_key,
                "user_id": conv.user_id,
                "advocate_id": conv.advocate_id,
                "peer_id": f"{'user' if is_adv else 'advocate'}_{conv.user_id if is_adv else conv.advocate_id}",
                "peer_name": peer_name,
                "peer_role": peer_role,
                "peer_avatar": peer_avatar,
                "last_message": conv.last_message or "Conversation connected",
                "last_message_at": conv.last_message_at.isoformat() if conv.last_message_at else None,
                "last_time": last_time_str,
                "unread_count": unread_count
            })

        return results

    def get_messages(self, db: Session, conv_key: str, requester_id_raw: Optional[Any] = None) -> List[Dict[str, Any]]:
        conv = self.resolve_conversation(db, conv_key)
        if not conv:
            return []

        messages = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).order_by(Message.created_at.asc()).all()

        if requester_id_raw is not None:
            req_entity = self.resolve_entity(db, requester_id_raw)
            db.query(Message).filter(
                Message.conversation_id == conv.id,
                Message.sender_role != req_entity["role"],
                Message.is_read == False
            ).update({"is_read": True}, synchronize_session=False)
            db.commit()

        results = []
        for m in messages:
            time_str = m.created_at.strftime("%I:%M %p") if m.created_at else "Just now"
            results.append({
                "id": m.id,
                "conversation_id": m.conversation_id,
                "conv_key": conv.conv_key,
                "sender_id": m.sender_id,
                "sender_role": m.sender_role,
                "recipient_id": m.recipient_id,
                "text": m.text,
                "file_url": m.file_url,
                "is_read": m.is_read,
                "created_at": m.created_at.isoformat() if m.created_at else None,
                "time": time_str
            })
        return results

    def send_message(
        self,
        db: Session,
        conv_key: str,
        sender_id_raw: Any,
        sender_name: Optional[str],
        sender_role: str,
        recipient_id_raw: Any,
        recipient_name: Optional[str],
        text: Optional[str] = None,
        file_url: Optional[str] = None
    ) -> Dict[str, Any]:
        s_entity = self.resolve_entity(db, sender_id_raw, default_role=sender_role)
        r_entity = self.resolve_entity(db, recipient_id_raw, default_role="Advocate" if sender_role == "User" else "User")

        user_id = s_entity["id"] if s_entity["role"] == "User" else r_entity["id"]
        advocate_id = s_entity["id"] if s_entity["role"] == "Advocate" else r_entity["id"]

        conv = self.resolve_conversation(db, conv_key, user_id, advocate_id)
        if not conv:
            final_key = make_conv_key(f"user_{user_id}", f"advocate_{advocate_id}")
            conv = Conversation(
                conv_key=final_key,
                user_id=user_id,
                advocate_id=advocate_id,
                last_message=text or ("Attachment shared" if file_url else ""),
                last_message_at=datetime.utcnow(),
                is_active=True
            )
            db.add(conv)
            db.commit()
            db.refresh(conv)

        msg = Message(
            conversation_id=conv.id,
            sender_id=s_entity["id"],
            sender_role=sender_role,
            recipient_id=r_entity["id"],
            text=text,
            file_url=file_url,
            is_read=False,
            created_at=datetime.utcnow()
        )
        db.add(msg)

        conv.last_message = text or ("Attachment shared" if file_url else "")
        conv.last_message_at = datetime.utcnow()

        db.commit()
        db.refresh(msg)

        time_str = msg.created_at.strftime("%I:%M %p") if msg.created_at else "Just now"

        return {
            "id": msg.id,
            "conversation_id": msg.conversation_id,
            "conv_key": conv.conv_key,
            "sender_id": msg.sender_id,
            "sender_name": sender_name or s_entity["name"],
            "sender_role": msg.sender_role,
            "recipient_id": msg.recipient_id,
            "recipient_name": recipient_name or r_entity["name"],
            "text": msg.text,
            "file_url": msg.file_url,
            "is_read": msg.is_read,
            "created_at": msg.created_at.isoformat() if msg.created_at else None,
            "time": time_str
        }

    async def save_uploaded_file(self, file: UploadFile) -> str:
        os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
        ext = os.path.splitext(file.filename)[1] if file.filename else ""
        unique_name = f"{uuid.uuid4()}{ext}"
        target_path = os.path.join(settings.UPLOADS_DIR, unique_name)

        content = await file.read()
        with open(target_path, "wb") as out_file:
            out_file.write(content)

        return f"/uploads/{unique_name}"

    def mark_as_read(self, db: Session, conv_key: str, recipient_id_raw: Any) -> int:
        conv = self.resolve_conversation(db, conv_key)
        if not conv:
            return 0

        r_entity = self.resolve_entity(db, recipient_id_raw)
        updated = db.query(Message).filter(
            Message.conversation_id == conv.id,
            Message.sender_role != r_entity["role"],
            Message.is_read == False
        ).update({"is_read": True}, synchronize_session=False)
        db.commit()
        return updated

    def create_ai_session(self, db: Session, user_id: Optional[int] = None, title: str = "New Legal Consultation", language: str = "en-IN") -> ChatSession:
        session = ChatSession(
            user_id=user_id,
            title=title,
            language=language,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def get_ai_sessions(self, db: Session, user_id: Optional[int] = None) -> List[ChatSession]:
        query = db.query(ChatSession)
        if user_id:
            query = query.filter(ChatSession.user_id == user_id)
        return query.order_by(desc(ChatSession.updated_at)).all()

    def get_ai_session(self, db: Session, session_id: int) -> ChatSession:
        session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="AI Chat session not found")
        return session

    def add_ai_message(self, db: Session, session_id: int, role: str, content: str) -> ChatMessage:
        msg = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            created_at=datetime.utcnow()
        )
        db.add(msg)
        session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if session:
            session.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(msg)
        return msg

    def clear_ai_history(self, db: Session, user_id: Optional[int] = None) -> bool:
        if user_id:
            db.query(ChatSession).filter(ChatSession.user_id == user_id).delete(synchronize_session=False)
        else:
            db.query(ChatMessage).delete(synchronize_session=False)
            db.query(ChatSession).delete(synchronize_session=False)
        db.commit()
        return True

chat_service = ChatService()
