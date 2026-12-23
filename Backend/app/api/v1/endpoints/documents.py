from typing import Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, Form, Body, HTTPException
from app.services.document_service import document_service
from app.schemas.document import DocumentAnalysisResponse, DocumentUploadResponse

router = APIRouter()

@router.post("/upload", response_model=DocumentAnalysisResponse)
async def upload_document(
    file: UploadFile = File(...),
    api_key: Optional[str] = Form(None)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded")
    return await document_service.analyze_uploaded_document(file, custom_api_key=api_key)

@router.post("/analyze", response_model=DocumentAnalysisResponse)
async def analyze_document_text(
    payload: Dict[str, Any] = Body(...)
):
    text = payload.get("text") or payload.get("content", "")
    filename = payload.get("filename", "Dispute Notice")
    api_key = payload.get("api_key")
    if not text:
        raise HTTPException(status_code=400, detail="Text content is required")
    return await document_service.analyze_raw_text(text=text, filename=filename, custom_api_key=api_key)
