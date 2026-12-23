from app.ai.legal_prompts import SYSTEM_PROMPT, DOCUMENT_ANALYSIS_PROMPT
from app.ai.groq_client import groq_client, get_fallback_legal_response
from app.ai.rag_engine import rag_engine, LegalRAGEngine
from app.ai.document_parser import extract_text_from_file
