import os
import json
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

logger = logging.getLogger("GuardianRAG")

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

class RAGEngine:
    """
    RAG Embedder Engine using all-MiniLM-L6-v2 (~90 MB)
    Performs hybrid semantic and lexical search over bare act sections and statutory legal databases.
    Caches computed embeddings to disk for instant startup.
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", data_dir: Optional[Path] = None):
        self.model_name = model_name
        self.base_dir = data_dir or (Path(__file__).resolve().parent.parent / "data")
        self.model = None
        self.corpus_sections: List[Dict[str, Any]] = []
        self.section_map: Dict[str, Dict[str, Any]] = {}
        self.corpus_embeddings: Optional[np.ndarray] = None
        self._is_initialized = False

    def initialize(self):
        if self._is_initialized:
            return
        
        # 1. Load Acts Database
        db_file = self.base_dir / "acts_database.json"
        if not db_file.exists():
            db_file = self.base_dir / "ipc.json"

        if db_file.exists():
            try:
                with open(db_file, "r", encoding="utf-8") as f:
                    raw_acts = json.load(f)
                
                self.corpus_sections = []
                self.section_map = {}
                for sec_id, details in raw_acts.items():
                    clean_id = str(sec_id).strip()
                    title = details.get("title", "")
                    legal_text = details.get("legal_text", "")
                    punishment = details.get("punishment", "")
                    nature = details.get("nature", "")
                    explanation = details.get("practical_explanation", "")
                    example = details.get("example", "")
                    risk = details.get("legal_risk_level", "")
                    next_steps = details.get("next_steps", [])
                    steps_str = ", ".join(next_steps) if isinstance(next_steps, list) else str(next_steps)
                    overlaps = details.get("overlaps", [])
                    
                    search_text = (
                        f"Section {clean_id}: {title}. {legal_text} "
                        f"Explanation: {explanation}. Offence nature: {nature}. "
                        f"Punishment: {punishment}. Next steps: {steps_str}"
                    )
                    
                    sec_obj = {
                        "section_id": clean_id,
                        "title": title,
                        "legal_text": legal_text,
                        "punishment": punishment,
                        "nature": nature,
                        "practical_explanation": explanation,
                        "example": example,
                        "legal_risk_level": risk,
                        "overlaps": overlaps,
                        "next_steps": next_steps,
                        "conclusion": details.get("conclusion", ""),
                        "disclaimer": details.get("disclaimer", "This is for informational purposes only."),
                        "search_text": search_text
                    }
                    self.corpus_sections.append(sec_obj)
                    self.section_map[clean_id.lower()] = sec_obj

                logger.info(f"Loaded {len(self.corpus_sections)} act sections into Guardian RAG index.")
            except Exception as e:
                logger.error(f"Failed to load acts database: {e}")

        # 2. Check for cached embeddings on disk
        cache_path = self.base_dir / "corpus_embeddings.npy"
        if cache_path.exists():
            try:
                self.corpus_embeddings = np.load(str(cache_path))
                logger.info(f"Loaded cached corpus embeddings from {cache_path.name}")
            except Exception as e:
                logger.warning(f"Failed to load cached embeddings: {e}")

        # 3. Load Sentence Transformer model if available
        if SentenceTransformer:
            try:
                logger.info(f"Initializing RAG Embedder model: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
                if self.corpus_embeddings is None or len(self.corpus_embeddings) != len(self.corpus_sections):
                    texts = [item["search_text"] for item in self.corpus_sections]
                    if texts:
                        self.corpus_embeddings = self.model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
                        np.save(str(cache_path), self.corpus_embeddings)
                        logger.info("Semantic embeddings generated and cached for all bare act sections.")
            except Exception as e:
                logger.warning(f"Could not load SentenceTransformer ({e}). Using optimized lexical search.")
        else:
            logger.warning("sentence-transformers not installed. Semantic embeddings disabled.")

        self._is_initialized = True

    def get_section(self, section_id: str) -> Optional[Dict[str, Any]]:
        if not self._is_initialized:
            self.initialize()
        return self.section_map.get(str(section_id).strip().lower())

    def retrieve(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """
        Hybrid retrieval combining direct statutory section matching and semantic search.
        """
        if not self._is_initialized:
            self.initialize()

        if not self.corpus_sections:
            return []

        results: List[Dict[str, Any]] = []
        found_ids = set()

        # 1. Exact Section Extraction (e.g., Section 420, IPC 302, Sec 376, 498A, Article 21, 420 IPC)
        extracted_sections = re.findall(r'\b(?:section|sec|ipc|crpc|article|bns|bnss)\s*(\d+[a-z]*)\b', query, re.IGNORECASE)
        extracted_sections += re.findall(r'\b(\d+[a-z]*)\s*(?:ipc|crpc|bns|bnss)\b', query, re.IGNORECASE)
        if not extracted_sections and re.match(r'^\s*(\d+[a-z]*)\s*$', query.strip()):
            extracted_sections.append(query.strip())

        for sec_id in extracted_sections:
            sec_lower = sec_id.lower()
            if sec_lower in self.section_map:
                sec_data = self.section_map[sec_lower]
                if sec_data["section_id"] not in found_ids:
                    results.append({**sec_data, "similarity_score": 1.0})
                    found_ids.add(sec_data["section_id"])

        if len(results) >= top_k:
            return results[:top_k]

        # 2. Vector Semantic Search
        if self.model is not None and self.corpus_embeddings is not None:
            try:
                query_vec = self.model.encode([query], convert_to_numpy=True, normalize_embeddings=True)[0]
                scores = np.dot(self.corpus_embeddings, query_vec)
                top_indices = np.argsort(scores)[::-1]
                
                for idx in top_indices:
                    sec = self.corpus_sections[idx]
                    if sec["section_id"] not in found_ids:
                        results.append({
                            **sec,
                            "similarity_score": float(scores[idx])
                        })
                        found_ids.add(sec["section_id"])
                    if len(results) >= top_k:
                        break
                return results[:top_k]
            except Exception as e:
                logger.warning(f"Semantic search failed: {e}")

        # 3. Fallback Keyword & N-Gram Search
        query_words = set(re.findall(r'\w+', query.lower()))
        scored_sections = []
        for sec in self.corpus_sections:
            if sec["section_id"] in found_ids:
                continue
            score = 0
            search_str = sec["search_text"].lower()
            title_str = sec["title"].lower()
            
            for w in query_words:
                if len(w) > 2:
                    if w in title_str:
                        score += 5
                    elif w in search_str:
                        score += 1

            if score > 0:
                scored_sections.append((score, sec))

        scored_sections.sort(key=lambda x: x[0], reverse=True)
        for score, sec in scored_sections:
            results.append({**sec, "similarity_score": min(score / 10.0, 0.9)})
            found_ids.add(sec["section_id"])
            if len(results) >= top_k:
                break

        return results[:top_k]

    def format_retrieved_context(self, retrieved: List[Dict[str, Any]]) -> str:
        """
        Format retrieved sections into structured context for the Guardian LLM.
        """
        if not retrieved:
            return ""

        context_blocks = []
        for sec in retrieved:
            sec_id = sec.get("section_id", "")
            title = sec.get("title", "")
            legal_text = sec.get("legal_text", "")
            punishment = sec.get("punishment", "")
            nature = sec.get("nature", "")
            explanation = sec.get("practical_explanation", "")
            example = sec.get("example", "")
            overlaps = sec.get("overlaps", [])
            
            overlap_items = []
            if isinstance(overlaps, list):
                for o in overlaps:
                    if isinstance(o, dict):
                        overlap_items.append(f"Sec {o.get('section', '')} ({o.get('description', '')})")
                    else:
                        overlap_items.append(str(o))
            overlap_str = ", ".join(overlap_items) if overlap_items else "None"
            
            risk = sec.get("legal_risk_level", "")
            next_steps = sec.get("next_steps", [])
            steps = ", ".join(next_steps) if isinstance(next_steps, list) else str(next_steps)
            
            block = (
                f"### BARE ACT SECTION {sec_id}: {title}\n"
                f"- **Legal Provision:** {legal_text}\n"
                f"- **Punishment:** {punishment}\n"
                f"- **Nature of Offence:** {nature}\n"
                f"- **Practical Interpretation:** {explanation}\n"
                f"- **Illustration / Example:** {example}\n"
                f"- **Linked Statutory Sections:** {overlap_str}\n"
                f"- **Legal Risk Level:** {risk}\n"
                f"- **Actionable Procedural Steps:** {steps}\n"
            )
            context_blocks.append(block)

        return "\n".join(context_blocks)

# Singleton instance
rag_engine = RAGEngine()
