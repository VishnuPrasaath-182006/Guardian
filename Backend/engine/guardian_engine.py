"""
Guardian AI - Advanced Indian Legal Reasoning Engine
===================================================
Specialized AI Legal Information Assistant integrating:
1. Dynamic Real-time Session Context & Temporal In-force Legal Accuracy (BNS, BNSS, BSA 2023)
2. 4-Pillar Educational Legal Framework:
   - Scenario Analysis
   - Applicable Legal Sections & Statutory Framework (BNS/BNSS/BSA vs IPC/CrPC)
   - Legal Solution & Available Remedies
   - Step-by-Step Actionable Legal Steps
   - Summary & Conclusion + Educational Disclaimer
3. Multi-Turn Session Memory (Context-aware follow-up reasoning)
4. Full Multilingual Indian Language Suite (Hindi, Tamil, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, Hinglish, Tanglish)
5. Grounded across all 110 Bare Act Sections in acts_database.json and statutory overlap rules
6. Strict Law-Only Guardrails & Natural Humanlike Persona
7. Qwen 2.5 7B LoRA fine-tuned adapter / Cloud Groq fallback
"""

import os
import re
import sys
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# Lazy load heavy dependencies on demand
torch = None
AutoTokenizer = None
AutoModelForCausalLM = None
PeftModel = None

try:
    from groq import Groq
except ImportError:
    Groq = None

from engine.rag_engine import rag_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("GuardianEngine")

# Load Acts Database and Overlap Rules for complete Grounding
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ACTS_DB: Dict[str, Dict[str, Any]] = {}
OVERLAP_DB: Dict[str, List[Dict[str, Any]]] = {}

try:
    db_file = DATA_DIR / "acts_database.json"
    if not db_file.exists():
        db_file = DATA_DIR / "ipc.json"
    if db_file.exists():
        with open(db_file, "r", encoding="utf-8") as f:
            ACTS_DB = json.load(f)
            
    overlap_file = DATA_DIR / "overlap_rules.json"
    if overlap_file.exists():
        with open(overlap_file, "r", encoding="utf-8") as f:
            OVERLAP_DB = json.load(f)
    logger.info(f"Loaded {len(ACTS_DB)} bare act sections and {len(OVERLAP_DB)} overlap rules.")
except Exception as e:
    logger.error(f"Error loading legal databases in guardian_engine: {e}")

# ---------------------------------------------------------------------------
# Conversational Helper Functions
# ---------------------------------------------------------------------------

def clean_input_text(text: str) -> str:
    """Cleans input text while preserving alphanumeric, script characters and legal identifiers."""
    if not text:
        return ""
    t = text.replace('\r', ' ').replace('\n', ' ').replace('\t', ' ')
    t = re.sub(r'[/\\#@_~`]+', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def clean_symbols_and_format_markdown(text: str) -> str:
    """
    Strips emojis and decorative symbols, ensures proper markdown bullet lists (- )
    and clean markdown table formatting.
    """
    if not text:
        return ""
    t = text
    
    # 1. Remove all emojis and decorative symbols (including variation selectors and invisible joiners)
    t = re.sub(r'[\U00010000-\U0010ffff]', '', t)
    t = re.sub(r'[\u2600-\u27BF\u2300-\u23FF\u2B50]', '', t)
    t = re.sub(r'[\uFE00-\uFE0F\u200D\u200E\u200F\u202A-\u202E\u00A0]', ' ', t)
    t = re.sub(r'[§⚖🏛🔴🟡🟢📋💡🛡📌●▪▫‣★☆✓✔✕✖]', '', t)
    
    # 2. Standardize Unicode bullets at line starts into standard markdown hyphen lists
    t = re.sub(r'^[ \t]*[•●▪▫‣][ \t]*', '- ', t, flags=re.MULTILINE)
    
    # 3. Standardize indented sub-bullets
    t = re.sub(r'^[ \t]+[•●▪▫‣][ \t]*', '  - ', t, flags=re.MULTILINE)
    
    # 4. Clean duplicate bullet markers
    t = re.sub(r'^[ \t]*-[ \t]+[•●▪▫‣\-][ \t]*', '- ', t, flags=re.MULTILINE)
    
    # 5. Clean up markdown heading spacing
    t = re.sub(r'^(#{1,6})[ \t]+', r'\1 ', t, flags=re.MULTILINE)
    
    # 6. Ensure proper line separation around markdown tables (without breaking rows inside tables)
    t = re.sub(r'([^\n|])\n(\|[^\n]+\|)', r'\1\n\n\2', t)
    t = re.sub(r'(\|[^\n]+\|)\n([^\n|])', r'\1\n\n\2', t)
    t = re.sub(r'(\|[^\n]+\|)\n\s*\n(\|[^\n]+\|)', r'\1\n\2', t)
    
    # Clean up multiple spaces and multi-blank lines exceeding 2
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()

def is_greeting(text: str) -> bool:
    t = text.lower().strip()
    greetings = [
        "hi", "hello", "hey", "namaste", "vanakkam", "namaskara", "namaskaram",
        "adaab", "sat sri akal", "khem cho", "pranam", "greetings", "good morning",
        "good afternoon", "good evening", "hi guardian", "hello guardian", "hey guardian",
        "vanakkam guardian", "namaste guardian", "ola", "yo", "hai", "heyy", "hii", "hiii"
    ]
    t_clean = re.sub(r'[^a-zA-Z\u0900-\u0D7F\s]', '', t).strip()
    if t_clean in greetings:
        return True
    return any(t.startswith(g + " ") or t == g for g in greetings)

def is_wellbeing_query(text: str) -> bool:
    t = text.lower().strip()
    wellbeing = [
        "how are you", "how r u", "how are you doing", "how do you do",
        "how is it going", "how's it going", "are you fine", "how are things",
        "kaise ho", "kya haal hai", "eppadi irukkeenga", "eppadi irukeenga",
        "ela unnaru", "hegiddira", "sukhamano", "kemon acho", "kem cho", "how are u"
    ]
    return any(w in t for w in wellbeing)

def is_thanks_or_ack(text: str) -> bool:
    t = text.lower().strip()
    thanks = [
        "thank you", "thanks", "thx", "dhanyawad", "dhanyavad", "nandri",
        "shukriya", "danyavadamulu", "dhanyavada", "dhonyobad", "aabhar",
        "dhanvaad", "ok thanks", "great thanks", "got it thanks",
        "thank u", "thank you so much", "thank u so much", "thanks a lot", "thanks much",
        "tq", "ty", "tysm", "thankyou", "thanks u", "ok", "okay", "k", "fine", "understood", "got it", "nice", "great"
    ]
    t_clean = re.sub(r'[^a-zA-Z\u0900-\u0D7F\s]', '', t).strip()
    if t_clean in thanks:
        return True
    if re.search(r'\b(thank\s*(?:you|u)|thanks|thx|tq|ty|tysm|shukriya|dhanyawad|nandri)\b', t):
        return True
    return any(t.startswith(th) for th in thanks)

def is_farewell(text: str) -> bool:
    t = text.lower().strip()
    farewells = [
        "bye", "goodbye", "see you", "tata", "alvida", "poitu varen",
        "cya", "take care", "good night", "shubh ratri", "meendum santhipom", "byee", "bye bye"
    ]
    t_clean = re.sub(r'[^a-zA-Z\u0900-\u0D7F\s]', '', t).strip()
    if t_clean in farewells:
        return True
    return any(t.startswith(f) for f in farewells)

def is_capability_query(text: str) -> bool:
    t = text.lower().strip()
    caps = [
        "who are you", "what can you do", "help me", "what is your name",
        "what are you", "your capabilities", "introduce yourself",
        "tum kaun ho", "aap kaun ho", "neenga yaar", "nuvvu evaru", "neenu yaaru"
    ]
    return any(c in t for c in caps)

def is_legal_query(text: str) -> bool:
    """Strict scope verification to differentiate legal matters from general math / non-law topics."""
    t = text.lower()
    
    # Mathematical / off-topic filter
    math_patterns = [
        r'\b\d+\s*[\+\-\*\/\^%]\s*\d+\b',
        r'\b(?:calculate|solve|derivative|integral|equation|formula|matrix|square root)\b',
        r'\b(?:recipe|cook|movie|song|cricket score|weather forecast|write a python script|write a poem)\b',
        r'\b(?:who is the president of|capital of|distance between)\b'
    ]
    for pat in math_patterns:
        if re.search(pat, t):
            legal_override = ["section", "ipc", "bns", "bnss", "bsa", "act", "fir", "police", "court", "law", "arrest", "cheque", "deposit", "tenant", "landlord", "salary", "accident", "fraud", "scam", "theft", "stolen", "stole", "murder", "threat", "आईपीसी", "धारा"]
            if not any(k in t for k in legal_override):
                return False

    legal_keywords = [
        "law", "legal", "section", "act", "ipc", "crpc", "bns", "bnss", "bsa", "cpc",
        "court", "police", "fir", "bail", "arrest", "warrant", "crime", "offence", "complaint",
        "theft", "steal", "stole", "stolen", "stealing", "thief", "robbery", "robbed", "mugged",
        "dacoity", "extortion", "extort", "blackmail", "blackmailing", "cheating", "cheat",
        "fraud", "forgery", "fake document", "misappropriation", "breach of trust", "hurt",
        "grievous hurt", "assault", "murder", "culpable homicide", "attempt to murder", "kidnap",
        "kidnapping", "rape", "modesty", "sexual harassment", "stalking", "voyeurism", "cruelty", "dowry",
        "tenant", "landlord", "rent", "security deposit", "eviction", "lease", "agreement", "property",
        "encroach", "encroached", "encroachment", "trespass", "patta", "land", "plot", "boundary",
        "cheque", "check", "bounce", "bounced", "dishonour", "dishonored", "138",
        "salary", "fired", "terminated", "termination", "severance", "wages", "wage", "labor", "employment",
        "accident", "hit", "crash", "collision", "speeding", "rash driving", "mact", "compensation",
        "vehicle", "motorcycle", "bike", "car", "highway", "injury", "hospital",
        "consumer", "defective", "refund", "warranty", "seller", "amazon", "flipkart", "airline",
        "defamation", "defame", "defamed", "defamatory", "slander", "libel", "reputation", "false allegation", "tarnish",
        "cyber", "scam", "otp", "phishing", "telegram", "hacked",
        "threat", "threaten", "threatening", "threatened", "witness", "testify", "testimony",
        "harassment", "divorce", "maintenance", "alimony",
        "dhara", "kanoon", "sattam", "nyaya", "niyama", "nyayam", "adhiniyam",
        "धारा", "कानून", "आईपीसी", "सीआरपीसी", "बीएनएस", "सजा", "जमानत", "पुलिस", "एफआईआर", "अदालत", "किराया", "वेतन", "चोरी", "धमकी", "धोखा", "पैसे", "मुकदमा",
        "சட்டம்", "பிரிவு", "நீதிமன்றம்", "காவல்துறை", "கைது", "வாடகை", "மோசடி", "விபத்து", "திருட்டு", "மிரட்டல்",
        "చట్టం", "సెక్షన్", "పోలీస్", "కోర్టు", "బెయిల్", "అద్దె", "మోసం", "దొంగతనం", "బెదిరింపు"
    ]
    return any(k in t for k in legal_keywords) or any(char in t for char in ["§", "⚖", "🏛"])

def extract_session_context(message: str, history: List[Dict[str, str]]) -> Tuple[str, Optional[str]]:
    """
    Enriches current user message with context from previous session turns if it's a follow-up query.
    """
    clean_msg = message.strip()
    if not history:
        return clean_msg, None
        
    last_user_turn = None
    for turn in reversed(history):
        if turn.get("role") == "user":
            last_user_turn = turn.get("content", "").strip()
            break
            
    if not last_user_turn:
        return clean_msg, None

    followup_patterns = [
        r'\b(?:what is the punishment|what about punishment|how much punishment|punishment)\b',
        r'\b(?:what is the next step|what should i do|what to do next|what is the solution|how to solve|next step|steps)\b',
        r'\b(?:is it bailable|is it cognizable|bailable or not|can police arrest)\b',
        r'\b(?:applicable sections|which section|what section|section for this)\b',
        r'\b(?:what if|and then|how much fine|where to file|in court)\b'
    ]
    
    is_followup = any(re.search(pat, clean_msg.lower()) for pat in followup_patterns) or len(clean_msg.split()) <= 4
    
    if is_followup:
        combined_query = f"{last_user_turn} [Follow-up question: {clean_msg}]"
        return combined_query, last_user_turn
        
    return clean_msg, None

def get_system_prompt() -> str:
    """Returns dynamic system prompt with current date and July 1, 2024 statutory transition context."""
    today_str = datetime.now().strftime("%B %d, %Y")
    return f"""You are **Guardian**, the state-of-the-art AI Legal Information Assistant specializing in Indian Law.
Today's Date: {today_str}.

### CRITICAL TEMPORAL & STATUTORY DIRECTIVE:
1. In India, the new criminal laws:
   - **Bharatiya Nyaya Sanhita, 2023 (BNS)** [Replaced IPC 1860]
   - **Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS)** [Replaced CrPC 1973]
   - **Bharatiya Sakshya Adhiniyam, 2023 (BSA)** [Replaced IEA 1872]
   came into full legal force on **July 1, 2024**.
2. For all criminal and procedural queries, always state the **Current Law (BNS/BNSS/BSA)** first as primary, followed by the former Indian Penal Code (IPC) / CrPC counterpart in parentheses for educational clarity.
3. Your responses MUST adhere strictly to the 4-Pillar Educational Legal Framework using clean markdown bullets and tables without emojis or decorative symbols:
   ### Scenario Analysis
   ### Applicable Legal Sections & Statutory Framework
   (Include a Markdown Table for Key Statutory Elements Breakdown)
   ### Legal Solution & Available Remedies
   ### Step-by-Step Actionable Legal Steps
   ### Summary & Conclusion
   (Include Mandatory Educational Disclaimer)
4. Do NOT use emojis, decorative icons, or unnecessary symbols. Format all bullet items cleanly using markdown '-' and all tables using standard markdown table syntax '| Column 1 | Column 2 |'.
5. Answer concisely, naturally, and warmly in the user's selected language.
"""

def detect_language(text: str) -> str:
    """Detects Indian script, Romanized Indian language, or English."""
    for char in text:
        code = ord(char)
        if 0x0900 <= code <= 0x097F: return 'hi'  # Hindi / Devanagari
        if 0x0B80 <= code <= 0x0BFF: return 'ta'  # Tamil
        if 0x0C00 <= code <= 0x0C7F: return 'te'  # Telugu
        if 0x0C80 <= code <= 0x0CFF: return 'kn'  # Kannada
        if 0x0D00 <= code <= 0x0D7F: return 'ml'  # Malayalam
        if 0x0980 <= code <= 0x09FF: return 'bn'  # Bengali
        if 0x0A00 <= code <= 0x0A7F: return 'pa'  # Punjabi
        if 0x0A80 <= code <= 0x0AFF: return 'gu'  # Gujarati
        if 0x0B00 <= code <= 0x0B7F: return 'or'  # Odia

    t_lower = text.lower()
    tanglish_words = ["vanakkam", "enakku", "solunga", "pannunga", "illai", "irukku", "theervugal", "pirivugal", "satta", "eppadi", "ungaloda"]
    if any(w in t_lower for w in tanglish_words): return 'tanglish'

    hinglish_words = ["namaste", "mujhe", "batao", "kijiye", "nahi", "hota", "karo", "upay", "dharaen", "kanooni", "kaise", "aapka", "kripya", "chahiye"]
    if any(w in t_lower for w in hinglish_words): return 'hinglish'

    return 'en'

# ---------------------------------------------------------------------------
# Multilingual Dictionaries
# ---------------------------------------------------------------------------

MULTILINGUAL_CONVERSATIONS = {
    'en': {
        'greeting': "Hello! I am **Guardian**, your AI Legal Assistant specializing in Indian Law. How are you doing today? How can I assist you with your legal questions or scenario?",
        'wellbeing': "I'm doing well, thank you for asking! I am **Guardian**, here and ready to assist you with Indian law and legal guidance. What legal matter or situation can I help you analyze today?",
        'thanks': "You're very welcome! If you have any further legal questions, need clarification on a section, or want to explore practical next steps, I'm right here to help.",
        'farewell': "Goodbye! Take care and have a wonderful day ahead. Feel free to come back whenever you need legal assistance or guidance!",
        'capabilities': "I am **Guardian**, an AI Legal Information Assistant specializing in Indian Law. I provide structured Scenario Analysis, Current BNS/BNSS/BSA Sections, Legal Remedies, and Step-by-Step Actionable Next Steps.",
        'offtopic': "Hello! I am **Guardian**, an AI assistant specifically dedicated to Indian Law and legal guidance. I specialize in legal queries, police procedures, BNS/IPC sections, and court remedies. How can I assist you with a legal question today?"
    },
    'hi': {
        'greeting': "नमस्ते! मैं **Guardian** हूँ, भारतीय कानून में विशेषज्ञता रखने वाला आपका AI लीगल असिस्टेंट। आज मैं आपकी कानूनी स्थिति या प्रश्न में कैसे सहायता कर सकता हूँ?",
        'wellbeing': "मैं बहुत अच्छा हूँ, पूछने के लिए धन्यवाद! मैं **Guardian** हूँ और भारतीय कानून में आपकी मदद के लिए तैयार हूँ। आज आपका क्या कानूनी सवाल है?",
        'thanks': "आपका बहुत-बहुत स्वागत है! यदि आपके पास कोई अन्य कानूनी प्रश्न हो या किसी धारा को समझना हो, तो बेझिझक पूछें।",
        'farewell': "अलविदा! अपना ध्यान रखें। जब भी आपको कानूनी मार्गदर्शन की आवश्यकता हो, आप कभी भी यहाँ आ सकते हैं!",
        'capabilities': "मैं **Guardian** हूँ, भारतीय कानून का AI सहायक। मैं केस का विश्लेषण, लागू BNS/IPC धाराएं, कानूनी समाधान और चरणबद्ध कानूनी कदम समझाता हूँ।",
        'offtopic': "नमस्ते! मैं **Guardian** हूँ, केवल भारतीय कानून में विशेषज्ञ AI सहायक। कृपया कानून से संबंधित प्रश्न पूछें!"
    },
    'ta': {
        'greeting': "வணக்கம்! நான் **Guardian**, இந்திய சட்டத்திற்கான உங்கள் AI சட்ட உதவியாளர். இன்று உங்கள் சட்ட வினாக்கள் அல்லது சூழ்நிலைக்கு நான் எவ்வாறு உதவ முடியும்?",
        'wellbeing': "நான் நலமாக உள்ளேன், கேட்டதற்கு நன்றி! நான் **Guardian**, இந்திய சட்ட வழிகாட்டுதலில் உங்களுக்கு உதவ தயாராக உள்ளேன். உங்கள் சட்ட சந்தேகம் என்ன?",
        'thanks': "மிக்க மகிழ்ச்சி! மேலும் ஏதேனும் சட்ட சந்தேகங்கள் இருந்தாலோ அல்லது அடுத்தகட்ட நடவடிக்கைகள் தேவைப்பட்டாலோ தயங்காமல் கேளுங்கள்.",
        'farewell': "வணக்கம்! நல்வாழ்த்துகள். சட்ட உதவி தேவைப்படும்போது எப்போது வேண்டுமானாலும் என்னை அணுகலாம்!",
        'capabilities': "நான் **Guardian**, இந்திய சட்டத்திற்கான AI உதவியாளர். வழக்கு பகுப்பாய்வு, BNS/IPC சட்டப் பிரிவுகள், சட்ட தீர்வுகள் மற்றும் நடைமுறை படிகளை வழங்குகிறேன்.",
        'offtopic': "வணக்கம்! நான் **Guardian**, இந்திய சட்டத்திற்கு மட்டுமேயான AI உதவியாளர். தயவுசெய்து சட்டம் தொடர்பான கேள்விகளைக் கேளுங்கள்!"
    },
    'te': {
        'greeting': "నమస్కారం! నేను **Guardian**, భారతీయ చట్టాల AI సహాయకుడిని. ఈ రోజు మీకు న్యాయపరంగా ఎలా సహాయపడగలను?",
        'wellbeing': "నేను బాగున్నాను, అడిగినందుకు ధన్యవాదాలు! నేను **Guardian**, భారతీయ చట్టాల పరిష్కారాలకు సిద్ధంగా ఉన్నాను.",
        'thanks': "చాలా ధన్యవాదాలు! ఇంకేమైనా చట్టపరమైన ప్రశ్నలు ఉంటే ఎప్పుడైనా అడగండి.",
        'farewell': "వీడ్కోలు! జాగ్రత్తగా ఉండండి. న్యాయ సహాయం కోసం ఎప్పుడైనా సంప్రదించండి!",
        'capabilities': "నేను **Guardian**, భారతీయ చట్టాల AI సహాయకుడిని. పరిస్థితి విశ్లేషణ, BNS/IPC సెక్షన్లు, చట్టపరమైన పరిష్కారాలను వివరిస్తాను.",
        'offtopic': "నమస్కారం! నేను **Guardian**, భారతీయ చట్టాల కొరకు మాత్రమే పనిచేసే AI సహాయకుడిని. దయచేసి చట్టపరమైన ప్రశ్నలు అడగండి!"
    },
    'kn': {
        'greeting': "ನಮಸ್ಕಾರ! ನಾನು **Guardian**, ಭಾರತೀಯ ಕಾನೂನಿನ AI ಸಹಾಯಕ. ಇಂದು ನಿಮ್ಮ ಕಾನೂನು ಪ್ರಶ್ನೆಗಳಿಗೆ ನಾನು ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ?",
        'wellbeing': "ನಾನು ಆರಾಮಾಗಿದ್ದೇನೆ, ವಿಚಾರಿಸಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದಗಳು! ನಾನು **Guardian**, ಭಾರತೀಯ ಕಾನೂನು ನೆರವಿಗೆ ಸಿದ್ಧನಾಗಿದ್ದೇನೆ.",
        'thanks': "ತುಂಬಾ ಧನ್ಯವಾದಗಳು! ಇನ್ನಾವುದೇ ಕಾನೂನು ಪ್ರಶ್ನೆಗಳಿದ್ದರೆ ಖಂಡಿತವಾಗಿ ಕೇಳಿ.",
        'farewell': "ಶುಭ ವಿದಾಯ! ಕಾಳಜಿ ವಹಿಸಿ. ಕಾನೂನು ನೆರವಿಗೆ ಯಾವಾಗ ಬೇಕಾದರೂ ಸಂಪರ್ಕಿಸಿ.",
        'capabilities': "ನಾನು **Guardian**, ಭಾರತೀಯ ಕಾನೂನಿನ AI ಸಹಾಯಕ. ಸನ್ನಿವೇಶ ವಿಶ್ಲೇಷಣೆ, ಕಾನೂನು ವಿಭಾಗಗಳು, ಪರಿಹಾರಗಳು ಮತ್ತು ಕಾನೂನು ಕ್ರಮಗಳನ್ನು ಒದಗಿಸುತ್ತೇನೆ.",
        'offtopic': "ನಮಸ್ಕಾರ! ನಾನು **Guardian**, ಭಾರತೀಯ ಕಾನೂನಿನ AI ಸಹಾಯಕ ಮಾತ್ರ. ದಯವಿಟ್ಟು ಕಾನೂನಿಗೆ ಸಂಬಂಧಿಸಿದ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ!"
    },
    'ml': {
        'greeting': "നമസ്കാരം! ഞാൻ **Guardian**, ഇന്ത്യൻ നിയമത്തിലെ നിങ്ങളുടെ AI ലീഗൽ അസിസ്റ്റന്റ്. ഇന്ന് ഞാൻ നിങ്ങളെ എങ്ങനെ സഹായിക്കണം?",
        'wellbeing': "എനിക്ക് സുഖമാണ്, ചോദിച്ചതിന് നന്ദി! ഞാൻ **Guardian**, ഇന്ത്യൻ നിയമ സഹായത്തിനായി ഇവിടെയുണ്ട്.",
        'thanks': "സ്വാഗതം! കൂടുതൽ നിയമപരമായ സംശയങ്ങളുണ്ടെങ്കിൽ എപ്പോൾ വേണമെങ്കിലും ചോദിക്കാം.",
        'farewell': "വിട! നന്മകൾ നേരുന്നു. നിയമപരമായ സഹായത്തിനായി എപ്പോഴും സമീപിക്കാം.",
        'capabilities': "ഞാൻ **Guardian**, ഇന്ത്യൻ നിയമ AI അസിസ്റ്റന്റ്. കേസ് സാഹചര്യം, നിയമ വകുപ്പുകൾ, പരിഹാരങ്ങൾ എന്നിവ വിശദീകരിക്കുന്നു.",
        'offtopic': "നമസ്കാരം! ഞാൻ **Guardian**, ഇന്ത്യൻ നിയമത്തിൽ മാത്രം സഹായിക്കുന്ന AI അസിസ്റ്റന്റാണ്. ദയവായി നിയമപരമായ ചോദ്യങ്ങൾ ചോദിക്കുക!"
    },
    'bn': {
        'greeting': "নমস্কার! আমি **Guardian**, ভারতীয় আইনের আপনার AI লিগ্যাল সহকারী। আজ আমি আপনাকে কীভাবে সাহায্য করতে পারি?",
        'wellbeing': "আমি ভালো আছি, জিজ্ঞাসা করার জন্য ধন্যবাদ! আমি **Guardian**, ভারতীয় আইনের পরামর্শের জন্য প্রস্তুত।",
        'thanks': "আপনাকে স্বাগতম! আরও কোনো আইনি প্রশ্ন থাকলে নির্দ্বিধায় জিজ্ঞাসা করুন।",
        'farewell': "বিদায়! ভালো থাকবেন। আইনি সহায়তার জন্য যেকোনো সময় যোগাযোগ করুন।",
        'capabilities': "আমি **Guardian**, ভারতীয় আইনের AI সহকারী। পরিস্থিতি বিশ্লেষণ, BNS/IPC ধারা, আইনি প্রতিকার ও পদক্ষেপ ব্যাখ্যা করি।",
        'offtopic': "নমস্কার! আমি **Guardian**, শুধুমাত্র ভারতীয় আইনের AI সহকারী। দয়া করে আইন সংক্রান্ত প্রশ্ন জিজ্ঞাসা করুন!"
    },
    'mr': {
        'greeting': "नमस्कार! मी **Guardian**, भारतीय कायद्यातील आपला AI लीगल असिस्टंट. आज मी आपल्याला कशी मदत करू शकतो?",
        'wellbeing': "मी मजेत आहे, विचारल्याबद्दल धन्यवाद! मी **Guardian**, भारतीय कायद्याच्या मदतीसाठी तयार आहे.",
        'thanks': "आपले स्वागत आहे! इतर काही कायदेशीर प्रश्न असल्यास नक्की विचारा.",
        'farewell': "अलविदा! काळजी घ्या. कायदेशीर मार्गदर्शनासाठी कधीही संपर्क करा.",
        'capabilities': "मी **Guardian**, भारतीय कायद्याचा AI सहाय्यक. केसचे विश्लेषण, BNS/IPC कलमे, कायदेशीर उपाय आणि पुढील पावले स्पष्ट करतो.",
        'offtopic': "नमस्कार! मी **Guardian**, केवळ भारतीय कायद्यासाठी समर्पित AI सहाय्यक आहे. कृपया कायद्याशी संबंधित प्रश्न विचारा!"
    },
    'gu': {
        'greeting': "નમસ્તે! હું **Guardian** છું, ભારતીય કાયદાનો તમારો AI લીગલ આસિસ્ટન્ટ. આજે હું તમને કેવી રીતે મદદ કરી શકું?",
        'wellbeing': "હું મજામાં છું, પૂછવા માટે આભાર! હું **Guardian** છું અને ભારતીય કાયદાની સહાય માટે તૈયાર છું.",
        'thanks': "તમારું સ્વાગત છે! જો કોઈ અન્ય કાનૂની પ્રશ્ન હોય તો જરૂર પૂછો.",
        'farewell': "આવજો! કાનૂની માર્ગદર્શન માટે ક્યારેય પણ સંપર્ક કરો.",
        'capabilities': "હું **Guardian** છું, ભારતીય કાયદાનો AI સહાયક. કેસ વિશ્લેષણ, કાનૂની કલમો, ઉપાયો અને કાનૂની પગલાં અંગે માર્ગદર્શન આપું છું.",
        'offtopic': "નમસ્તે! હું **Guardian** છું, ફક્ત ભારતીય કાયદાનો AI સહાયક. કૃપા કરીને કાયદા સંબંધિત પ્રશ્નો પૂછો!"
    },
    'pa': {
        'greeting': "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ **Guardian** ਹਾਂ, ਤੁਹਾਡਾ AI ਕਾਨੂੰਨੀ ਸਹਾਇਕ। ਭਾਰਤੀ ਕਾਨੂੰਨ ਬਾਰੇ ਮੈਂ ਤੁਹਾਡੀ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?",
        'wellbeing': "ਮੈਂ ਬਿਲਕੁਲ ਠੀਕ ਹਾਂ, ਪੁੱਛਣ ਲਈ ਧੰਨਵਾਦ! ਮੈਂ **Guardian** ਹਾਂ ਅਤੇ ਤੁਹਾਡੇ ਕਾਨੂੰਨੀ ਸਵਾਲਾਂ ਦੇ ਹੱਲ ਲਈ ਤਿਆਰ ਹਾਂ।",
        'thanks': "ਜੀ ਆਇਆਂ ਨੂੰ! ਜੇਕਰ ਕੋਈ ਹੋਰ ਕਾਨੂੰਨੀ ਸਵਾਲ ਹੋਵੇ ਤਾਂ ਕਦੇ ਵੀ ਪੁੱਛੋ।",
        'farewell': "ਅਲਵਿਦਾ! ਆਪਣਾ ਧਿਆਨ ਰੱਖੋ। ਕਾਨੂੰਨੀ ਸਹਾਇਤਾ ਲਈ ਕਦੇ ਵੀ ਸੰਪਰਕ ਕਰੋ।",
        'capabilities': "ਮੈਂ **Guardian** ਹਾਂ, ਭਾਰਤੀ ਕਾਨੂੰਨ ਦਾ AI ਸਹਾਇਕ। ਸਥਿਤੀ ਦਾ ਵਿਸ਼ਲੇਸ਼ਣ, BNS/IPC ਧਾਰਾਵਾਂ, ਕਾਨੂੰਨੀ ਹੱਲ ਅਤੇ ਅਗਲੇ ਕਦਮਾਂ ਬਾਰੇ ਦੱਸਦਾ ਹਾਂ।",
        'offtopic': "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ **Guardian** ਹਾਂ, ਕੇਵਲ ਭਾਰਤੀ ਕਾਨੂੰਨ ਦਾ AI ਸਹਾਇਕ। ਕਿਰਪਾ ਕਰਕੇ ਕਾਨੂੰਨ ਨਾਲ ਸੰਬੰਧਿਤ ਸਵਾਲ ਪੁੱਛੋ!"
    },
    'or': {
        'greeting': "ନମସ୍କାର! ମୁଁ **Guardian**, ଆପଣଙ୍କ AI ଆଇନ ସହାୟକ। ଭାରତୀୟ ଆଇନ ବିଷୟରେ ମୁଁ ଆପଣଙ୍କୁ କିପରି ସାହାଯ୍ୟ କରିପାରିବି?",
        'wellbeing': "ମୁଁ ଭଲ ଅଛି, ପଚାରିଥିବାରୁ ଧନ୍ୟବାଦ! ମୁଁ **Guardian**, ଆପଣଙ୍କ ଆଇନଗତ ପ୍ରଶ୍ନର ସମାଧାନ ପାଇଁ ପ୍ରସ୍ତୁତ।",
        'thanks': "ସ୍ୱାଗତ! ଅନ୍ୟ କୌଣସି ଆଇନଗତ ପ୍ରଶ୍ନ ଥିଲେ ପଚାରନ୍ତୁ।",
        'farewell': "ବିଦାୟ! ଆଇନଗତ ସହାୟତା ଆବଶ୍ୟକ ହେଲେ ଯୋଗାଯୋଗ କରନ୍ତୁ।",
        'capabilities': "ମୁଁ **Guardian**, ଭାରତୀୟ ଆଇନର AI ସହାୟକ। ପରିସ୍ଥିତି ବିଶ୍ଳେଷଣ, ଆଇନଗତ ଧାରା, ସମାଧାନ ଏବଂ ଆଇନଗତ ପଦକ୍ଷେପ ବୁଝାଇଥାଏ।",
        'offtopic': "ନମସ୍କାର! ମୁଁ **Guardian**, କେବଳ ଭାରତୀୟ ଆଇନର AI ସହାୟକ। ଦୟାକରି ଆଇନ ସମ୍ବନ୍ଧୀୟ ପ୍ରଶ୍ନ ପଚାରନ୍ତୁ!"
    },
    'hinglish': {
        'greeting': "Namaste! Main **Guardian** hoon, aapka AI Legal Assistant. Indian Law ke baare mein aapko kya madad chahiye?",
        'wellbeing': "Main theek hoon, poochne ke liye shukriya! Main **Guardian** hoon aur aapki legal help ke liye tayyar hoon. Aap kya jaanna chahte hain?",
        'thanks': "Aapka swagat hai! Agar koi aur legal sawaal ho toh zaroor poochiye.",
        'farewell': "Alvida! Apna khayal rakhiye. Jab bhi legal guidance ki zaroorat ho, aap aa sakte hain.",
        'capabilities': "Main **Guardian** hoon, Indian Law ka AI assistant. Scenario analysis, BNS/IPC sections, legal solutions aur step-by-step practical steps detail mein explain karta hoon.",
        'offtopic': "Main **Guardian** hoon, specialized Indian Law AI assistant. Main general math ya non-legal topics handle nahi karta. Kripya kanoon se juda sawaal poochein!"
    },
    'tanglish': {
        'greeting': "Vanakkam! Naan **Guardian**, ungaloda AI Legal Assistant. Indian Law la ungalukku enna help venum?",
        'wellbeing': "Naan nalla irukken, kettathukku nandri! Naan **Guardian**, ungaloda legal queries ku help panna ready. Enna doubt?",
        'thanks': "Welcome! Vera edhavadhu legal doubt irundha eppo venaalum kelunga.",
        'farewell': "Vanakkam! Take care. Legal help thevai padum pothu contact pannunga.",
        'capabilities': "Naan **Guardian**, Indian Law AI Assistant. Scenario analysis, BNS/IPC sections, legal solutions matrum step-by-step practical legal steps explain pannuven.",
        'offtopic': "Naan **Guardian**, Indian Law ku mattum specialized AI assistant. General math/other topics handle panna maatten. Please legal related question kelunga!"
    }
}

SECTION_HEADINGS = {
    'en': {
        'scenario': "Scenario Analysis",
        'sections': "Applicable Legal Sections & Statutory Framework",
        'solution': "Legal Solution & Available Remedies",
        'steps': "Step-by-Step Actionable Legal Steps",
        'conclusion': "Summary & Conclusion",
        'elements_col': "Statutory Element",
        'present_col': "Present in Facts?",
        'expl_col': "Statutory Interpretation"
    },
    'hi': {
        'scenario': "स्थिति का विश्लेषण (Scenario Analysis)",
        'sections': "लागू कानूनी धाराएं एवं वैधानिक ढांचा (Applicable Sections)",
        'solution': "कानूनी समाधान एवं उपलब्ध उपचार (Legal Solution & Remedies)",
        'steps': "चरणबद्ध कानूनी कदम (Actionable Legal Steps)",
        'conclusion': "निष्कर्ष एवं सारांश (Summary & Conclusion)",
        'elements_col': "वैधानिक तत्व",
        'present_col': "तथ्यों में मौजूद?",
        'expl_col': "कानूनी व्याख्या"
    },
    'ta': {
        'scenario': "வழக்கு சூழ்நிலை பகுப்பாய்வு (Scenario Analysis)",
        'sections': "பொருந்தக்கூடிய சட்டப் பிரிவுகள் (Applicable Sections)",
        'solution': "சட்டத் தீர்வுகள் மற்றும் நிவாரணங்கள் (Legal Solution & Remedies)",
        'steps': "படிப்படியான நடைமுறை சட்ட நடவடிக்கைகள் (Actionable Legal Steps)",
        'conclusion': "சுருக்கம் மற்றும் முடிவுரை (Summary & Conclusion)",
        'elements_col': "சட்ட உறுப்பு",
        'present_col': "பொருந்துகிறதா?",
        'expl_col': "சட்ட விளக்கம்"
    },
    'te': {
        'scenario': "పరిస్థితి విశ్లేషణ (Scenario Analysis)",
        'sections': "వర్తించే చట్టపరమైన సెక్షన్లు (Applicable Sections)",
        'solution': "చట్టపరమైన పరిష్కారాలు (Legal Solution & Remedies)",
        'steps': "దశలవారీ చట్టపరమైన చర్యలు (Actionable Legal Steps)",
        'conclusion': "సారాంశం మరియు ముగింపు (Summary & Conclusion)",
        'elements_col': "చట్టపరమైన అంశం",
        'present_col': "ఉందా?",
        'expl_col': "వివరణ"
    },
    'kn': {
        'scenario': "ಸನ್ನಿವೇಶದ ವಿಶ್ಲೇಷಣೆ (Scenario Analysis)",
        'sections': "ಅನ್ವಯವಾಗುವ ಕಾನೂನು ವಿಭಾಗಗಳು (Applicable Sections)",
        'solution': "ಕಾನೂನು ಪರಿಹಾರಗಳು (Legal Solution & Remedies)",
        'steps': "ಹಂತ-ಹಂತದ ಕಾನೂನು ಕ್ರಮಗಳು (Actionable Legal Steps)",
        'conclusion': "ಸಾರಾಂಶ ಮತ್ತು ತೀರ್ಮಾನ (Summary & Conclusion)",
        'elements_col': "ಕಾನೂನು ಅಂಶ",
        'present_col': "ಹಾಜರಿದೆಯೇ?",
        'expl_col': "ವಿವರಣೆ"
    },
    'ml': {
        'scenario': "കേസ് സാഹചര്യം (Scenario Analysis)",
        'sections': "ബാധകമായ നിയമ വകുപ്പുകൾ (Applicable Sections)",
        'solution': "നിയമപരമായ പരിഹാരങ്ങൾ (Legal Solution & Remedies)",
        'steps': "ഘട്ടം ഘട്ടമായുള്ള നിയമ നടപടികൾ (Actionable Legal Steps)",
        'conclusion': "ഉപസംഹാരം (Summary & Conclusion)",
        'elements_col': "നിയമപരമായ ഘടകം",
        'present_col': "ഉണ്ടോ?",
        'expl_col': "വിശദീകരണം"
    },
    'bn': {
        'scenario': "পরিস্থিতি বিশ্লেষণ (Scenario Analysis)",
        'sections': "প্রযোজ্য আইনি ধারা ও বিধান (Applicable Sections)",
        'solution': "আইনি সমাধান ও প্রতিকার (Legal Solution & Remedies)",
        'steps': "আইনি পদক্ষেপসমূহ (Actionable Legal Steps)",
        'conclusion': "সারসংক্ষেপ ও উপসংহার (Summary & Conclusion)",
        'elements_col': "আইনি উপাদান",
        'present_col': "উপস্থিত?",
        'expl_col': "আইনি ব্যাখ্যা"
    },
    'mr': {
        'scenario': "परिस्थिती विश्लेषण (Scenario Analysis)",
        'sections': "लागू कायदेशीर कलमे व तरतुदी (Applicable Sections)",
        'solution': "कायदेशीर तोडगा व उपाय (Legal Solution & Remedies)",
        'steps': "टप्प्याटप्प्याने कायदेशीर पावले (Actionable Legal Steps)",
        'conclusion': "सारांश व निष्कर्ष (Summary & Conclusion)",
        'elements_col': "कायदेशीर घटक",
        'present_col': "आहे का?",
        'expl_col': "स्पष्टीकरण"
    },
    'gu': {
        'scenario': "કેસ પરિસ્થિતિ વિશ્લેષણ (Scenario Analysis)",
        'sections': "લાગુ પડતી કાનૂની કલમો (Applicable Sections)",
        'solution': "કાનૂની ઉકેલ અને ઉપાયો (Legal Solution & Remedies)",
        'steps': "કાનૂની પગલાં (Actionable Legal Steps)",
        'conclusion': "સારાંશ અને નિષ્કર્ષ (Summary & Conclusion)",
        'elements_col': "કાનૂની તત્વ",
        'present_col': "હાજર છે?",
        'expl_col': "સમજૂતી"
    },
    'pa': {
        'scenario': "ਸਥਿਤੀ ਦਾ ਵਿਸ਼ਲੇਸ਼ਣ (Scenario Analysis)",
        'sections': "ਲਾਗੂ ਕਾਨੂੰਨੀ ਧਾਰਾਵਾਂ (Applicable Sections)",
        'solution': "ਕਾਨੂੰਨੀ ਹੱਲ ਅਤੇ ਉਪਾਅ (Legal Solution & Remedies)",
        'steps': "ਕਾਨੂੰਨੀ ਕਦਮ (Actionable Legal Steps)",
        'conclusion': "ਸਿੱਟਾ (Summary & Conclusion)",
        'elements_col': "ਕਾਨੂੰਨੀ ਤੱਤ",
        'present_col': "ਮੌਜੂਦ ਹੈ?",
        'expl_col': "ਵਿਆਖਿਆ"
    },
    'or': {
        'scenario': "ପରିସ୍ଥିତି ବିଶ୍ଳେଷଣ (Scenario Analysis)",
        'sections': "ପ୍ରଯୁଜ୍ୟ ଆଇନଗତ ଧାରା (Applicable Sections)",
        'solution': "ଆଇନଗତ ସମାଧାନ (Legal Solution & Remedies)",
        'steps': "ଆଇନଗତ ପଦକ୍ଷେପ (Actionable Legal Steps)",
        'conclusion': "ନିଷ୍କର୍ଷ (Summary & Conclusion)",
        'elements_col': "ଆଇନଗତ ଉପାଦାନ",
        'present_col': "ଉପସ୍ଥିତ?",
        'expl_col': "ବ୍ୟାଖ୍ୟା"
    },
    'hinglish': {
        'scenario': "Scenario Analysis (Tathya aur Vivad)",
        'sections': "Applicable Legal Sections & BNS/IPC Dharaen",
        'solution': "Legal Solution & Remedies (Kanooni Upchaar)",
        'steps': "Step-by-Step Actionable Legal Steps",
        'conclusion': "Summary & Conclusion",
        'elements_col': "Statutory Element",
        'present_col': "Present in Facts?",
        'expl_col': "Legal Explanation"
    },
    'tanglish': {
        'scenario': "Scenario Analysis (Vivarangal & Pirachinai)",
        'sections': "Applicable Legal Sections & BNS/IPC Pirivugal",
        'solution': "Legal Solution & Remedies (Satta Theervugal)",
        'steps': "Step-by-Step Actionable Legal Steps",
        'conclusion': "Summary & Conclusion",
        'elements_col': "Statutory Element",
        'present_col': "Present in Facts?",
        'expl_col': "Legal Explanation"
    }
}

DISCLAIMERS = {
    'en': "This response provides general legal information for educational purposes only and does not constitute professional legal advice. Laws and their application can change, and the specific facts of a case may produce a different result. Consult a qualified advocate for advice regarding a specific matter.",
    'hi': "यह जानकारी केवल शैक्षणिक और सूचनात्मक उद्देश्यों के लिए है और इसे पेशेवर कानूनी सलाह नहीं माना जाना चाहिए। किसी विशिष्ट कानूनी मामले के लिए योग्य अधिवक्ता (वकील) से परामर्श लें।",
    'ta': "இந்த தகவல் கல்வி மற்றும் விழிப்புணர்வு நோக்கங்களுக்காக மட்டுமே வழங்கப்படுகிறது, இது முறையான சட்ட ஆலோசனையாகாது. குறிப்பிட்ட சட்டப் பிரச்சனைக்கு தகுதியான வழக்கறிஞரை அணுகவும்.",
    'te': "ఈ సమాచారం విద్యా మరియు అవగాహన ప్రయోజనాల కొరకు మాత్రమే. నిర్దిష్ట కేసు కోసం అర్హత కలిగిన న్యాయవాదిని సంప్రదించండి.",
    'kn': "ಈ ಮಾಹಿತಿಯು ಶೈಕ್ಷಣಿಕ ಉದ್ದೇಶಕ್ಕಾಗಿ ಮಾತ್ರ. ನಿರ್ದಿಷ್ಟ ಕಾನೂನು ಸಲಹೆಗಾಗಿ ಅರ್ಹ ವಕೀಲರನ್ನು ಸಂಪರ್ಕಿಸಿ.",
    'ml': "ഈ വിവരം വിദ്യാഭ്യാസപരമായ ആവശ്യങ്ങൾക്ക് മാത്രമുള്ളതാണ്. നിർദ്ദിഷ്ട വിഷയങ്ങളിൽ അഭിഭാഷകന്റെ ഉപദേശം തേടുക.",
    'bn': "এই তথ্যটি শুধুমাত্র শিক্ষামূলক উদ্দেশ্যে প্রদান করা হয়েছে। সুনির্দিষ্ট আইনি পরামর্শের জন্য আইনজীবী সাথে যোগাযোগ করুন।",
    'mr': "ही माहिती केवळ शैक्षणिक हेतूने दिली आहे. विशिष्ट प्रकरणासाठी तज्ज्ञ वकिलांचा सल्ला घ्यावा.",
    'gu': "આ માહિતી માત્ર શૈક્ષણિક હેતુ માટે છે. ચોક્કસ કાનૂની સલાહ માટે વકીલનો સંપર્ક કરો.",
    'pa': "ਇਹ ਜਾਣਕਾਰੀ ਸਿਰਫ਼ ਵਿੱਦਿਅਕ ਮਕਸਦ ਲਈ ਹੈ। ਕਾਨੂੰਨੀ ਸਲਾਹ ਲਈ ਵਕੀਲ ਨਾਲ ਸੰਪਰਕ ਕਰੋ।",
    'or': "ଏହି ସୂଚନା କେବଳ ଶିକ୍ଷଣୀୟ ଉଦ୍ଦେଶ୍ୟରେ ପ୍ରଦାନ କରାଯାଇଛି। ଆଇନଗତ ପରାମର୍ଶ ପାଇଁ ଓକିଲଙ୍କ ସହିତ ଯୋଗାଯୋଗ କରନ୍ତୁ।",
    'hinglish': "Yeh information sirf educational purpose ke liye hai aur legal advice nahi hai. Kisi specific matter ke liye qualified advocate se consult karein.",
    'tanglish': "Indha information educational purpose ku mattum dhaan. Specific case ku qualified advocate kitta legal advice vaangavum."
}

def format_structured_legal_analysis(
    scenario: str,
    statutory_provision: str,
    overview: str,
    elements_table: List[Tuple[str, str, str]],
    nature: str,
    punishment: str,
    overlaps: str,
    risk: str,
    solution: str,
    steps: List[str],
    conclusion: str,
    lang: str = 'en'
) -> str:
    """Formats the comprehensive 4-pillar legal response into clean markdown bullets and tables without symbols."""
    h = SECTION_HEADINGS.get(lang, SECTION_HEADINGS['en'])
    disclaimer = DISCLAIMERS.get(lang, DISCLAIMERS['en'])

    rows = []
    for elem, present, expl in elements_table:
        elem_clean = re.sub(r'[*_]', '', elem).strip()
        rows.append(f"| **{elem_clean}** | {present} | {expl} |")
    
    table_str = f"| {h['elements_col']} | {h['present_col']} | {h['expl_col']} |\n| :--- | :--- | :--- |\n" + "\n".join(rows)

    nature_lines = []
    for line in nature.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        line_clean = re.sub(r'^[•\-\*]\s*', '', line).strip()
        nature_lines.append(f"  - {line_clean}")
    nature_bullets = "\n".join(nature_lines) if nature_lines else "  - Prescribed under procedural code"

    steps_formatted = []
    for i, step in enumerate(steps):
        s_clean = re.sub(r'^(?:•|\-|\*|\d+\.)\s*(?:\*\*Step\s*\d+:?\*\*)?\s*', '', step).strip()
        steps_formatted.append(f"- **Step {i+1}:** {s_clean}")
    steps_str = "\n".join(steps_formatted)

    risk_clean = re.sub(r'[🔴🟡🟢]', '', risk).strip()

    sol_lines = []
    for line in solution.strip().split("\n"):
        line = line.strip()
        if line:
            line_clean = re.sub(r'^[•▪▫‣]\s*', '- ', line)
            sol_lines.append(line_clean)
    solution_str = "\n".join(sol_lines)

    out = f"""### {h['scenario']}
{scenario.strip()}

### {h['sections']}
- **Primary Statutory Provision:** {statutory_provision.strip()}
- **Legal Overview & Interpretation:** {overview.strip()}

**Key Statutory Elements Breakdown:**

{table_str}

- **Nature of Offence / Classification:**
{nature_bullets}
- **Prescribed Punishment & Penalties:** {punishment.strip()}
- **Overlapping / Related Provisions:** {overlaps.strip()}
- **Legal Risk Assessment:** {risk_clean}

### {h['solution']}
{solution_str}

### {h['steps']}
{steps_str}

### {h['conclusion']}
{conclusion.strip()}

---
*Disclaimer: {disclaimer}*"""
    return clean_symbols_and_format_markdown(out)

# ---------------------------------------------------------------------------
# Comprehensive 110-Section Statutory Map (IPC to Current BNS provisions)
# ---------------------------------------------------------------------------

IPC_TO_BNS_MAP = {
    "34": {"bns": "Section 3(5)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "107": {"bns": "Section 45", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "109": {"bns": "Section 47", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "120B": {"bns": "Section 61(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "121": {"bns": "Section 147", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "124A": {"bns": "Section 152", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "141": {"bns": "Section 189(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "143": {"bns": "Section 189(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "146": {"bns": "Section 191(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "147": {"bns": "Section 191(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "148": {"bns": "Section 191(3)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "149": {"bns": "Section 190", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "153A": {"bns": "Section 196", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "160": {"bns": "Section 194(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "166": {"bns": "Section 198", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "167": {"bns": "Section 199", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "174": {"bns": "Section 208", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "177": {"bns": "Section 212", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "182": {"bns": "Section 217", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "186": {"bns": "Section 221", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "188": {"bns": "Section 223", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "191": {"bns": "Section 227", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "193": {"bns": "Section 229", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "201": {"bns": "Section 238", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "211": {"bns": "Section 248", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "212": {"bns": "Section 249", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "217": {"bns": "Section 254", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "228A": {"bns": "Section 73", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "230": {"bns": "Section 178", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "231": {"bns": "Section 179", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "255": {"bns": "Section 183", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "268": {"bns": "Section 270", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "269": {"bns": "Section 271", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "279": {"bns": "Section 281", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "294": {"bns": "Section 296", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "295": {"bns": "Section 298", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "295A": {"bns": "Section 299", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "296": {"bns": "Section 300", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "297": {"bns": "Section 301", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "298": {"bns": "Section 302", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "302": {"bns": "Section 103(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "304": {"bns": "Section 105", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "304A": {"bns": "Section 106(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "304B": {"bns": "Section 80", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "307": {"bns": "Section 109", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "312": {"bns": "Section 88", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "313": {"bns": "Section 89", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "319": {"bns": "Section 114", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "320": {"bns": "Section 116", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "323": {"bns": "Section 115(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "324": {"bns": "Section 118(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "325": {"bns": "Section 117(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "326": {"bns": "Section 118(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "330": {"bns": "Section 120", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "332": {"bns": "Section 121(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "339": {"bns": "Section 126(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "340": {"bns": "Section 127(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "341": {"bns": "Section 126(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "342": {"bns": "Section 127(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "351": {"bns": "Section 130", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "352": {"bns": "Section 131", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "353": {"bns": "Section 132", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "354": {"bns": "Section 74", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "354A": {"bns": "Section 75", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "354C": {"bns": "Section 77", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "354D": {"bns": "Section 78", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "359": {"bns": "Section 137(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "363": {"bns": "Section 137(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "375": {"bns": "Section 63", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "376": {"bns": "Section 64", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "378": {"bns": "Section 303(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "379": {"bns": "Section 303(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "380": {"bns": "Section 305", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "383": {"bns": "Section 308(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "384": {"bns": "Section 308(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "388": {"bns": "Section 308(6)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "390": {"bns": "Section 309(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "392": {"bns": "Section 309(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "395": {"bns": "Section 310(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "403": {"bns": "Section 314", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "405": {"bns": "Section 316(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "406": {"bns": "Section 316(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "415": {"bns": "Section 318(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "417": {"bns": "Section 318(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "420": {"bns": "Section 318(4)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "425": {"bns": "Section 324(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "426": {"bns": "Section 324(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "441": {"bns": "Section 329(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "447": {"bns": "Section 329(3)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "448": {"bns": "Section 329(4)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "463": {"bns": "Section 336(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "464": {"bns": "Section 335", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "465": {"bns": "Section 336(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "468": {"bns": "Section 336(3)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "471": {"bns": "Section 340(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "493": {"bns": "Section 81", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "494": {"bns": "Section 82", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "496": {"bns": "Section 83", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "498A": {"bns": "Section 85 & 86", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "499": {"bns": "Section 356(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "500": {"bns": "Section 356(2)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "501": {"bns": "Section 356(3)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "503": {"bns": "Section 351(1)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "504": {"bns": "Section 352", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "505": {"bns": "Section 353", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "506": {"bns": "Section 351(2) & 351(3)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "507": {"bns": "Section 351(4)", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "508": {"bns": "Section 354", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "509": {"bns": "Section 79", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"},
    "511": {"bns": "Section 62", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"}
}

def format_nature_bullets(nature_str: str) -> str:
    lines = [line.strip() for line in nature_str.split("\n") if line.strip()]
    formatted = []
    for line in lines:
        line_clean = re.sub(r'^[•\-\*]\s*', '', line).strip()
        l_lower = line_clean.lower()
        if ":" in line_clean:
            formatted.append(f"- {line_clean}")
        elif "non-cognizable" in l_lower or "cognizable" in l_lower:
            formatted.append(f"- **Cognizability:** {line_clean}")
        elif "non-bailable" in l_lower or "bailable" in l_lower:
            formatted.append(f"- **Bailability:** {line_clean}")
        elif "non-compoundable" in l_lower or "compoundable" in l_lower:
            formatted.append(f"- **Compoundability:** {line_clean}")
        elif "triable" in l_lower:
            triable_by = re.sub(r'(?i)^triable\s*by\s*', '', line_clean).strip()
            formatted.append(f"- **Triable By:** {triable_by if triable_by else line_clean}")
        elif "definition" in l_lower:
            formatted.append(f"- **Statutory Nature:** {line_clean}")
        else:
            formatted.append(f"- **Classification:** {line_clean}")
    return "\n".join(formatted) if formatted else "- **Classification:** As prescribed under procedural code"

def generate_act_database_analysis(sec_id: str, custom_scenario: str = "", lang: str = 'en') -> str:
    """Grounds legal response into exact bare act details from acts_database.json and overlap_rules.json."""
    clean_id = sec_id.upper().strip()
    sec_data = None
    for k, v in ACTS_DB.items():
        if k.upper() == clean_id:
            sec_data = v
            break
            
    if not sec_data:
        return ""
        
    bns_info = IPC_TO_BNS_MAP.get(clean_id, {"bns": "Applicable BNS Section", "act": "Bharatiya Nyaya Sanhita, 2023 (BNS)"})
    bns_sec = bns_info["bns"]
    bns_act = bns_info["act"]
    
    title = sec_data.get("title", "")
    legal_text = sec_data.get("legal_text", "")
    punishment = sec_data.get("punishment", "Prescribed by statute")
    nature_raw = sec_data.get("nature", "")
    nature_formatted = format_nature_bullets(nature_raw)
    explanation = sec_data.get("practical_explanation", "")
    example = sec_data.get("example", "")
    risk = sec_data.get("legal_risk_level", "Medium Risk")
    risk = re.sub(r'[🔴🟡🟢]', '', risk).strip()
    conclusion_text = sec_data.get("conclusion", f"Governed under statutory standards of {title}.")
    
    # Overlaps from acts_database.json and overlap_rules.json
    overlap_items = []
    overlaps = sec_data.get("overlaps", [])
    if isinstance(overlaps, list):
        for o in overlaps:
            if isinstance(o, dict):
                o_sec = o.get("section", "")
                o_desc = o.get("description", "")
                overlap_items.append(f"Section {o_sec} ({o_desc})")
            else:
                overlap_items.append(str(o))
    
    if clean_id in OVERLAP_DB:
        for item in OVERLAP_DB[clean_id]:
            overlap_items.append(f"Section {item.get('section', '')} ({item.get('description', '')})")
            
    overlap_str = "; ".join(overlap_items) if overlap_items else "Relevant procedural provisions under BNSS and BSA 2023"
    
    # Elements table
    elements_table = [
        ("Prohibited Act / Conduct (Actus Reus)", "Yes", legal_text if len(legal_text) < 160 else legal_text[:157] + "..."),
        ("Intent / Mental Element (Mens Rea)", "Yes", f"Dishonest, fraudulent, knowing, or rash mental state required for {title.lower()}."),
        ("Absence of Lawful Consent / Justification", "Yes", "The act is committed without lawful authority, consent, or legal justification.")
    ]
    
    # Actionable steps
    raw_steps = sec_data.get("next_steps", [])
    steps = [
        "Preserve all documentary evidence, digital records, witness contacts, and timestamps under Section 63 BSA.",
    ]
    if isinstance(raw_steps, list):
        for s in raw_steps:
            steps.append(s)
    steps.append("Consult an experienced advocate to file formal representation or defense before the jurisdictional court.")
    
    # Scenario
    scenario_text = custom_scenario or (
        f"The factual inquiry concerns the legal standards, statutory ingredients, and penal provisions regarding **{title}**. "
        f"For instance, {example}." if example else f"The factual inquiry concerns the legal standards regarding {title}."
    )
    
    # Solutions
    is_cognizable = "cognizable" in nature_raw.lower() and "non-cognizable" not in nature_raw.lower()
    if is_cognizable:
        solution = (
            f"1. **Cognizable FIR Registration:** Lodge a written FIR at the jurisdictional Police Station under **{bns_sec} of BNS** (Former Section {clean_id} IPC).\n"
            f"2. **Evidence Presentation & Bail Safeguards:** Submit authenticated digital/physical evidence under Section 63 BSA; pursue regular/anticipatory bail under Section 480/482 BNSS.\n"
            f"3. **Judicial Remedy / Restitution:** If police fail to act, file a representation to the SP under Section 173(3) BNSS or private complaint under Section 175(3) BNSS."
        )
    else:
        solution = (
            f"1. **NCR / Private Complaint:** File a Non-Cognizable Report (NCR) or private complaint before the Judicial Magistrate under Section 223 BNSS (Former Section 200 CrPC).\n"
            f"2. **Compromise / Compounding:** Where compoundable under Section 359 BNSS, seek court-supervised settlement or mediation.\n"
            f"3. **Civil / Injunction Remedy:** File appropriate civil suit for damages or injunction before the Civil Court."
        )
        
    return format_structured_legal_analysis(
        scenario=scenario_text,
        statutory_provision=f"**{bns_act} - {bns_sec}** (*Former Indian Penal Code, 1860 provision Section {clean_id}*) — *{title}*",
        overview=explanation or legal_text,
        elements_table=elements_table,
        nature=nature_formatted,
        punishment=punishment,
        overlaps=overlap_str,
        risk=risk,
        solution=solution,
        steps=steps,
        conclusion=f"{conclusion_text} The matter is governed by statutory standards under {bns_sec} of BNS (formerly Section {clean_id} IPC). Compliance with procedural mandates and timely legal representation is essential.",
        lang=lang
    )

def has_keywords(text: str, keywords: List[str]) -> bool:
    """Checks if any keyword exists in text, supporting both multi-word phrases and individual stems."""
    t = text.lower()
    for kw in keywords:
        kw_l = kw.lower()
        if kw_l in t:
            return True
    return False

def analyze_legal_scenario(query: str, retrieved_sections: List[Dict[str, Any]], lang: str = 'en') -> str:
    """
    Fact-first legal reasoning engine implementing:
    SCENARIO → APPLICABLE SECTIONS → LEGAL SOLUTION → ACTIONABLE STEPS → CONCLUSION
    """
    q_lower = query.lower()

    # 1. High-Priority Fact-First Scenarios

    # Scenario: Threatening a Witness / Intimidation to influence testimony
    if has_keywords(q_lower, ["testify", "witness", "testimony", "court witness", "गवाह", "சாட்சி", "సాక్షి"]) and has_keywords(q_lower, ["threat", "threaten", "threatening", "threatened", "harm", "kill", "injure", "warn", "धमकी", "மிரட்டல்", "பெதி"]):
        return format_structured_legal_analysis(
            scenario="The scenario involves a prospective or subpoenaed witness who is receiving coercive threats of physical harm, death, or property damage aimed at deterring them from giving truthful testimony before the police or a court of law.",
            statutory_provision="**Bharatiya Nyaya Sanhita, 2023 - Section 232** (Threatening any person to give false evidence) & **Section 351** (Criminal Intimidation) [*Former IPC provisions Section 195A & Section 503/506*]",
            overview="Threatening a witness to influence, deter, or alter their testimony directly violates criminal provisions safeguarding the administration of justice. Under Section 232 BNS (Former IPC 195A), intentionally putting any person in fear of injury to prevent or influence testimony is a severe cognizable offence.",
            elements_table=[
                ("Threat of injury to person/property", "Yes", "A direct threat to cause serious harm or injury was communicated."),
                ("Intent to influence testimony", "Yes", "The threat was specifically designed to prevent the witness from testifying or compel false statements."),
                ("Target is a witness / connected person", "Yes", "The threat was directed at a person expected to provide evidence in a legal proceeding.")
            ],
            nature="- **Cognizability:** Cognizable (Section 232 BNS / 195A IPC)\n- **Bailability:** Non-bailable\n- **Compoundability:** Non-compoundable\n- **Triable By:** Court of Session",
            punishment="Imprisonment of either description for a term which may extend to 7 years, or with fine, or with both (and up to life imprisonment if the false evidence leads to conviction of an innocent person).",
            overlaps="Section 351(3) BNS (Criminal intimidation with threat to cause death/grievous hurt), Section 35(1) BNSS (Arrest safeguards), Witness Protection Scheme 2018.",
            risk="High Risk",
            solution="1. **Immediate Witness Protection:** Apply to the Competent Authority (District Standing Committee chaired by District Judge) under the **Witness Protection Scheme, 2018** for armed escort, secure relocation, or unlisted identity.\n2. **Cognizable FIR Registration:** Lodge an urgent FIR under Section 232 BNS & Section 351(3) BNS against the intimidator.\n3. **Inform Trial Judge:** File an interlocutory application before the Trial Court apprising the judge of witness intimidation, leading to cancellation of the accused's bail.",
            steps=[
                "Safely preserve all proof of threats: call recordings, text messages, voicemails, emails, timestamps, and witness statements under Section 63 BSA.",
                "Immediately file an urgent complaint under Section 232 BNS at the local Police Station and inform the Trial Court.",
                "Submit an application before the Competent Authority under the **Witness Protection Scheme, 2018** for police protection.",
                "Seek cancellation of the accused's bail under Section 480(5) BNSS for tampering with witnesses."
            ],
            conclusion="Threatening a witness is an offence against public justice under Section 232 BNS (Former 195A IPC) carrying up to 7 years imprisonment, entitling the witness to immediate court protection.",
            lang=lang
        )

    # Scenario: Theft / Stolen Property from Room / House / Possession
    if has_keywords(q_lower, ["stole", "steal", "stolen", "stealing", "theft", "thief", "robbed", "mugged", "pickpocket", "चोरी", "திருட்டு", "దొంగతనం"]):
        in_dwelling = has_keywords(q_lower, ["room", "house", "home", "building", "flat", "apartment", "hotel", "dwelling", "कमरा", "घर", "வீடு", "ఇల్లు"])
        sec_num = "380" if in_dwelling else "378"
        bns_num = "Section 305" if in_dwelling else "Section 303(2)"
        title_str = "Theft in dwelling house, building or tent" if in_dwelling else "Theft and punishment for theft"
        return format_structured_legal_analysis(
            scenario="The victim's movable property (such as wallet, phone, money, or valuables) was intentionally and dishonestly taken out of their lawful possession or residence without consent.",
            statutory_provision=f"**Bharatiya Nyaya Sanhita, 2023 - {bns_num}** [*Former IPC Section {sec_num}*] — *{title_str}*",
            overview=f"Under {bns_num} of BNS (formerly Section {sec_num} IPC), taking movable property dishonestly from any person or dwelling without consent is a serious criminal offence.",
            elements_table=[
                ("Movable property involved", "Yes", "Physical property (phone, wallet, cash) capable of being moved."),
                ("Taken out of lawful possession without consent", "Yes", "The offender removed the property without permission."),
                ("Dishonest intention (Mens Rea)", "Yes", "Intent to cause wrongful gain to offender and wrongful loss to owner.")
            ],
            nature="- **Cognizability:** Cognizable (Police can register FIR and investigate immediately)\n- **Bailability:** Non-bailable\n- **Compoundability:** Compoundable with permission of Court\n- **Triable By:** Any Magistrate",
            punishment="Imprisonment for a term which may extend to 7 years and fine (for dwelling house theft under Section 305 BNS / 380 IPC) or up to 3 years (under Section 303(2) BNS / 379 IPC).",
            overlaps="Section 303(1) BNS (Theft definition), Section 329(4) BNS (House-trespass), Section 317 BNS (Receiving stolen property).",
            risk="High Risk",
            solution="1. **Police FIR Registration:** Lodge an immediate written FIR under Section 305/303 BNS at the local Police Station.\n2. **IMEI Tracking & Asset Trace:** Provide device IMEI numbers, serial numbers, and purchase invoices to the investigating officer for CEIR portal blocking.\n3. **Magistrate Superdari Petition:** Once the stolen property is recovered by police, file an application under Section 503 BNSS (Former 451 CrPC) for interim custody and return of the property.",
            steps=[
                "Block stolen SIM cards and register stolen devices on the Central Equipment Identity Register (**ceir.gov.in**).",
                "Visit the jurisdictional Police Station and file an FIR under Section 305 / 303(2) BNS with purchase bills and IMEI numbers.",
                "Preserve CCTV recordings, location history, and witness contact information under Section 63 BSA.",
                "File an application under Section 503 BNSS before the Magistrate to obtain return of recovered items."
            ],
            conclusion=f"Theft of personal property is a cognizable offence under {bns_num} of BNS (Former {sec_num} IPC) carrying up to 7 years imprisonment and immediate police investigation.",
            lang=lang
        )

    # Scenario: Extortion / Blackmail
    if has_keywords(q_lower, ["blackmail", "blackmailing", "extortion", "extort", "ransom", "protection money", "ब्लैकमेल"]):
        return format_structured_legal_analysis(
            scenario="The victim is being coerced and blackmailed with threats of physical harm, exposure of sensitive photos/data, or false accusations unless a demanded sum of money or property is delivered.",
            statutory_provision="**Bharatiya Nyaya Sanhita, 2023 - Section 308(2) & Section 308(1)** [*Former IPC Section 383 & 384*] — *Extortion and punishment for extortion*",
            overview="Intentionally putting any person in fear of injury to their body, reputation, or property to dishonestly induce payment of money or valuable security constitutes extortion under Section 308 BNS (Former IPC 384).",
            elements_table=[
                ("Putting person in fear of injury", "Yes", "Threat of exposure, physical harm, or reputational damage was communicated."),
                ("Dishonest inducement to deliver money", "Yes", "The perpetrator coerced payment of money under duress."),
                ("Absence of lawful authority", "Yes", "The demand is completely illegal and without legal justification.")
            ],
            nature="- **Cognizability:** Cognizable\n- **Bailability:** Non-bailable\n- **Compoundability:** Non-compoundable\n- **Triable By:** Any Magistrate",
            punishment="Imprisonment of either description for a term which may extend to 3 years, or with fine, or with both (and up to 10 years or life if aggravated under Section 308(4)-(7) BNS).",
            overlaps="Section 351 BNS (Criminal Intimidation), Section 66E/67A IT Act (Cyber extortion/privacy violation).",
            risk="High Risk",
            solution="1. **Police FIR & Cyber Police Report:** Lodge an urgent FIR under Section 308(2) BNS and Section 66E IT Act.\n2. **Bank / Digital Trace:** Direct police to trace the beneficiary bank accounts, UPI handles, or phone numbers used by the blackmailer.\n3. **Restraining & Protective Orders:** Seek police protection if immediate threat to life exists.",
            steps=[
                "Do NOT pay any ransom or delete conversation records.",
                "Capture timestamped screenshots, audio recordings, and payment links under Section 63 BSA.",
                "File an FIR under Section 308(2) BNS at the local Police Station or Cyber Crime Police Station.",
                "If blackmailed online with photos, register on **cybercrime.gov.in** and request takedown."
            ],
            conclusion="Extortion and blackmail are cognizable, non-bailable offences under Section 308(2) BNS (Former 384 IPC), giving victims rights to immediate police action and perpetrator arrest.",
            lang=lang
        )

    # Scenario: Cyber Financial Fraud / Telegram Task Scam / OTP Theft
    if has_keywords(q_lower, ["telegram", "otp", "phishing", "cyber", "scam", "cheated online", "fake job", "hacked", "धोखाधड़ी", "மோசடி", "మోసం"]):
        return format_structured_legal_analysis(
            scenario="The victim was approached online through social media, Telegram, WhatsApp, or phishing portals with fraudulent job/investment tasks or deceived into revealing OTP/banking credentials, causing unauthorized fund debits.",
            statutory_provision="**Information Technology Act, 2000 - Section 66C & 66D** and **Bharatiya Nyaya Sanhita, 2023 - Section 318(4)** [*Former IPC Section 420*]",
            overview="Deceiving a person electronically through fake tasks, cloned portals, or identity concealment to induce money transfer is punishable under both specialized cyber enactments and substantive penal law.",
            elements_table=[
                ("Use of computer resource / communication device", "Yes", "The entire scam communication and fund transfer occurred over digital channels."),
                ("Cheating by personation / fake identity", "Yes", "Scammers operated using spoofed phone numbers, fake corporate names, or mule accounts."),
                ("Dishonest inducement & financial loss", "Yes", "Victim was dishonestly induced to transfer money based on false promises.")
            ],
            nature="- **Cognizability:** Cognizable (FIR can be registered immediately)\n- **Bailability:** Non-bailable (Section 318(4) BNS / 420 IPC) / Bailable (Section 66D IT Act)\n- **Compoundability:** Compoundable with permission of court / victim consent\n- **Triable By:** Magistrate of the first class",
            punishment="Imprisonment up to 3 years and fine up to ₹1,00,000 under Section 66D IT Act; Imprisonment up to 7 years and fine under Section 318(4) BNS.",
            overlaps="Section 316 BNS (Criminal Breach of Trust), Section 336 BNS (Forgery for purpose of cheating), Section 63 BSA (Admissibility of electronic records).",
            risk="High Risk",
            solution="1. **Golden Hour Account Freeze:** Report immediately on the National Cybercrime Reporting Portal / 1930 Helpline to place a real-time debit freeze on the beneficiary bank account.\n2. **Bank Fraud Dispute & Zero Liability:** Submit an immediate fraud dispute letter to the victim's bank within 3 days under RBI Zero-Liability Guidelines (RBI/2017-18/15).\n3. **Court Release of Frozen Money:** File an application under Section 503 BNSS (Former 451/457 CrPC) before the Magistrate to release the frozen funds back into the victim's bank account.",
            steps=[
                "Immediately dial the National Cybercrime Helpline **1930** to freeze the fraudulent transaction in the beneficiary bank account.",
                "Register a formal cyber fraud complaint on **cybercrime.gov.in** within 24 hours.",
                "Visit your home bank branch, report unauthorized fraud, and submit a written dispute with the cyber complaint acknowledgement.",
                "Compile all screenshots, payment UTR numbers, account numbers, and chat logs as electronic evidence under Section 63 BSA."
            ],
            conclusion="Online financial fraud combines statutory offences under Section 66D of the IT Act and Section 318(4) of BNS (Former 420 IPC). Rapid reporting within the golden hour is critical to recovering funds.",
            lang=lang
        )

    # Scenario: Landlord-Tenant Security Deposit & Eviction Disputes
    if has_keywords(q_lower, ["tenant", "landlord", "rent", "security deposit", "eviction", "lease", "मकान मालिक", "किराया", "வாடகை", "அட்வான்ஸ்", "అద్దె"]):
        return format_structured_legal_analysis(
            scenario="A tenant who has lawfully surrendered possession of rented residential/commercial premises is facing arbitrary retention of their security deposit by the landlord, or an illegal threat of eviction/amenity disconnection without due legal process.",
            statutory_provision="**Model Tenancy Act, State Rent Control Acts**, and **Transfer of Property Act, 1882 (Section 106 & 108)**",
            overview="Tenancy relationships are governed by statutory rent control frameworks and contract law. A landlord is legally required to refund the security deposit upon peaceful vacation of premises, deducting only legitimate, documented repairs. Forceful eviction without court order or cutting essential amenities is prohibited.",
            elements_table=[
                ("Valid tenancy agreement / relationship", "Yes", "Tenancy existed under written agreement or established payment records."),
                ("Peaceful vacation & key handover", "Yes", "Tenant surrendered key possession and requested refund."),
                ("Unlawful financial retention / deficiency", "Yes", "Landlord refused refund without verifiable contractual justification.")
            ],
            nature="- **Legal Nature:** Civil Dispute / Statutory Tenancy Dispute\n- **Forum:** Rent Court / Rent Tribunal / District Consumer Commission / Civil Court",
            punishment="Refund of full security deposit with statutory interest (typically 6% to 9% p.a.), compensation for mental agony, and litigation costs.",
            overlaps="Consumer Protection Act 2019 (Deficiency in housing service where applicable), Indian Contract Act 1872 Section 73 (Damages for breach), Specific Relief Act 1963.",
            risk="Medium Risk",
            solution="1. **Statutory 15-Day Demand Notice:** Serve a formal Legal Demand Notice via Registered Post AD and Email giving 15 days to return the full deposit with 18% interest.\n2. **Rent Tribunal Petition:** File an application before the Rent Authority / Rent Tribunal under the State Tenancy Act for summary recovery of deposit.\n3. **Consumer Commission Complaint:** If renting from a property management firm or commercial entity, file a complaint for Deficiency of Service before the District Consumer Commission (DCDRC).",
            steps=[
                "Review the signed Rental Agreement and gather all rent bank transfer receipts, move-out inspection handover photos, and emails.",
                "Issue a formal statutory Demand Notice via Registered Post and Email granting 15 days to refund the deposit.",
                "If unresolved, file an application before the local **Rent Authority / Rent Tribunal** or a complaint before the **District Consumer Commission (DCDRC)**.",
                "If landlord cuts electricity/water, file an urgent application before the Rent Authority for immediate restoration."
            ],
            conclusion="The landlord's refusal to return the security deposit without valid justification amounts to a breach of tenancy obligations, entitling the tenant to recover the principal sum with interest and costs.",
            lang=lang
        )

    # Scenario: Land Encroachment & Boundary Trespass
    if has_keywords(q_lower, ["encroach", "encroached", "encroachment", "boundary", "patta", "trespass", "plot", "अतिक्रमण", "ஆக்கிரமிப்பு", "భూమి"]):
        return format_structured_legal_analysis(
            scenario="The dispute involves an unauthorized third party or neighbor who has entered upon private titled land, altered boundary markers, erected unlawful structures, or attempted illegal physical encroachment over immovable property.",
            statutory_provision="**Bharatiya Nyaya Sanhita, 2023 - Section 329** (Criminal Trespass) & **Specific Relief Act, 1963 - Section 6 & 38** [*Former IPC Section 441 & 447*]",
            overview="Encroaching upon private land creates dual liabilities: criminal liability for Criminal Trespass where entry is accompanied by intent to commit an offence or intimidate, and civil liability for recovery of possession and Permanent Injunction.",
            elements_table=[
                ("Lawful possession / ownership by complainant", "Yes", "Title is supported by registered Sale Deed, Patta, and revenue sketch."),
                ("Unlawful entry & encroachment", "Yes", "Opposite party entered without consent and altered physical boundary."),
                ("Intent to intimidate or usurp possession", "Yes", "Conduct exhibits intent to unlawfully occupy or alter the land.")
            ],
            nature="- **Cognizability:** Cognizable (Section 329 BNS / 447 IPC)\n- **Bailability:** Bailable\n- **Compoundability:** Compoundable by lawful possessor\n- **Triable By:** Any Magistrate / Civil Court",
            punishment="Imprisonment up to 3 months, or fine up to ₹5,000, or both; Civil order for demolition of illegal structures and permanent restraining injunction.",
            overlaps="State Land Revenue Code (Demarcation by Tahsildar), Code of Civil Procedure 1908 (Order 39 Rules 1 & 2 for Temporary Injunction).",
            risk="High Risk",
            solution="1. **Demarcation & Revenue Survey:** File an application before the Tahsildar / Taluk Surveyor to conduct an official boundary measurement with FMB sketch.\n2. **Civil Injunction & Stay Order:** File a Civil Suit for Permanent Injunction under Section 38 Specific Relief Act with an interim stay application under Order 39 Rules 1 & 2 CPC.\n3. **Police Complaint for Trespass:** Lodge a written complaint under Section 329 BNS to prevent breach of peace and illegal fencing.",
            steps=[
                "Apply for an official boundary survey and demarcation before the local Tahsildar / Taluk Surveyor with Patta, Sale Deed, and FMB sketch.",
                "Lodge a written police complaint for Criminal Trespass (Section 329 BNS) if intimidation or physical obstruction occurs.",
                "File a Civil Suit for **Permanent Injunction** and recovery of possession with an interim stay application in the jurisdictional Civil Court.",
                "Obtain a certified copy of the survey report and revenue sketch as primary evidence."
            ],
            conclusion="Land encroachment violates both property rights under the Specific Relief Act and criminal provisions against trespass under Section 329 BNS (Former 447 IPC).",
            lang=lang
        )

    # Scenario: Cheque Bounce
    if has_keywords(q_lower, ["cheque", "check", "bounce", "bounced", "dishonour", "dishonored", "138", "चेक बाउंस", "காசோலை"]):
        return format_structured_legal_analysis(
            scenario="A cheque issued by a debtor towards the discharge of a legally enforceable debt, loan, or commercial liability was returned unpaid by the bank with a dishonour memo citing 'Funds Insufficient' or 'Account Closed'.",
            statutory_provision="**Negotiable Instruments Act, 1881 - Section 138**",
            overview="Section 138 of the NI Act creates criminal liability when a cheque issued for a legally enforceable debt is returned unpaid by the bank due to insufficient funds or exceeded arrangements.",
            elements_table=[
                ("Cheque drawn for legally enforceable debt", "Yes", "Cheque was issued towards contractual, commercial, or loan obligations."),
                ("Dishonour by bank", "Yes", "Bank issued official Return Memo citing funds insufficient or account closed."),
                ("Timely Statutory Notice", "Yes", "Legal notice demanding payment must be served within 30 days of receiving bank memo.")
            ],
            nature="- **Cognizability:** Non-cognizable\n- **Bailability:** Bailable\n- **Compoundability:** Compoundable (Section 147 NI Act)\n- **Triable By:** Judicial Magistrate of the first class / Metropolitan Magistrate",
            punishment="Imprisonment for a term which may extend to 2 years, or with fine which may extend to twice the amount of the cheque, or with both.",
            overlaps="Section 141 NI Act (Offences by companies and directors), Section 318(4) BNS (Former IPC 420 for fraudulent intent), Section 143A NI Act (Interim compensation up to 20%).",
            risk="High Risk",
            solution="1. **Statutory 30-Day Legal Notice:** Serve a formal Legal Demand Notice within 30 days of receiving the bank memo granting 15 days to clear the payment.\n2. **Section 138 Criminal Complaint:** File a complaint before the Judicial Magistrate within 30 days of notice expiry to recover up to twice the cheque amount.\n3. **Interim Compensation Application:** Move an application under Section 143A NI Act to direct the drawer to pay 20% interim compensation during the pendency of the trial.",
            steps=[
                "Obtain and safely preserve the original **Cheque Return Memo** and dishonoured cheque from the bank.",
                "Issue a statutory **Legal Demand Notice** to the drawer within **30 days** of receiving the return memo, granting **15 days** to pay.",
                "If payment is not made within 15 days, file a Criminal Complaint under Section 138 NI Act within **30 days** before the jurisdictional Magistrate.",
                "Apply for 20% interim compensation under Section 143A NI Act upon plea recording."
            ],
            conclusion="A dishonoured cheque triggers strict statutory criminal liability under Section 138 NI Act, provided the mandatory 30-day notice and filing timelines are strictly maintained.",
            lang=lang
        )

    # Scenario: Wrongful Employment Termination & Unpaid Salary
    if has_keywords(q_lower, ["salary", "unpaid salary", "withheld salary", "fired", "terminated", "termination", "severance", "unpaid wage", "unpaid wages", "layoff", "laid off", "பணிநீக்கம்", "வேலை சம்பளம்", "வேலை", "वेतन", "नौकरी से निकाला", "नौकरी"]):
        return format_structured_legal_analysis(
            scenario="An employee was abruptly terminated without statutory notice, severance compensation, or is facing unlawful withholding of earned wages and full-and-final settlement by the employer.",
            statutory_provision="**Industrial Disputes Act, 1947 (Section 25F)**, **Payment of Wages Act, 1936**, and **State Shops & Commercial Establishments Act**",
            overview="Indian labor laws mandate that termination of employment must comply with statutory notice periods (or salary in lieu thereof), retrenchment compensation (15 days' average pay per year of service under Sec 25F IDA), and timely disbursement of full-and-final dues.",
            elements_table=[
                ("Employer-Employee Relationship", "Yes", "Employment established by offer letter, payslips, and bank credits."),
                ("Unlawful termination / wage default", "Yes", "Terminated without statutory notice or earned salary withheld."),
                ("Absence of proven misconduct enquiry", "Yes", "No domestic enquiry or opportunity of hearing provided prior to dismissal.")
            ],
            nature="- **Forum:** Labour Court / Conciliation Officer / Authority under Payment of Wages Act / Civil Court\n- **Nature:** Labor Grievance & Contractual Breach",
            punishment="Reinstatement with full back wages, payment of withheld salary with statutory interest, and penalty on employer.",
            overlaps="Payment of Gratuity Act 1972 (for >5 years service), Employees' Provident Funds Act 1952.",
            risk="Medium Risk",
            solution="1. **Statutory Demand Notice:** Issue a formal Legal Notice demanding release of unpaid wages, notice pay, and gratuity within 15 days.\n2. **Labour Commissioner Conciliation:** File a dispute application before the Assistant Labour Commissioner (ALC) for conciliation.\n3. **Payment of Wages Claim:** File a claim petition before the Authority under Section 15 of the Payment of Wages Act.",
            steps=[
                "Gather employment contract, appointment letter, payslips, bank statements, resignation/termination emails, and timesheets.",
                "Issue a formal Legal Notice drafted by an employment advocate giving 15 days to settle full-and-final dues.",
                "File a petition before the local Labour Officer / Conciliation Officer under the Industrial Disputes Act.",
                "If an IT/Corporate professional, file a summary recovery suit under Order 37 CPC in the jurisdictional Civil Court."
            ],
            conclusion="Employers cannot arbitrarily withhold earned wages or terminate employees without statutory notice and severance compensation mandated by labor statutes.",
            lang=lang
        )

    # Scenario: Motor Vehicle Accident & MACT Compensation Claims
    if has_keywords(q_lower, ["accident", "hit and run", "vehicle hit", "car hit", "car accident", "bike accident", "motorcycle", "speeding car", "rash driving", "mact", "motor vehicle", "hospital bills", "சாலை விபத்து", "दुर्घटना", "crash", "collision"]):
        return format_structured_legal_analysis(
            scenario="A victim sustained bodily injuries, disability, or death resulting from a road traffic accident caused by rash and negligent driving of a motor vehicle.",
            statutory_provision="**Motor Vehicles Act, 1988 (Amended 2019) - Section 166 & Section 161** and **Bharatiya Nyaya Sanhita, 2023 - Section 281 & Section 125** [*Former IPC Section 279 & 337/338*]",
            overview="Victims of motor accidents are entitled to statutory compensation from the vehicle's insurance company under Section 166 of the MV Act before the Motor Accident Claims Tribunal (MACT). Rash driving also triggers penal liability under Section 281 BNS.",
            elements_table=[
                ("Occurrence of road traffic accident", "Yes", "Accident occurred involving a registered motor vehicle."),
                ("Rash / negligent driving", "Yes", "Driver operated vehicle without due care, violating traffic regulations."),
                ("Causal injury / damage / death", "Yes", "Direct physical loss, medical expenditure, or loss of dependency caused.")
            ],
            nature="- **Forum:** Motor Accident Claims Tribunal (MACT) / Police Station\n- **Limitation Period:** 6 Months from the date of the accident (Section 166(3) MV Act)",
            punishment="Penal: Imprisonment up to 6 months to 2 years under BNS 281/125. Civil/MACT: Financial compensation covering medical costs, lost income, pain & suffering, and permanent disability.",
            overlaps="General Insurance Solatium Fund for Hit-and-Run accidents (₹2,00,000 for death, ₹50,000 for grievous hurt under Section 161 MV Act).",
            risk="High Risk",
            solution="1. **Accident Information Report (AIR/DAR):** Ensure police submit the Detailed Accident Report (DAR) to the Claims Tribunal within 90 days.\n2. **MACT Claim Petition:** File a Claim Petition under Section 166 MV Act before the MACT for complete compensation from the insurer.\n3. **Interim Medical Relief:** Claim interim no-fault compensation under Section 164 MV Act (₹5,00,000 for death, ₹2,50,000 for grievous hurt).",
            steps=[
                "Obtain copies of the FIR, Site Mahazar/Inspection Report, Motor Vehicle Inspector (MVI) Report, and Insurance Policy.",
                "Preserve all hospital discharge summaries, medical bills, pharmacy receipts, and disability certificates.",
                "File a Claim Petition under Section 166 of the MV Act before the jurisdictional MACT within 6 months.",
                "Engage a specialized MACT advocate to represent before the Tribunal and examine medical witnesses."
            ],
            conclusion="Motor accident victims possess statutory rights to compensation under Section 166 MV Act, funded by the third-party insurer upon establishing rash and negligent driving.",
            lang=lang
        )

    # Scenario: Police Arrest Rights & FIR Procedures
    if has_keywords(q_lower, ["arrest", "warrant", "fir", "police station", "custody", "गिरफ्तारी", "கைது", "అరెస్ట్"]):
        return format_structured_legal_analysis(
            scenario="The scenario concerns an individual facing imminent police inquiry, summon to police station, threat of warrantless arrest, or refusal by police to register an FIR for a cognizable crime.",
            statutory_provision="**Bharatiya Nagarik Suraksha Sanhita, 2023 - Section 35 & Section 173** and **Constitution of India - Article 22(1)** [*Former CrPC Section 41 & Section 154*]",
            overview="Police can arrest without warrant only for **cognizable offences** under Section 35 BNSS (Former CrPC 41). For offences punishable up to 7 years, issuing a **Section 35(3) BNSS Notice of Appearance** (Former 41A CrPC) is mandatory before arrest under *Arnesh Kumar* guidelines. For cognizable offences, registration of an FIR is mandatory under Section 173 BNSS (*Lalita Kumari* mandate).",
            elements_table=[
                ("Classification of offence", "Yes", "Cognizable allows arrest without warrant; Non-cognizable requires Magistrate warrant."),
                ("Safeguards under DK Basu Guidelines", "Yes", "Right to know grounds of arrest, memo of arrest, medical checkup every 48 hours, and right to consult legal counsel."),
                ("Right to Bail", "Yes", "Bailable offences guarantee bail as a matter of right; Non-bailable requires judicial order under Section 480/482 BNSS.")
            ],
            nature="- **Legal Category:** Criminal Procedure & Constitutional Safeguards\n- **Governing Forum:** Judicial Magistrate / Sessions Court / High Court",
            punishment="Contempt of court and departmental disciplinary proceedings against police officers violating arrest safeguards under Supreme Court directives.",
            overlaps="Section 175(3) BNSS (Former CrPC 156(3) application to Magistrate on FIR refusal), Section 482 BNSS (Anticipatory bail).",
            risk="High Risk",
            solution="1. **Notice of Appearance under Section 35(3) BNSS:** Insist on written notice of appearance rather than warrantless arrest for offences punishable up to 7 years.\n2. **Anticipatory Bail Application:** File an urgent Anticipatory Bail application under Section 482 BNSS before the Sessions Court or High Court.\n3. **Magistrate Complaint on FIR Refusal:** If police refuse to register an FIR for a cognizable crime, file an application under Section 175(3) BNSS before the Magistrate.",
            steps=[
                "Demand to inspect the written Arrest Memo with date, time, and independent witness signature.",
                "Exercise constitutional right under Article 22(1) to contact family and engage an advocate immediately.",
                "If police refuse to register an FIR for a cognizable crime, submit a written complaint to the Superintendent of Police under Section 173(3) BNSS or approach the Magistrate under Section 175(3) BNSS.",
                "If custodial torture or unlawful detention occurs, file a Habeas Corpus petition under Article 226 before the High Court."
            ],
            conclusion="Police powers to arrest without warrant are strictly regulated by Section 35 BNSS and Supreme Court constitutional safeguards, requiring strict compliance with notice and arrest memos.",
            lang=lang
        )

    # Scenario: Consumer Protection, E-Commerce & Defective Goods/Services
    if has_keywords(q_lower, ["consumer", "defective", "refund", "ecommerce", "warranty", "seller", "amazon", "flipkart", "airline", "flight cancel", "ग्राहक", "வாடிக்கையாளர்", "நுகர்வோர்"]):
        return format_structured_legal_analysis(
            scenario="A consumer purchased goods or hired services that turned out to be defective, deficient, or misleadingly advertised, and the merchant/platform has refused replacement, refund, or repair within statutory liability periods.",
            statutory_provision="**Consumer Protection Act, 2019 - Section 2(7), Section 35 & Section 84-86** (Product Liability)",
            overview="The Consumer Protection Act 2019 safeguards consumer rights against unfair trade practices, misleading advertisements, and deficiency in services. It empowers consumers to claim full replacement, refund, compensation for mental agony, and punitive damages.",
            elements_table=[
                ("Status as a Consumer", "Yes", "Purchased goods or availed services for personal consideration rather than commercial resale."),
                ("Deficiency in service / defect in goods", "Yes", "The product failed to perform as warranted or service fell below statutory standards."),
                ("Unfair trade practice", "Yes", "The seller/platform refused legitimate refund or made deceptive quality claims.")
            ],
            nature="- **Forum:** District Consumer Disputes Redressal Commission (DCDRC) up to ₹50 Lakhs\n- **Limitation Period:** 2 Years from the date of cause of action\n- **Filing Mode:** Online via E-Daakhil (edaakhil.nic.in) or physical complaint",
            punishment="Order for full refund with 9% to 18% p.a. interest, product replacement, compensation for mental harassment, and litigation costs.",
            overlaps="Central Consumer Protection Authority (CCPA) guidelines on Dark Patterns (2023) and E-Commerce Rules (2020).",
            risk="Medium Risk",
            solution="1. **National Consumer Helpline Grievance:** Register a formal complaint on the **1915** helpline or **consumerhelpline.gov.in** for swift pre-litigation resolution.\n2. **Statutory Consumer Legal Notice:** Issue a 15-day formal Legal Notice to the merchant and manufacturer demanding immediate refund/replacement.\n3. **E-Daakhil Consumer Complaint:** File an electronic consumer petition before the District Consumer Commission claiming full reimbursement and compensation.",
            steps=[
                "Preserve tax invoice, warranty cards, delivery receipts, defect photos/videos, and customer support chat transcripts.",
                "Call the National Consumer Helpline at **1915** or lodge an online complaint on **consumerhelpline.gov.in**.",
                "Serve a formal Legal Notice to the registered corporate address giving 15 days to remedy the deficiency.",
                "File a consumer complaint on **edaakhil.nic.in** before the District Consumer Commission."
            ],
            conclusion="Consumers are protected under the Consumer Protection Act 2019, providing direct access to E-Daakhil for refunds, damages, and compensation.",
            lang=lang
        )

    # Scenario: Defamation (Civil & Criminal)
    if has_keywords(q_lower, ["defamation", "defame", "defamed", "defamatory", "slander", "libel", "false allegation", "false allegations", "abusive allegations", "ruin my reputation", "harm my reputation", "tarnish", "fake review", "मानहानि", "அவதூறு", "పరువు నష్టం"]):
        return format_structured_legal_analysis(
            scenario="False, unverified, and derogatory statements or online reviews were published or spoken against an individual or business with the malicious intention of harming their reputation, profession, or social standing.",
            statutory_provision="**Bharatiya Nyaya Sanhita, 2023 - Section 356** (Criminal Defamation) & **Law of Torts / Civil Law** [*Former IPC Section 499 & 500*]",
            overview="Defamation under Section 356 BNS involves making or publishing any imputation concerning any person intending to harm their reputation, without falling under statutory exceptions (e.g. truth for public good). Aggrieved parties can pursue criminal prosecution as well as civil damages.",
            elements_table=[
                ("Making or publishing imputation", "Yes", "Statements communicated orally, in writing, or published on social media/forums."),
                ("Reference to the complainant", "Yes", "The statements directly identify or refer to the aggrieved person or entity."),
                ("Intent to harm reputation", "Yes", "Calculated to lower the person's character, moral standing, or commercial credit.")
            ],
            nature="- **Cognizability:** Non-cognizable\n- **Bailability:** Bailable\n- **Compoundability:** Compoundable by the person defamed\n- **Triable By:** Court of Judicial Magistrate of the first class / Civil Court",
            punishment="Simple imprisonment for a term which may extend to 2 years, or with fine, or with both, or community service under Section 356(2) BNS.",
            overlaps="Section 67 IT Act (Publishing obscene/offensive material electronically), Civil Suit for Damages in Tort.",
            risk="Medium Risk",
            solution="1. **Cease and Desist Legal Notice:** Serve an immediate Cease & Desist Notice demanding unconditional public apology and removal of defamatory posts within 48 hours.\n2. **Private Criminal Complaint:** File a Criminal Complaint under Section 356 BNS before the Judicial Magistrate.\n3. **Civil Suit for Damages:** File a Civil Suit claiming monetary damages for loss of reputation and business goodwill.",
            steps=[
                "Take certified screenshots, video screen recordings, URL archives, and witness affidavits under Section 63 BSA.",
                "Have an advocate draft and serve a formal Cease & Desist Legal Notice demanding retraction and apology.",
                "If non-compliant, file a private complaint under Section 223 BNSS (Former 200 CrPC) before the Judicial Magistrate.",
                "File a civil suit in the District Court seeking permanent injunction against future defamatory statements."
            ],
            conclusion="Defamation triggers dual remedies under Section 356 BNS (Former 500 IPC) and civil claims for damages, provided statutory exceptions do not apply.",
            lang=lang
        )

    # 2. Direct Statutory Section lookup (e.g. Section 420 IPC, Section 302, 498A, धारा 420, பிரிவு 420, Section 378, 384, 468, etc.)
    sec_match = re.search(r'\b(?:section|sec|ipc|crpc|article|bns|bnss|bsa|dhara|pirivu|kalam)?\s*(\d+[a-z]*)\b', q_lower)
    extracted_id = sec_match.group(1).upper() if sec_match else ""
    
    # Check if section exists in our comprehensive 110-section database
    if extracted_id and extracted_id in ACTS_DB:
        res = generate_act_database_analysis(extracted_id, lang=lang)
        if res:
            return res

    # 3. Grounded RAG Section Synthesis from acts_database.json
    if retrieved_sections:
        sec = retrieved_sections[0]
        sec_id = sec.get("section_id", "")
        if sec_id and sec_id.upper() in ACTS_DB:
            res = generate_act_database_analysis(sec_id, custom_scenario=f"The facts described involve potential legal liability and statutory standards concerning **{sec.get('title', '')}**.", lang=lang)
            if res:
                return res

    # 4. General Legal Overview
    return format_structured_legal_analysis(
        scenario="The factual situation described involves potential civil infringement, contractual disagreement, or criminal violation requiring determination of applicable statutory provisions and procedural remedies under Indian law.",
        statutory_provision="**Applicable Indian Statutory Enactments & Procedural Codes**",
        overview="The facts describe a matter governed by substantive civil or criminal enactments and procedural codes under Indian jurisdiction.",
        elements_table=[
            ("Established legal right / duty", "Yes", "Rights arise from statute, agreement, or common law principles."),
            ("Breach / Infringement", "Yes", "Conduct alleged to violate statutory standards or contractual obligations.")
        ],
        nature="- **Forum:** Jurisdictional Civil Court / Police Station / Regulatory Commission as applicable",
        punishment="Remedies include injunctions, damages, specific performance, or statutory penalties depending on formal filing.",
        overlaps="Civil Procedure Code, 1908 (CPC) and Bharatiya Nagarik Suraksha Sanhita, 2023 (BNSS).",
        risk="Medium Risk",
        solution="1. **Legal Consultation:** Engage a licensed advocate to evaluate specific documentation and jurisdiction.\n2. **Evidence Preservation:** Archive all documentary, digital, and witness evidence.\n3. **Statutory Notice / Formal Petition:** Issue a legal notice or file an action before the appropriate court or statutory forum.",
        steps=[
            "Consolidate all supporting documents, timestamps, contracts, and communication logs under Section 63 BSA.",
            "Obtain formal legal advice from a qualified advocate practicing in the relevant jurisdiction.",
            "Serve a pre-litigation Legal Notice or initiate appropriate proceedings before the competent forum."
        ],
        conclusion="Indian law provides structured statutory and procedural remedies for civil, criminal, and contractual rights through formal dispute forums.",
        lang=lang
    )

# ---------------------------------------------------------------------------
# Guardian Inference Engine
# ---------------------------------------------------------------------------

class GuardianEngine:
    """
    Guardian AI Legal Assistant Engine.
    Fine-tuned on Indian Bare Acts, Bharatiya Nyaya Sanhita, BNSS, BSA, and Case Law.
    """
    def __init__(self):
        self.base_model_id = "Qwen/Qwen2.5-7B-Instruct"
        backend_adapter = Path(__file__).resolve().parent.parent / "guardian_lora_adapter"
        root_adapter = Path(__file__).resolve().parent.parent.parent / "guardian_lora_adapter"
        self.adapter_path = backend_adapter if backend_adapter.exists() else root_adapter
        self.model = None
        self.tokenizer = None
        self.device = "cuda" if (torch and torch.cuda.is_available()) else "cpu"
        self._local_model_loaded = False
        
        # Cloud fallback for low-resource runtime
        groq_key = os.getenv("GROQ_API_KEY", "")
        self.groq_client = Groq(api_key=groq_key) if (Groq and groq_key) else None

    def load_local_model(self):
        """
        Loads the Qwen 2.5 7B Instruct Foundation model and attaches the fine-tuned LoRA adapter from guardian_lora_adapter.
        """
        if self._local_model_loaded:
            return True

        global torch, AutoTokenizer, AutoModelForCausalLM, PeftModel
        try:
            import torch
            from transformers import AutoTokenizer, AutoModelForCausalLM
            from peft import PeftModel
        except ImportError:
            logger.warning("PyTorch/Transformers/PEFT not available.")
            return False

        try:
            logger.info(f"Loading Tokenizer from {self.adapter_path}...")
            if (self.adapter_path / "tokenizer_config.json").exists():
                self.tokenizer = AutoTokenizer.from_pretrained(str(self.adapter_path), trust_remote_code=True)
            else:
                self.tokenizer = AutoTokenizer.from_pretrained(self.base_model_id, trust_remote_code=True)

            logger.info(f"Loading Base Foundation Model: {self.base_model_id}...")
            load_kwargs = {
                "trust_remote_code": True,
                "torch_dtype": torch.float16 if self.device == "cuda" else torch.float32,
            }

            base_model = AutoModelForCausalLM.from_pretrained(
                self.base_model_id,
                device_map="auto" if self.device == "cuda" else None,
                **load_kwargs
            )
            
            if self.device != "cuda":
                base_model = base_model.to("cpu")

            logger.info(f"Attaching Fine-Tuned Adapter: {self.adapter_path}...")
            self.model = PeftModel.from_pretrained(base_model, str(self.adapter_path))
            self.model.eval()

            self._local_model_loaded = True
            logger.info("Guardian Qwen 2.5 7B + LoRA Engine successfully loaded!")
            return True
        except Exception as e:
            logger.error(f"Local LoRA load exception: {e}")
            return False

    def generate_response(self, message: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        clean_msg = clean_input_text(message)
        history = history or []
        
        # 0. Language Detection (Indian Scripts, Romanized Indian, or English)
        lang = detect_language(clean_msg)
        lang_conv = MULTILINGUAL_CONVERSATIONS.get(lang, {})

        # 1. Natural & Warm Greetings in User's Language
        if is_greeting(clean_msg):
            return lang_conv.get('greeting', "Hello! I am **Guardian**, your AI Legal Assistant specializing in Indian Law. How are you doing today? How can I assist you with your legal questions or scenario?")

        # 2. Natural Well-being / Small Talk in User's Language
        if is_wellbeing_query(clean_msg):
            return lang_conv.get('wellbeing', "I'm doing well, thank you for asking! I am **Guardian**, here and ready to assist you with Indian law and legal guidance. What legal matter or situation can I help you analyze today?")

        # 3. Natural Gratitude & Acknowledgments in User's Language
        if is_thanks_or_ack(clean_msg):
            return lang_conv.get('thanks', "You're very welcome! If you have any further legal questions, need clarification on a section, or want to explore practical next steps, I'm right here to help.")

        # 4. Natural Farewells in User's Language
        if is_farewell(clean_msg):
            return lang_conv.get('farewell', "Goodbye! Take care and have a wonderful day ahead. Feel free to come back whenever you need legal assistance or guidance!")

        # 5. Bot Capabilities & Identity in User's Language
        if is_capability_query(clean_msg):
            return lang_conv.get('capabilities', (
                "I am **Guardian**, an AI Legal Information Assistant specializing in Indian Law. Here is how I can assist you:\n\n"
                "- **Scenario Analysis:** Detailed breakdown of your factual dispute, parties involved, and legal issues.\n"
                "- **Applicable Legal Sections:** Current provisions under **BNS**, **BNSS**, **BSA**, **IT Act**, **Consumer Protection Act**, and former IPC/CrPC counterparts.\n"
                "- **Legal Solution & Remedies:** Direct civil/criminal remedies, quashing, injunction, compensation, and bail.\n"
                "- **Actionable Next Steps:** Step-by-step practical actions on evidence preservation, statutory notices, helplines (1930/1915), and police/court filings.\n\n"
                "Feel free to describe your situation or ask about any law section!"
            ))

        # 6. Session Context Enrichment for follow-up questions
        enriched_query, _ = extract_session_context(clean_msg, history)

        # 7. Strict Scope Handling for General Math / Off-Topic Queries in User's Language
        if not is_legal_query(enriched_query):
            return lang_conv.get('offtopic', (
                "Hello! I am **Guardian**, an AI assistant specifically dedicated to Indian Law and legal guidance.\n\n"
                "I can help you with anything related to legal rights, police procedures, BNS/IPC sections, cyber fraud, property disputes, and consumer issues. How can I assist you with a legal question today?"
            ))

        # 8. Retrieve relevant statutory bare act provisions via RAG
        retrieved_sections = rag_engine.retrieve(enriched_query, top_k=2)
        rag_context = rag_engine.format_retrieved_context(retrieved_sections)
        system_prompt = get_system_prompt()

        # 9. Local LoRA Model Inference (if active)
        if self._local_model_loaded and self.model and self.tokenizer:
            try:
                system_with_rag = system_prompt
                if rag_context:
                    system_with_rag += f"\n\nVERIFIED STATUTORY BARE ACT PROVISIONS:\n{rag_context}"

                messages = [{"role": "system", "content": system_with_rag}]
                for turn in history:
                    messages.append({"role": turn.get("role", "user"), "content": turn.get("content", "")})
                messages.append({"role": "user", "content": clean_msg})

                prompt_text = self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
                inputs = self.tokenizer(prompt_text, return_tensors="pt").to(self.device)

                with torch.no_grad():
                    output_tokens = self.model.generate(
                        **inputs,
                        max_new_tokens=1024,
                        temperature=0.2,
                        top_p=0.9,
                        do_sample=True
                    )
                
                generated_ids = output_tokens[0][inputs.input_ids.shape[1]:]
                raw_reply = self.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
                return clean_symbols_and_format_markdown(raw_reply)
            except Exception as e:
                logger.error(f"Local inference error: {e}")

        # 10. Cloud / Hybrid Inference (Groq if available)
        if self.groq_client:
            try:
                system_with_rag = system_prompt
                if rag_context:
                    system_with_rag += f"\n\nVERIFIED STATUTORY BARE ACT PROVISIONS:\n{rag_context}"

                messages = [{"role": "system", "content": system_with_rag}]
                for turn in history:
                    messages.append({"role": turn.get("role", "user"), "content": turn.get("content", "")})
                messages.append({"role": "user", "content": clean_msg})

                resp = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=messages,
                    temperature=0.2,
                    max_tokens=1800
                )
                raw_reply = resp.choices[0].message.content.strip()
                return clean_symbols_and_format_markdown(raw_reply)
            except Exception as e:
                logger.warning(f"Groq API call error: {e}")

        # 11. Deep Structured Indian Legal Reasoning Engine in Detected Language
        raw_reply = analyze_legal_scenario(enriched_query, retrieved_sections, lang=lang)
        return clean_symbols_and_format_markdown(raw_reply)

# Singleton instance
guardian_engine = GuardianEngine()

