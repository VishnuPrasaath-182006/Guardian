import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.db.init_db import init_db
from app.api.v1.api_router import api_router
from app.api.v1.endpoints.auth import router as auth_router
from app.websockets.ws_routes import ws_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
    os.makedirs(settings.STATIC_DIR, exist_ok=True)
    try:
        init_db()
    except Exception as exc:
        print(f"[DB Init Warning] Could not initialize database at startup: {exc!r}")
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

allow_all = "*" in settings.CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if not allow_all else ["*"],
    allow_credentials=not allow_all,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOADS_DIR), name="uploads")

app.include_router(ws_router)
app.include_router(auth_router, prefix="/auth", tags=["Auth Direct"])
app.include_router(api_router, prefix="/api", tags=["API"])
app.include_router(api_router, prefix=settings.API_V1_STR, tags=["API v1"])

@app.get("/")
@app.get("/api/health")
def root():
    return {
        "status": "active",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION
    }
