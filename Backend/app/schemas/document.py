from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class DocumentUploadResponse(BaseModel):
    filename: str
    file_url: str
    content_type: str
    size_bytes: int
    uploaded_at: datetime

class DocumentAnalysisResponse(BaseModel):
    filename: str
    summary: str
    detected_sections: list[str] = []  
    actionable_remedies: list[str] = []