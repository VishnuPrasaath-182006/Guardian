import os
import io
import json
import base64
import logging
import uuid
from pathlib import Path
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv

# Optional heavy dependencies wrapped safely
try:
    from groq import Groq
except ImportError:
    Groq = None

try:
    from docx import Document
except ImportError:
    Document = None

try:
    # pyrefly: ignore [missing-import]
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

load_dotenv()

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
CHAT_HISTORY_DIR = BASE_DIR / "chat_history"

TEMPLATES_DIR.mkdir(exist_ok=True)
CHAT_HISTORY_DIR.mkdir(exist_ok=True)

GROQ_MODEL = "llama-3.3-70b-versatile"
GROQ_VISION_MODEL = "llama-3.2-11b-vision-preview"

groq_api_key = os.getenv("GROQ_API_KEY", "")
groq_client = Groq(api_key=groq_api_key) if (Groq and groq_api_key) else None


from engine.guardian_engine import guardian_engine
from engine.rag_engine import rag_engine

# Request Models
class SimpleChatRequest(BaseModel):
    message: str
    speed: Optional[str] = "Detailed"
    api_key: Optional[str] = ""
    history: Optional[List[dict]] = []
    session_id: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []
    session_id: Optional[str] = None

class AIStartRequest(BaseModel):
    category: str
    subtype: Optional[str] = None
    user_input: str

class AINextRequest(BaseModel):
    category: str
    filename: str
    messages: List[dict]

class AICompleteRequest(BaseModel):
    category: str
    filename: str
    messages: List[dict]


@router.post("/chat")
@router.post("/api/chat")
def simple_chat(data: SimpleChatRequest):
    """
    Direct endpoint for frontend chat integration powered by Guardian Qwen 2.5 7B + LoRA + all-MiniLM RAG with session memory.
    """
    try:
        reply = guardian_engine.generate_response(data.message, history=data.history or [])
        
        # Save to PostgreSQL chatbot_history table
        try:
            from db.db import SessionLocal
            from Schema.model import ChatbotHistory
            db = SessionLocal()
            record = ChatbotHistory(
                session_id=data.session_id or str(uuid.uuid4()),
                user_query=data.message,
                bot_response=reply,
                speed=data.speed or "Detailed",
                created_at=datetime.utcnow()
            )
            db.add(record)
            db.commit()
            db.close()
        except Exception as db_err:
            logging.warning(f"Could not persist chatbot history to DB: {db_err}")

        return {"response": reply, "reply": reply}
    except Exception as e:
        logging.error(f"Guardian engine failed: {e}")
        return {"response": "An error occurred while processing your legal query. Please try again.", "reply": "An error occurred while processing your legal query. Please try again."}


@router.get("/chat")
@router.get("/api/chat")
def chat_health():
    return {"status": "online", "message": "Guardian AI Chat API is active"}


@router.post("/clear_history")
@router.post("/api/clear_history")
def clear_chat_history():
    """
    Clear session history endpoint.
    """
    return {"status": "success", "message": "History cleared"}

@router.post("/api/chat/legal")
def legal_chat(data: ChatRequest):
    session_id = data.session_id or str(uuid.uuid4())
    
    try:
        reply = guardian_engine.generate_response(data.message, history=data.history)
    except Exception as e:
        logging.error(f"Guardian engine error: {e}")
        reply = "An error occurred while processing your legal query."

    # Save to PostgreSQL database
    try:
        from db.db import SessionLocal
        from Schema.model import ChatbotHistory
        db = SessionLocal()
        record = ChatbotHistory(
            session_id=session_id,
            user_query=data.message,
            bot_response=reply,
            created_at=datetime.utcnow()
        )
        db.add(record)
        db.commit()
        db.close()
    except Exception as db_err:
        logging.warning(f"Could not persist chatbot history to DB: {db_err}")

    # Save to history file
    try:
        updated_history = data.history + [
            {"role": "user", "content": data.message},
            {"role": "assistant", "content": reply}
        ]
        chat_data = {
            "session_id": session_id,
            "timestamp": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "conversation": updated_history
        }
        with open(CHAT_HISTORY_DIR / f"{session_id}.json", "w", encoding="utf-8") as f:
            json.dump(chat_data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logging.warning(f"Could not persist session file: {e}")

    return {"reply": reply, "session_id": session_id}


@router.get("/api/chat/history/{session_id}")
def get_chat_history(session_id: str):
    history_file = CHAT_HISTORY_DIR / f"{session_id}.json"
    if not history_file.exists():
        raise HTTPException(status_code=404, detail="Chat session not found")
    try:
        with open(history_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to load chat history")


@router.get("/api/chat/sessions")
def list_chat_sessions():
    try:
        sessions = []
        for history_file in CHAT_HISTORY_DIR.glob("*.json"):
            try:
                with open(history_file, "r", encoding="utf-8") as f:
                    chat_data = json.load(f)
                sessions.append({
                    "session_id": chat_data.get("session_id"),
                    "timestamp": chat_data.get("timestamp"),
                    "last_updated": chat_data.get("last_updated"),
                    "message_count": len(chat_data.get("conversation", []))
                })
            except:
                continue
        sessions.sort(key=lambda x: x.get("last_updated", ""), reverse=True)
        return {"sessions": sessions}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to list sessions")


# 3. Document Templates API
@router.get("/api/templates/{category}")
def list_templates(category: str):
    category_path = TEMPLATES_DIR / category
    if not category_path.exists() or not category_path.is_dir():
        raise HTTPException(status_code=404, detail="Category not found")
    files = [f.name for f in category_path.glob("*.docx")]
    return {"templates": files}


@router.get("/api/template")
def get_template(category: str = Query(...), name: str = Query(...)):
    file_path = TEMPLATES_DIR / category / name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    with open(file_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")
    return {"base64": encoded}
