from app.schemas.user import UserSignUp, UserLogin, UserResponse, District
from app.schemas.advocate import AdvocateSignUp, AdvocateLogin, AdvocateResponse
from app.schemas.message import MessageSendRequest, MessageResponse, ConversationResponse
from app.schemas.ai_chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    ChatSessionDetailResponse,
    ChatResponse,
    LanguageCode
)
from app.schemas.document import DocumentUploadResponse, DocumentAnalysisResponse
