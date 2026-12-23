from fastapi import APIRouter
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.advocates import router as advocates_router
from app.api.v1.endpoints.victims import router as victims_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.direct_messages import router as direct_messages_router
from app.api.v1.endpoints.ai_chat import router as ai_chat_router
from app.api.v1.endpoints.documents import router as documents_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(advocates_router, prefix="/advocates", tags=["Advocates"])
api_router.include_router(victims_router, prefix="/victims", tags=["Victims"])
api_router.include_router(users_router, prefix="/users", tags=["Users"])
api_router.include_router(direct_messages_router, prefix="/direct_messages", tags=["Direct Messages"])
api_router.include_router(ai_chat_router, prefix="/ai", tags=["AI Chat"])
api_router.include_router(ai_chat_router, prefix="", tags=["AI Chat Direct"])
api_router.include_router(documents_router, prefix="/documents", tags=["Documents"])
