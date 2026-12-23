import os
import re
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.ai.legal_prompts import SYSTEM_PROMPT

def get_fallback_legal_response(query: str) -> str:
    raw = (query or "").strip().lower()
    q = re.sub(r"^[^\w]+|[^\w]+$", "", raw)

    if re.search(r"^(hi|hello|hey|hai|heyy|hii|hiii|greetings|good\s+morning|good\s+evening|namaste|vanakkam|vanakam|howdy|yo|sup)\b", q) or q in ["hi", "hello", "hey", "hai"]:
        return "Hello! I am **Guardian**, your AI Legal Assistant specializing in Indian Law. How are you doing today? How can I assist you with your legal questions or scenario?"

    if re.search(r"^(how are you|how are you doing|how's it going|what's up|how r u|how are u)\b", q):
        return "I'm doing well, thank you for asking! I'm here and ready to help you navigate Indian law with ease and clarity. What legal question is on your mind today?"

    if re.search(r"^(thank\s*(you|u)|thanks|thx|tq|ty|tysm|shukriya|dhanyawad|nandri|great\s*thanks|ok\s*thanks|ok|okay|got\s*it|understood|k|fine)\b", q) or q in ["thank u", "thanks", "tq", "ty", "ok", "okay"]:
        return "You're very welcome! If you have any more legal questions, need clarification on a section, or want to explore practical next steps, I'm right here to help."

    if re.search(r"^(bye|goodbye|see you|take care|tata|byee|bye bye)\b", q):
        return "Goodbye! Take care and feel free to reach out whenever you need legal guidance. Have a wonderful day!"

    if re.search(r"^(who are you|what can you do|how (can|will) you help|help me|what is your name)\b", q):
        return "I am **Guardian**, an AI Legal Information Assistant specializing in Indian Law. I analyze legal scenarios under current laws (BNS, BNSS, BSA, IT Act, Consumer Protection Act), evaluate key legal elements, verified punishments, and practical procedural steps. How can I help you today?"

    if not re.search(r"(law|legal|section|sec|ipc|crpc|bns|court|police|fir|crime|fraud|scam|property|tenant|landlord|consumer|bail|arrest|complaint|cheque|salary|harassment|trespass|notice)", q):
        return "I am **Guardian**, an AI assistant specifically dedicated to Indian Law and legal guidance. I can help you with anything related to legal rights, police procedures, IPC/BNS sections, cyber fraud, property disputes, and consumer issues. How can I assist you with a legal question today?"

    if "cyber" in q or "online" in q or "scam" in q or "telegram" in q or "otp" in q or "phishing" in q:
        return """### Scenario Analysis
The victim was approached online via messaging or phishing platforms, deceived into transferring money or sharing credentials, resulting in unauthorized financial loss.

### Statutory Framework
| Act & Section | Nature & Offence | Triable By / Punishment |
| :--- | :--- | :--- |
| IT Act, 2000 - Section 66C & 66D | Identity Theft & Cheating by Personation | Magistrate / Up to 3 years imprisonment and fine |
| Bharatiya Nyaya Sanhita, 2023 - Section 318(4) | Cheating and dishonestly inducing delivery of property | Cognizable, Non-bailable / Up to 7 years imprisonment and fine |

### Legal Solution & Available Remedies
1. **Real-Time Account Freeze:** Instant freezing of the scammer's bank account via 1930 Helpline.
2. **Bank Fraud Dispute:** Zero-liability compensation claim filed with the home bank within 3 days.
3. **Court Restitution:** Application under Section 503 BNSS for court release of frozen funds.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Call National Cyber Helpline **1930** immediately to freeze recipient accounts.
- **Step 2:** File an official complaint on **cybercrime.gov.in** within 24 hours.
- **Step 3:** Submit a written dispute at your home bank branch with complaint acknowledgement.
- **Step 4:** Compile all transaction receipts, UTRs, and chat logs as evidence under Section 63 BSA.

### Summary & Conclusion
Cyber fraud triggers dual liability under the IT Act and Section 318(4) BNS. Immediate reporting within the golden hour maximizes chances of fund recovery."""

    if "tenant" in q or "landlord" in q or "deposit" in q or "rent" in q or "eviction" in q:
        return """### Scenario Analysis
A tenant has peacefully vacated rented premises and handed over possession, but the landlord is arbitrarily retaining the security deposit or threatening unlawful eviction without court procedure.

### Statutory Framework
| Act & Section | Legal Nature | Remedies Available |
| :--- | :--- | :--- |
| Transfer of Property Act, 1882 - Section 106 & 108 | Civil Tenancy Dispute / Contractual Breach | Full refund of deposit with 6% to 9% p.a. interest, damages, and litigation costs |
| Model Tenancy Act / State Rent Control Acts | Statutory Tenancy Redressal | Summary recovery before Rent Authority / Rent Tribunal |

### Legal Solution & Available Remedies
1. **Statutory 15-Day Demand Notice:** Formal legal notice demanding refund within 15 days with interest.
2. **Rent Tribunal Application:** Filing before the local Rent Authority for summary recovery.
3. **Consumer Commission Complaint:** Filing for deficiency in housing services under Consumer Protection Act 2019.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Assemble the signed Rental Agreement, rent bank transfer receipts, and handover photos.
- **Step 2:** Serve a formal Demand Notice via Registered Post and Email giving 15 days to pay.
- **Step 3:** File an application before the local **Rent Authority / Rent Tribunal**.
- **Step 4:** If landlord disconnects essential amenities, file an urgent interim restoration petition.

### Summary & Conclusion
Landlords cannot legally withhold security deposits without itemized, documented repair damages. Statutory tribunals provide swift recovery mechanisms."""

    if "property" in q or "land" in q or "encroachment" in q or "trespass" in q or "boundary" in q:
        return """### Scenario Analysis
An unauthorized party has entered upon private titled land, altered boundary fences, or attempted illegal physical encroachment over immovable property.

### Statutory Framework
| Act & Section | Classification | Punishment / Relief |
| :--- | :--- | :--- |
| Bharatiya Nyaya Sanhita, 2023 - Section 329 | Cognizable, Bailable, Triable by Magistrate | Imprisonment up to 3 months, or fine up to Rs. 5,000, or both |
| Specific Relief Act, 1963 - Section 6 & 38 | Civil Injunction & Recovery of Possession | Civil Restraining Order / Demolition Decree |

### Legal Solution & Available Remedies
1. **Revenue Demarcation:** Official survey and demarcation by Tahsildar / Taluk Surveyor.
2. **Civil Injunction (Stay Order):** Filing under Section 38 Specific Relief Act with Order 39 Rules 1 & 2 CPC for interim stay.
3. **Police Complaint:** Filing under Section 329 BNS for criminal trespass to preserve peace.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Collect registered Sale Deed, updated Patta, Chitta, and FMB survey sketch.
- **Step 2:** Apply for official boundary demarcation before the local Tahsildar / Surveyor.
- **Step 3:** File a police complaint for Criminal Trespass (Section 329 BNS).
- **Step 4:** File a Civil Suit for Permanent Injunction and Interim Restraining Order in Civil Court.

### Summary & Conclusion
Land encroachment is both a civil violation and criminal trespass under Section 329 BNS. Combining revenue survey with a civil injunction provides complete protection."""

    if "fir" in q or "police" in q or "arrest" in q or "bail" in q:
        return """### Scenario Analysis
The scenario involves police inquiries, threat of warrantless arrest, or refusal by police to register an FIR for a cognizable crime.

### Statutory Framework
| Act & Section | Statutory Mandate | Legal Safeguards |
| :--- | :--- | :--- |
| Bharatiya Nagarik Suraksha Sanhita, 2023 - Section 35(3) | Notice of Appearance | Mandatory notice for offences punishable with imprisonment up to 7 years |
| Bharatiya Nagarik Suraksha Sanhita, 2023 - Section 173 | Registration of Cognizable FIR | Mandatory registration of FIR (Lalita Kumari mandate) |
| Constitution of India - Article 22(1) | Fundamental Right on Arrest | Right to be informed of grounds and consult an advocate |

### Legal Solution & Available Remedies
1. **Notice under Section 35(3) BNSS:** Demand written notice rather than warrantless arrest.
2. **Anticipatory Bail:** Apply under Section 482 BNSS before Sessions Court or High Court.
3. **Magistrate Direction:** File application under Section 175(3) BNSS if police refuse FIR.

### Step-by-Step Actionable Legal Steps
- **Step 1:** Demand written Arrest Memo with date, time, and witness signature.
- **Step 2:** Exercise constitutional right under Article 22(1) to contact family and an advocate immediately.
- **Step 3:** If police refuse FIR, submit a written complaint to Superintendent of Police under Section 173(3) BNSS.
- **Step 4:** Approach the Magistrate under Section 175(3) BNSS for an investigation order.

### Summary & Conclusion
Arrest powers are strictly governed by Section 35 BNSS and constitutional safeguards. Police cannot make arbitrary arrests without compliance with statutory notices."""

    return """### Scenario Analysis
The factual situation described involves rights and liabilities governed by Indian substantive and procedural enactments.

### Statutory Framework
| Act & Section | Jurisdiction / Forum | Procedural Code |
| :--- | :--- | :--- |
| Bharatiya Nyaya Sanhita, 2023 | Jurisdictional Magistrate / Sessions Court | BNSS, 2023 & BSA, 2023 |
| Relevant Special / Civil Enactments | Competent Civil Court / Regulatory Tribunal | Civil Procedure Code, 1908 |

### Legal Solution & Available Remedies
1. **Pre-Litigation Legal Notice:** Issue formal notice granting 15 days for resolution.
2. **Judicial Filing:** File appropriate petition or complaint before the competent Civil/Criminal court or Tribunal.
3. **ADR & Mediation:** Explore mediation before the District Legal Services Authority (DLSA).

### Step-by-Step Actionable Legal Steps
- **Step 1:** Collect and organize all related physical and digital evidence under Section 63 BSA.
- **Step 2:** Have an advocate draft and serve a formal Legal Notice.
- **Step 3:** File a petition before the competent court or administrative authority if unresolved.

### Summary & Conclusion
Careful documentary proof and timely pre-litigation notices are key to resolving legal disputes under Indian law."""

class GroqClientWrapper:
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or settings.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
        self.model = model or settings.GROQ_MODEL

    async def generate_chat_response(
        self,
        prompt: str,
        history: Optional[List[Dict[str, str]]] = None,
        custom_api_key: Optional[str] = None
    ) -> str:
        key = custom_api_key or self.api_key
        if not key:
            return get_fallback_legal_response(prompt)

        try:
            from groq import Groq
            client = Groq(api_key=key)
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            if history:
                for h in history:
                    messages.append({
                        "role": h.get("role", "user"),
                        "content": h.get("content", "")
                    })
            messages.append({"role": "user", "content": prompt})

            completion = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=2048,
            )
            return completion.choices[0].message.content
        except Exception:
            return get_fallback_legal_response(prompt)

groq_client = GroqClientWrapper()
