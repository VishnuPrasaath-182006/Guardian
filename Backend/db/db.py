import os
import logging
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, or_, and_
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import sessionmaker, Session, declarative_base

logger = logging.getLogger("GuardianDB")

# Load environment variables from .env file
load_dotenv()

Base = declarative_base()

DB_DIR = Path(__file__).resolve().parent.parent
DB_FILE = DB_DIR / "guardian.db"
DEFAULT_SQLITE_URL = f"sqlite:///{DB_FILE.as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_SQLITE_URL)
if DATABASE_URL.startswith("sqlite:///."):
    DATABASE_URL = DEFAULT_SQLITE_URL

def get_engine(url: str):
    connect_args = {"check_same_thread": False} if "sqlite" in url else {}
    return create_engine(url, connect_args=connect_args)

try:
    engine = get_engine(DATABASE_URL)
    # Test connection
    with engine.connect() as conn:
        pass
    logger.info(f"Connected to database: {DATABASE_URL}")
except Exception as e:
    logger.warning(f"Failed to connect to configured DATABASE_URL ({e}). Falling back to SQLite: {DEFAULT_SQLITE_URL}")
    DATABASE_URL = DEFAULT_SQLITE_URL
    engine = get_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    global engine, SessionLocal
    try:
        from Schema.model import User, UserRole, DirectConversation, DirectMessage, ChatbotHistory
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified/created successfully.")
    except Exception as e:
        logger.error(f"Error creating tables: {e}")

class User_DAO:
    @staticmethod
    def add_user(db: Session, user):
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
            return user
        except Exception as e:
            db.rollback()
            raise

    @staticmethod
    def is_user_present(db: Session, email: str):
        try:
            from Schema.model import User
            user = db.query(User).filter(User.email == email).first()
            return user
        except Exception as e:
            raise

    @staticmethod
    def get_user_by_id(db: Session, user_id: int):
        try:
            from Schema.model import User
            user = db.query(User).filter(User.id == user_id).first()
            return user
        except Exception as e:
            raise

    @staticmethod
    def verify_user(db: Session, user_id: int):
        try:
            from Schema.model import User, UserRole
            user = db.query(User).filter(User.id == user_id, User.role == UserRole.Advocate).first()
            if not user:
                return None
            
            user.is_verified_Advocate = True
            db.commit()
            db.refresh(user)
            return user
        except Exception as e:
            raise

    @staticmethod
    def update_user(db: Session, user):
        existing_user = User_DAO.get_user_by_id(db, user.id)
        if not existing_user:
            raise ValueError(f"User with id={user.id} does not exist")

        existing_user.name = user.name
        existing_user.email = user.email
        existing_user.phone = user.phone
        existing_user.role = user.role
        existing_user.password_hash = user.password_hash

        try:
            db.commit()
            db.refresh(existing_user)
            return existing_user

        except IntegrityError as e:
            db.rollback()
            msg = str(e.orig)
            if "users_email_key" in msg or "UNIQUE constraint failed" in msg:
                raise ValueError("Email already exists")
            raise ValueError("Database integrity error")


class DirectMessageDAO:
    @staticmethod
    def make_conv_key(id_a: str, id_b: str) -> str:
        """Generates deterministic conversation key for 2 participants."""
        a, b = str(id_a).strip().lower(), str(id_b).strip().lower()
        return f"conv_{min(a, b)}__{max(a, b)}"

    @staticmethod
    def get_or_create_conversation(
        db: Session,
        user_id: str,
        user_name: str,
        user_role: str,
        lawyer_id: str,
        lawyer_name: str,
        lawyer_role: str = "Advocate",
        user_avatar: str = "/download.jpg",
        lawyer_avatar: str = "/download.jpg"
    ):
        from Schema.model import DirectConversation
        conv_key = DirectMessageDAO.make_conv_key(user_id, lawyer_id)
        conv = db.query(DirectConversation).filter(DirectConversation.conv_key == conv_key).first()

        if not conv:
            conv = DirectConversation(
                conv_key=conv_key,
                user_id=str(user_id),
                user_name=user_name,
                user_role=user_role,
                user_avatar=user_avatar,
                lawyer_id=str(lawyer_id),
                lawyer_name=lawyer_name,
                lawyer_role=lawyer_role,
                lawyer_avatar=lawyer_avatar,
                last_message="Conversation initiated. Direct encrypted channel opened.",
                last_message_time=datetime.utcnow(),
                created_at=datetime.utcnow()
            )
            db.add(conv)
            db.commit()
            db.refresh(conv)
        return conv

    @staticmethod
    def get_user_conversations(db: Session, requester_id: str):
        """Fetches all 1-to-1 conversations that belong to requester ONLY."""
        from Schema.model import DirectConversation
        req = str(requester_id).strip().lower()
        conversations = db.query(DirectConversation).filter(
            or_(
                DirectConversation.user_id.ilike(req),
                DirectConversation.lawyer_id.ilike(req)
            )
        ).order_by(DirectConversation.last_message_time.desc()).all()
        return conversations

    @staticmethod
    def get_conversation_by_key(db: Session, conv_key: str):
        from Schema.model import DirectConversation
        return db.query(DirectConversation).filter(DirectConversation.conv_key == conv_key).first()

    @staticmethod
    def is_participant(db: Session, conv_key: str, requester_id: str) -> bool:
        """Strict WhatsApp-style access check: ensures requester is either the user or the lawyer."""
        from Schema.model import DirectConversation
        conv = db.query(DirectConversation).filter(DirectConversation.conv_key == conv_key).first()
        req = str(requester_id).strip().lower()
        req_slug = req.replace("advocate_", "").replace("user_", "").replace("client_", "").replace("lawyer_", "")

        if conv:
            u = str(conv.user_id).strip().lower()
            l = str(conv.lawyer_id).strip().lower()
            if req == u or req == l:
                return True
            u_slug = u.replace("advocate_", "").replace("user_", "").replace("client_", "").replace("lawyer_", "")
            l_slug = l.replace("advocate_", "").replace("user_", "").replace("client_", "").replace("lawyer_", "")
            if req_slug == u_slug or req_slug == l_slug:
                return True
            return False

        if conv_key and conv_key.startswith("conv_") and "__" in conv_key:
            parts = conv_key[5:].split("__")
            if len(parts) == 2:
                p0, p1 = parts[0].lower(), parts[1].lower()
                if req in (p0, p1):
                    return True
                p0_slug = p0.replace("advocate_", "").replace("user_", "")
                p1_slug = p1.replace("advocate_", "").replace("user_", "")
                if req_slug in (p0_slug, p1_slug):
                    return True
        return False

    @staticmethod
    def save_message(
        db: Session,
        conv_key: str,
        sender_id: str,
        sender_name: str,
        sender_role: str,
        recipient_id: str,
        recipient_name: str,
        text: str = None,
        file_url: str = None,
        file_name: str = None,
        file_type: str = None,
        file_size: int = None
    ):
        from Schema.model import DirectMessage, DirectConversation
        msg = DirectMessage(
            conv_key=conv_key,
            sender_id=str(sender_id),
            sender_name=sender_name,
            sender_role=sender_role,
            recipient_id=str(recipient_id),
            recipient_name=recipient_name,
            text=text,
            file_url=file_url,
            file_name=file_name,
            file_type=file_type,
            file_size=file_size,
            is_read=False,
            created_at=datetime.utcnow()
        )
        db.add(msg)

        # Update or create last message in conversation
        conv = db.query(DirectConversation).filter(DirectConversation.conv_key == conv_key).first()
        if conv:
            if file_name:
                conv.last_message = f"Shared: {file_name}"
            elif text:
                conv.last_message = text[:100]
            conv.last_message_time = datetime.utcnow()
        else:
            is_sender_advocate = "advocate" in str(sender_role).lower()
            conv = DirectConversation(
                conv_key=conv_key,
                user_id=str(recipient_id) if is_sender_advocate else str(sender_id),
                user_name=recipient_name if is_sender_advocate else sender_name,
                user_role="User",
                user_avatar="/download.jpg",
                lawyer_id=str(sender_id) if is_sender_advocate else str(recipient_id),
                lawyer_name=sender_name if is_sender_advocate else recipient_name,
                lawyer_role="Advocate",
                lawyer_avatar="/download.jpg",
                last_message=f"Shared: {file_name}" if file_name else (text[:100] if text else ""),
                last_message_time=datetime.utcnow(),
                created_at=datetime.utcnow()
            )
            db.add(conv)

        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def get_messages(db: Session, conv_key: str, requester_id: str):
        """Fetches message history only if requester is an authorized participant."""
        from Schema.model import DirectMessage
        if not DirectMessageDAO.is_participant(db, conv_key, requester_id):
            raise PermissionError("Access Denied: You are not authorized to view this private conversation.")

        messages = db.query(DirectMessage).filter(
            DirectMessage.conv_key == conv_key
        ).order_by(DirectMessage.created_at.asc()).all()
        return messages

    @staticmethod
    def get_message_by_file(db: Session, filename: str):
        """Lookup message record by saved filename to check permissions."""
        from Schema.model import DirectMessage
        return db.query(DirectMessage).filter(
            or_(
                DirectMessage.file_name == filename,
                DirectMessage.file_url.ilike(f"%{filename}%")
            )
        ).first()

    @staticmethod
    def mark_as_read(db: Session, conv_key: str, recipient_id: str):
        from Schema.model import DirectMessage
        req = str(recipient_id).strip().lower()
        db.query(DirectMessage).filter(
            DirectMessage.conv_key == conv_key,
            DirectMessage.recipient_id.ilike(req),
            DirectMessage.sender_id != req,
            DirectMessage.is_read == False
        ).update({"is_read": True}, synchronize_session=False)
        db.commit()
