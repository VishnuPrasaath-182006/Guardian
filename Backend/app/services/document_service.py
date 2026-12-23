import os
import uuid
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import UploadFile, HTTPException
from app.core.config import settings
from app.ai.document_parser import extract_text_from_file
from app.ai.rag_engine import rag_engine
from app.schemas.document import DocumentUploadResponse, DocumentAnalysisResponse

class DocumentService:
    async def save_and_extract(self, file: UploadFile) -> Dict[str, Any]:
        os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
        content = await file.read()
        filename = file.filename or "uploaded_document"
        ext = os.path.splitext(filename)[1]
        unique_name = f"doc_{uuid.uuid4()}{ext}"
        target_path = os.path.join(settings.UPLOADS_DIR, unique_name)

        with open(target_path, "wb") as out_file:
            out_file.write(content)

        extracted_text = extract_text_from_file(content, filename)

        return {
            "filename": filename,
            "file_url": f"/uploads/{unique_name}",
            "content_type": file.content_type or "application/octet-stream",
            "size_bytes": len(content),
            "uploaded_at": datetime.utcnow(),
            "extracted_text": extracted_text
        }

    async def analyze_uploaded_document(self, file: UploadFile, custom_api_key: Optional[str] = None) -> DocumentAnalysisResponse:
        doc_info = await self.save_and_extract(file)
        text = doc_info["extracted_text"]
        filename = doc_info["filename"]

        analysis = await rag_engine.analyze_document(text=text, filename=filename, custom_api_key=custom_api_key)

        return DocumentAnalysisResponse(
            filename=filename,
            summary=analysis["summary"],
            detected_sections=analysis["detected_sections"],
            actionable_remedies=analysis["actionable_remedies"]
        )

    async def analyze_raw_text(self, text: str, filename: str = "Pasted Legal Notice", custom_api_key: Optional[str] = None) -> DocumentAnalysisResponse:
        analysis = await rag_engine.analyze_document(text=text, filename=filename, custom_api_key=custom_api_key)
        return DocumentAnalysisResponse(
            filename=filename,
            summary=analysis["summary"],
            detected_sections=analysis["detected_sections"],
            actionable_remedies=analysis["actionable_remedies"]
        )

document_service = DocumentService()
