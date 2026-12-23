import os
from typing import Optional, List
from pydantic_settings import BaseSettings

_IS_VERCEL = bool(os.environ.get("VERCEL"))

class Settings(BaseSettings):
    PROJECT_NAME: str = "Guardian Legal AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DATABASE_URL: str = "sqlite:///./guardian.db" if not _IS_VERCEL else "sqlite:////tmp/guardian.db"
    SECRET_KEY: str = "change_this_secret_key_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_FALLBACK_MODEL: str = "gemini-3.5-flash"
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    GROQ_FALLBACK_MODEL: str = "openai/gpt-oss-120b"
    AI_PRIMARY_PROVIDER: str = "gemini"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: List[str] = ["*"]
    UPLOADS_DIR: str = "/tmp/uploads" if _IS_VERCEL else "uploads"
    STATIC_DIR: str = "/tmp/static" if _IS_VERCEL else "static"

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

if settings.DATABASE_URL.startswith("postgres://"):
    settings.DATABASE_URL = settings.DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
elif settings.DATABASE_URL.startswith("postgresql://"):
    settings.DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
