from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from routes.authenticator import router as auth_router
from routes.chatbot import router as chatbot_router
from routes.direct_messages import router as direct_messages_router
from db.db import create_tables

app = FastAPI(title="Guardian Backend & AI API", version="2.0.0")

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables on startup
try:
    create_tables()
except Exception as e:
    print(f"Warning: Could not create tables on startup: {e}")

# Include Routers
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(chatbot_router, tags=["Chatbot & Legal AI"])
app.include_router(direct_messages_router, tags=["WhatsApp-Style Direct Lawyer Messaging"])

@app.get("/")
def health_check():
    return {
        "status": "online",
        "service": "Guardian Unified Backend & AI API",
        "version": "2.0.0"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
