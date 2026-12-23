import json
import re
from typing import Dict, Any, List, Optional
from app.ai.ai_client import ai_client
from app.ai.legal_prompts import DOCUMENT_ANALYSIS_PROMPT

class LegalRAGEngine:
    def __init__(self):
        self.sections_knowledge = {
            "bns_318": "Bharatiya Nyaya Sanhita 2023 Section 318(4) - Cheating and dishonestly inducing delivery of property",
            "bns_329": "Bharatiya Nyaya Sanhita 2023 Section 329 - Criminal Trespass and House-trespass",
            "bnss_35": "Bharatiya Nagarik Suraksha Sanhita 2023 Section 35 - Notice of appearance before police officer",
            "bnss_173": "Bharatiya Nagarik Suraksha Sanhita 2023 Section 173 - Information in cognizable cases and FIR registration",
            "bnss_482": "Bharatiya Nagarik Suraksha Sanhita 2023 Section 482 - Direction for grant of bail to person apprehending arrest (Anticipatory Bail)",
            "bnss_503": "Bharatiya Nagarik Suraksha Sanhita 2023 Section 503 - Custody and disposal of property pending inquiry or trial",
            "it_66c": "Information Technology Act 2000 Section 66C - Punishment for identity theft",
            "it_66d": "Information Technology Act 2000 Section 66D - Cheating by personation using computer resource",
            "tpa_106": "Transfer of Property Act 1882 Section 106 - Duration of certain leases in absence of written contract and notice to quit",
            "tpa_108": "Transfer of Property Act 1882 Section 108 - Rights and liabilities of lessor and lessee",
            "sra_38": "Specific Relief Act 1963 Section 38 - Perpetual injunction when granted",
            "cpa_35": "Consumer Protection Act 2019 Section 35 - Manner in which complaint shall be made to District Commission",
            "bsa_63": "Bharatiya Sakshya Adhiniyam 2023 Section 63 - Admissibility of electronic records in evidence"
        }

    async def query_with_meta(
        self,
        prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        custom_api_key: Optional[str] = None,
        speed: str = "Detailed"
    ) -> Dict[str, str]:
        return await ai_client.generate_chat_with_meta(
            prompt=prompt,
            history=history,
            custom_api_key=custom_api_key,
            speed=speed
        )

    async def query(
        self,
        prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        custom_api_key: Optional[str] = None,
        speed: str = "Detailed"
    ) -> str:
        result = await self.query_with_meta(
            prompt=prompt,
            history=history,
            custom_api_key=custom_api_key,
            speed=speed
        )
        return result["response"]

    async def analyze_document(self, text: str, filename: str, custom_api_key: Optional[str] = None) -> Dict[str, Any]:
        ai_result = await ai_client.analyze_document_json(
            text=text,
            filename=filename,
            custom_api_key=custom_api_key
        )
        if ai_result:
            return {
                "filename": filename,
                "summary": ai_result["summary"],
                "detected_sections": [str(s) for s in ai_result["detected_sections"]],
                "actionable_remedies": [str(r) for r in ai_result["actionable_remedies"]]
            }

        lower_text = text.lower()
        detected_sections = []
        for key, desc in self.sections_knowledge.items():
            words = key.split("_")
            if any(w in lower_text for w in words):
                detected_sections.append(desc)

        if not detected_sections:
            if "cyber" in lower_text or "otp" in lower_text or "bank" in lower_text or "fraud" in lower_text:
                detected_sections = [
                    self.sections_knowledge["it_66c"],
                    self.sections_knowledge["it_66d"],
                    self.sections_knowledge["bns_318"],
                    self.sections_knowledge["bsa_63"]
                ]
            elif "tenant" in lower_text or "rent" in lower_text or "deposit" in lower_text or "lease" in lower_text:
                detected_sections = [
                    self.sections_knowledge["tpa_106"],
                    self.sections_knowledge["tpa_108"],
                    self.sections_knowledge["cpa_35"]
                ]
            elif "property" in lower_text or "land" in lower_text or "encroach" in lower_text or "trespass" in lower_text:
                detected_sections = [
                    self.sections_knowledge["bns_329"],
                    self.sections_knowledge["sra_38"]
                ]
            elif "police" in lower_text or "fir" in lower_text or "arrest" in lower_text or "bail" in lower_text:
                detected_sections = [
                    self.sections_knowledge["bnss_35"],
                    self.sections_knowledge["bnss_173"],
                    self.sections_knowledge["bnss_482"]
                ]
            else:
                detected_sections = [
                    "Bharatiya Nyaya Sanhita, 2023 - General Provisions",
                    "Bharatiya Nagarik Suraksha Sanhita, 2023 - Procedural Safeguards",
                    "Bharatiya Sakshya Adhiniyam, 2023 Section 63 - Electronic Evidence"
                ]

        actionable_remedies = [
            "Assemble and preserve all original documentation, timestamps, and digital logs under Section 63 BSA.",
            "Serve a formal statutory Pre-Litigation Legal Notice granting a 15-day compliance window.",
            "Initiate formal proceedings before the competent jurisdictional Magistrate, Civil Court, or Special Tribunal."
        ]

        if "cyber" in lower_text or "fraud" in lower_text:
            actionable_remedies = [
                "Call National Cyber Crime Helpline 1930 immediately to execute emergency banking freeze.",
                "Register formal complaint on National Cyber Crime Portal (cybercrime.gov.in) within 24 hours.",
                "Submit formal dispute claim letter with Bank Branch Manager for zero-liability indemnity."
            ]
        elif "tenant" in lower_text or "deposit" in lower_text:
            actionable_remedies = [
                "Issue registered 15-day Demand Notice demanding full refund with statutory interest.",
                "File application before local Rent Authority / Rent Tribunal for summary recovery.",
                "File complaint before Consumer Dispute Redressal Commission for service deficiency."
            ]
        elif "property" in lower_text or "land" in lower_text:
            actionable_remedies = [
                "Apply for formal revenue boundary demarcation with Tahsildar / Taluk Surveyor.",
                "File police complaint for criminal trespass under Section 329 BNS.",
                "File civil suit for permanent injunction and urgent interim stay order under Order 39 CPC."
            ]

        summary = f"Analysis of '{filename}' ({len(text.split())} words): Document reviewed under Indian substantive and procedural enactments."
        if len(text.strip()) > 0:
            preview = " ".join(text.strip().split()[:60])
            summary += f" Key content reviewed: \"{preview}...\""

        return {
            "filename": filename,
            "summary": summary,
            "detected_sections": detected_sections,
            "actionable_remedies": actionable_remedies
        }

rag_engine = LegalRAGEngine()
