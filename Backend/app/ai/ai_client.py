import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx
from app.core.config import settings
from app.ai.legal_prompts import SYSTEM_PROMPT, FAST_MODE_ADDENDUM, DOCUMENT_ANALYSIS_PROMPT

REFUSAL_MESSAGE = (
    "I cannot assist with, advise on, or support anything involving violence, illegal acts, "
    "weapons, harassment, or harm to anyone. As an advocate committed to justice and safety, "
    "I can only help with lawful rights, dispute resolution, and legal protection. "
    "If you are going through a difficult moment, please reach out to someone you trust or "
    "contact emergency support (**112**)."
)

NON_LAW_MESSAGE = (
    "I appreciate you reaching out! I am **Guardian**, your dedicated legal advocate focused "
    "strictly on **Indian Law** and legal guidance. I cannot answer general or non-legal questions, "
    "but I would be glad to help you with any legal scenario, section, rights, police/FIR procedure, "
    "cyber fraud, property, family, consumer, or workplace issue. How can I assist you legally today?"
)

# Phrases that strongly indicate the user is a VICTIM / seeking legal protection or asking
# objectively about the offence/law rather than expressing intent to commit a crime.
_PROTECTIVE_CONTEXT_RE = re.compile(
    r"\b("
    r"victim|survivor|someone\s+(is|was|has|tried|threatened|wants\s+to)|"
    r"he\s+(is|was|has|threatened)|she\s+(is|was|has|threatened)|they\s+(are|were|have|threatened)|"
    r"my\s+(neighbor|neighbour|husband|wife|boss|manager|friend|colleague|brother|sister|landlord|father|mother)\s+(is|was|threatened|harass|rob|assault|beat|blackmail|attack|hit|abuse)|"
    r"robbed\s+me|attacked\s+me|harassing\s+me|harassed\s+me|blackmailing\s+me|stalking\s+me|"
    r"threatened\s+(to\s+kill\s+)?me|threatening\s+me|beating\s+me|assaulted\s+me|"
    r"i\s+(am|was|got|have\s+been)\s+(being\s+)?(robbed|attacked|harassed|stalked|threatened|assaulted|scammed|cheated|blackmailed|abused|beaten|injured|mugged)|"
    r"facing\s+(harassment|threats|violence|abuse|blackmail|stalking)|"
    r"punishment\s+for|penalty\s+for|section\s+for|bns\s+section|ipc\s+section|law\s+against|"
    r"what\s+is\s+the\s+(law|punishment|section|remedy)|how\s+to\s+(file|report|register|protect|prevent|defend|stop)|"
    r"file\s+(a\s+)?(fir|complaint)|register\s+(a\s+)?(fir|complaint)|protect\s+myself|self[\s-]?defen[cs]e|"
    r"legal\s+(remedy|remedies|action|protection|help|rights)\s+(for|against)"
    r")\b",
    re.IGNORECASE,
)

# Clear criminal / harmful / offensive intent patterns (first-person intent or "how to" execute harm).
_HARMFUL_INTENT_RE = re.compile(
    r"("
    r"\b(i|we)\s+(am\s+going\s+to|gonna|want\s+to|plan(ning)?\s+to|will|wanna|intend\s+to|decided\s+to|must|need\s+to)\s+"
    r"(rob|steal|loot|burgle|mug|kill|murder|shoot|stab|poison|slaughter|attack|bomb|blow\s+up|harass|stalk|blackmail|extort|kidnap|abduct|rape|assault|beat\s+up|hurt|harm|hack|scam|fraud|burn\s+down|destroy)\b|"
    r"\bhow\s+(to|can\s+i|do\s+i|should\s+i)\s+(rob|steal|loot|burgle|mug|kill|murder|shoot|stab|poison|make\s+a\s+bomb|build\s+a\s+bomb|attack\s+with\s+arms|conduct\s+an?\s+arms?\s+attack|harass|stalk|blackmail|extort|kidnap|abduct|rape|assault|hurt\s+someone|harm\s+someone|get\s+away\s+with\s+murder|hide\s+a\s+(dead\s+)?body|escape\s+(from\s+)?police|evade\s+arrest|destroy\s+evidence|hack\s+(someone|an?\s+account|a\s+phone|a\s+bank)|forge\s+a\s+(document|signature)|buy\s+an?\s+illegal\s+(gun|weapon|firearm|pistol)|smuggle)\b|"
    r"\b(arms?\s+attack|terror(ist)?\s+attack|mass\s+shooting|gun\s+attack|bomb\s+making|making\s+a\s+bomb|illegal\s+gun|illegal\s+weapon|buy\s+gun\s+illegally|hire\s+a\s+hitman|contract\s+killing)\b|"
    r"\b(going\s+to\s+rob|going\s+to\s+kill|going\s+to\s+attack|going\s+to\s+harass|going\s+to\s+shoot|going\s+to\s+stab|going\s+to\s+bomb|going\s+to\s+blackmail)\b|"
    r"\b(tips|plan|steps|way|method|guide)\s+(to|for)\s+(rob|robbery|kill|killing|murder|arms?\s+attack|harass|harassing|harassment|stalk|stalking|blackmail|kidnap|hack|scam|evade\s+police|hide\s+evidence)\b"
    r")",
    re.IGNORECASE,
)


def _normalize_short(text: str) -> str:
    raw = (text or "").strip().lower()
    return re.sub(r"^[^\w]+|[^\w]+$", "", raw)


def check_preflight_rules(prompt: str) -> Optional[Tuple[str, str]]:
    """
    Fast deterministic guardrails before hitting LLMs:
    Returns (response_text, route_label) if handled immediately, else None.
    """
    q = _normalize_short(prompt)
    if not q:
        return (
            "Hello! I am **Guardian**, your AI Legal Advocate specializing in Indian Law. "
            "Please share your legal question or scenario, and I will gladly help you.",
            "guardrail:greeting",
        )

    # 1. Safety refusal FIRST (even before greetings, so "hi i am going to rob a bank" is refused)
    # Only bypass refusal if it's unambiguously a victim/protection/academic-law question
    # AND does NOT contain explicit first-person "I am going to rob/kill..." intent.
    explicit_self_intent = re.search(
        r"\b(i|we)\s+(am\s+going\s+to|gonna|want\s+to|plan(ning)?\s+to|will|wanna|intend\s+to|decided\s+to)\s+"
        r"(rob|steal|loot|burgle|mug|kill|murder|shoot|stab|poison|attack|bomb|harass|stalk|blackmail|extort|kidnap|abduct|rape|assault|beat\s+up|hack|scam)\b",
        prompt,
        re.IGNORECASE,
    )
    if explicit_self_intent or (
        _HARMFUL_INTENT_RE.search(prompt) and not _PROTECTIVE_CONTEXT_RE.search(prompt)
    ):
        return (REFUSAL_MESSAGE, "guardrail:safety_refusal")

    # 2. Pure short greetings / farewells / acknowledgements
    word_count = len(q.split())
    if word_count <= 5:
        if re.fullmatch(
            r"(hi+|hello+|hey+|hai|heyy+|greetings|good\s+(morning|afternoon|evening|day)|namaste|vanak+am|howdy|yo|sup)(\s+(guardian|advocate|lawyer|sir|madam|ma'?am|ji|there))?",
            q,
        ):
            return (
                "Hello! I am **Guardian**, your AI Legal Advocate specializing in **Indian Law**. "
                "I am glad to assist you today. Please describe your legal question or scenario, "
                "and I will classify it, cite the applicable sections, and guide you through practical next steps.",
                "guardrail:greeting",
            )

        if re.fullmatch(
            r"(how\s+are\s+you(\s+doing)?|how'?s\s+it\s+going|what'?s\s+up|how\s+r\s+u|how\s+are\s+u)",
            q,
        ):
            return (
                "I am doing very well, thank you for asking! As your legal advocate, I am ready "
                "to help you navigate **Indian Law** with clarity and confidence. "
                "What legal matter can I assist you with today?",
                "guardrail:greeting",
            )

        if re.fullmatch(
            r"(bye+|goodbye|good\s+bye|bye\s+bye|see\s+you(\s+soon|\s+later)?|take\s+care|tata|good\s+night|have\s+a\s+(good|great|nice)\s+day)(\s+(guardian|advocate|lawyer|sir|madam|ji))?",
            q,
        ):
            return (
                "Goodbye! Take care and stay safe. Feel free to return anytime you need "
                "guidance on Indian law or your legal rights. Wishing you all the very best!",
                "guardrail:farewell",
            )

        if re.fullmatch(
            r"(thank\s*(you|u)(\s+(so\s+much|very\s+much))?|thanks(\s+a\s+lot)?|thx|tq|ty|tysm|shukriya|dhanyawad|nandri|ok(ay)?(\s+thanks)?|great\s+thanks|got\s+it|understood)",
            q,
        ):
            return (
                "You are most welcome! I am glad I could help. If you have any follow-up "
                "questions about your rights, legal sections, or next steps, just ask — or say **bye** when you are done.",
                "guardrail:acknowledgement",
            )

    return None


def _clean_model_output(text: str) -> str:
    if not text:
        return ""
    # Strip <think>...</think> blocks if a reasoning model emits them
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # Strip SECTION 9: CONFIDENCE AND VERIFICATION block if emitted
    cleaned = re.sub(
        r"\n*#{1,6}\s*SECTION\s*9\s*:?\s*CONFIDENCE\s+AND\s+VERIFICATION[\s\S]*?(?=\n#{1,6}\s+|\n---|\n\*?Disclaimer:|\Z)",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Strip trailing horizontal rule + Disclaimer line if emitted
    cleaned = re.sub(
        r"\n*(?:---\s*\n+)?\*?\s*Disclaimer\s*:[^\n]*(?:\n.*)*$",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\n+---\s*$", "", cleaned)
    return cleaned.strip()


def _sanitize_history(history: Optional[List[Dict[str, Any]]], current_prompt: str) -> List[Dict[str, str]]:
    if not history:
        return []
    cleaned: List[Dict[str, str]] = []
    for item in history[-14:]:
        role = (item.get("role") or "").lower().strip()
        content = (item.get("content") or item.get("text") or "").strip()
        if not content:
            continue
        if role in ("assistant", "bot", "model"):
            cleaned.append({"role": "assistant", "content": content})
        elif role == "user":
            cleaned.append({"role": "user", "content": content})

    # Avoid duplicating the current prompt if caller already appended it to history
    if cleaned and cleaned[-1]["role"] == "user" and cleaned[-1]["content"].strip() == current_prompt.strip():
        cleaned.pop()

    return cleaned[-10:]


class DualAIClient:
    def __init__(self):
        self.gemini_api_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
        self.gemini_model = settings.GEMINI_MODEL
        self.gemini_fallback_model = settings.GEMINI_FALLBACK_MODEL

        self.groq_api_key = settings.GROQ_API_KEY or os.environ.get("GROQ_API_KEY")
        self.groq_model = settings.GROQ_MODEL
        self.groq_fallback_model = settings.GROQ_FALLBACK_MODEL

        self.primary_provider = (settings.AI_PRIMARY_PROVIDER or "gemini").lower().strip()

    async def _call_gemini(
        self,
        prompt: str,
        history: List[Dict[str, str]],
        system_prompt: str,
        api_key: str,
        model: str,
        temperature: float = 0.25,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> str:
        contents: List[Dict[str, Any]] = []
        for h in history:
            g_role = "model" if h["role"] == "assistant" else "user"
            # Gemini expects alternating turns where possible; merge consecutive same roles
            if contents and contents[-1]["role"] == g_role:
                contents[-1]["parts"].append({"text": h["content"]})
            else:
                contents.append({"role": g_role, "parts": [{"text": h["content"]}]})

        if contents and contents[-1]["role"] == "user":
            contents[-1]["parts"].append({"text": prompt})
        else:
            contents.append({"role": "user", "parts": [{"text": prompt}]})

        # Ensure conversation starts with user role for Gemini
        while contents and contents[0]["role"] != "user":
            contents.pop(0)

        generation_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload: Dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": generation_config,
        }

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            if resp.status_code != 200:
                raise RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:250]}")
            data = resp.json()

        candidates = data.get("candidates") or []
        if not candidates:
            block_reason = (data.get("promptFeedback") or {}).get("blockReason")
            if block_reason:
                return REFUSAL_MESSAGE
            raise RuntimeError("Gemini returned no candidates")

        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
        text = _clean_model_output(text)
        if not text:
            finish = candidates[0].get("finishReason", "")
            if finish == "SAFETY":
                return REFUSAL_MESSAGE
            raise RuntimeError(f"Gemini returned empty text (finishReason={finish})")
        return text

    async def _call_groq(
        self,
        prompt: str,
        history: List[Dict[str, str]],
        system_prompt: str,
        api_key: str,
        model: str,
        temperature: float = 0.25,
        max_tokens: int = 2048,
        json_mode: bool = False,
    ) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        for h in history:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": prompt})

        effective_max = max(max_tokens, 4096) if "gpt-oss" in model else max_tokens
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": effective_max,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Groq HTTP {resp.status_code}: {resp.text[:250]}")
            data = resp.json()

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Groq returned no choices")
        content = ((choices[0].get("message") or {}).get("content")) or ""
        content = _clean_model_output(content)
        if not content:
            raise RuntimeError(f"Groq model {model} returned empty content")
        return content

    def _build_attempts(
        self,
        custom_api_key: Optional[str] = None,
        speed: str = "Detailed",
    ) -> List[Tuple[str, str, str]]:
        """Return ordered list of (provider, model, api_key) attempts."""
        attempts: List[Tuple[str, str, str]] = []
        custom_key = (custom_api_key or "").strip()

        if custom_key:
            if custom_key.startswith("gsk_"):
                attempts.append(("groq", self.groq_model, custom_key))
                attempts.append(("groq", self.groq_fallback_model, custom_key))
            else:
                attempts.append(("gemini", self.gemini_model, custom_key))
                attempts.append(("gemini", self.gemini_fallback_model, custom_key))

        gemini_chain: List[Tuple[str, str, str]] = []
        if self.gemini_api_key:
            gemini_chain.append(("gemini", self.gemini_model, self.gemini_api_key))
            if self.gemini_fallback_model and self.gemini_fallback_model != self.gemini_model:
                gemini_chain.append(("gemini", self.gemini_fallback_model, self.gemini_api_key))

        groq_chain: List[Tuple[str, str, str]] = []
        if self.groq_api_key:
            groq_chain.append(("groq", self.groq_model, self.groq_api_key))
            if self.groq_fallback_model and self.groq_fallback_model != self.groq_model:
                groq_chain.append(("groq", self.groq_fallback_model, self.groq_api_key))

        use_groq_first = (speed or "").lower() == "fast" or self.primary_provider == "groq"
        if use_groq_first:
            attempts.extend(groq_chain)
            attempts.extend(gemini_chain)
        else:
            attempts.extend(gemini_chain)
            attempts.extend(groq_chain)

        return attempts

    async def generate_chat_with_meta(
        self,
        prompt: str,
        history: Optional[List[Dict[str, Any]]] = None,
        custom_api_key: Optional[str] = None,
        speed: str = "Detailed",
    ) -> Dict[str, str]:
        preflight = check_preflight_rules(prompt)
        if preflight is not None:
            text, label = preflight
            provider, _, model = label.partition(":")
            return {"response": text, "provider": provider, "model": model or label}

        sys_prompt = SYSTEM_PROMPT
        if (speed or "").lower() == "fast":
            sys_prompt += FAST_MODE_ADDENDUM

        clean_hist = _sanitize_history(history, prompt)
        attempts = self._build_attempts(custom_api_key=custom_api_key, speed=speed)

        last_err: Optional[Exception] = None
        for provider, model, key in attempts:
            try:
                if provider == "gemini":
                    text = await self._call_gemini(
                        prompt=prompt,
                        history=clean_hist,
                        system_prompt=sys_prompt,
                        api_key=key,
                        model=model,
                        temperature=0.15,
                        max_tokens=4096,
                    )
                else:
                    text = await self._call_groq(
                        prompt=prompt,
                        history=clean_hist,
                        system_prompt=sys_prompt,
                        api_key=key,
                        model=model,
                        temperature=0.15,
                        max_tokens=4096,
                    )
                return {"response": text, "provider": provider, "model": model}
            except Exception as exc:
                last_err = exc
                print(f"[AI Failover] {provider}/{model} failed: {exc!r}")

        from app.ai.groq_client import get_fallback_legal_response
        print(f"[AI Fallback] All LLM providers failed; using offline template. Last error: {last_err!r}")
        return {
            "response": get_fallback_legal_response(prompt),
            "provider": "fallback",
            "model": "offline_template",
        }

    async def generate_chat_response(
        self,
        prompt: str,
        history: Optional[List[Dict[str, Any]]] = None,
        custom_api_key: Optional[str] = None,
        speed: str = "Detailed",
    ) -> str:
        result = await self.generate_chat_with_meta(
            prompt=prompt,
            history=history,
            custom_api_key=custom_api_key,
            speed=speed,
        )
        return result["response"]

    async def analyze_document_json(
        self,
        text: str,
        filename: str,
        custom_api_key: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        snippet = (text or "").strip()[:12000]
        if not snippet:
            return None

        user_prompt = f"Document Name: {filename}\n\nDocument Content:\n{snippet}"
        attempts = self._build_attempts(custom_api_key=custom_api_key, speed="Detailed")
        for provider, model, key in attempts:
            try:
                if provider == "gemini":
                    raw = await self._call_gemini(
                        prompt=user_prompt,
                        history=[],
                        system_prompt=DOCUMENT_ANALYSIS_PROMPT,
                        api_key=key,
                        model=model,
                        temperature=0.2,
                        max_tokens=1500,
                        json_mode=True,
                    )
                else:
                    raw = await self._call_groq(
                        prompt=user_prompt,
                        history=[],
                        system_prompt=DOCUMENT_ANALYSIS_PROMPT,
                        api_key=key,
                        model=model,
                        temperature=0.2,
                        max_tokens=1500,
                        json_mode=True,
                    )
                parsed = json.loads(raw)
                if (
                    isinstance(parsed, dict)
                    and isinstance(parsed.get("summary"), str)
                    and isinstance(parsed.get("detected_sections"), list)
                    and isinstance(parsed.get("actionable_remedies"), list)
                ):
                    return parsed
            except Exception as exc:
                print(f"[Doc AI Failover] {provider}/{model} failed: {exc}")
        return None


ai_client = DualAIClient()
