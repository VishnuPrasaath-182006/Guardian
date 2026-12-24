# Guardian — Indian Legal AI Assistant & Advocate Network

> **Guardian** is a full-stack Indian Legal AI Research, Assistance, and Advocate-Connection platform built with **React + Vite**, **FastAPI**, **Supabase PostgreSQL**, **Google Gemini**, and **Groq**. It acts like a compassionate, precise **Indian Advocate (NyayaGuru-style)** — classifying legal scenarios, citing verified Indian statutes (BNS, BNSS, BSA, CPC, TPA, SRA, IT Act, Consumer Protection Act, etc.), and connecting citizens directly with practicing advocates.

---

## Live Deployment

| Resource | URL |
| :--- | :--- |
| **Live Website** | [https://guardian-legal-ai.vercel.app](https://guardian-legal-ai.vercel.app) |
| **AI Legal Chatbot** | [https://guardian-legal-ai.vercel.app/chat](https://guardian-legal-ai.vercel.app/chat) |
| **Advocates Directory** | [https://guardian-legal-ai.vercel.app/advocates](https://guardian-legal-ai.vercel.app/advocates) |
| **Users / Victims Directory** | [https://guardian-legal-ai.vercel.app/victims](https://guardian-legal-ai.vercel.app/victims) |
| **Backend Health Check** | [https://guardian-legal-ai.vercel.app/api/health](https://guardian-legal-ai.vercel.app/api/health) |
| **FastAPI Interactive Docs** | [https://guardian-legal-ai.vercel.app/docs](https://guardian-legal-ai.vercel.app/docs) |
| **GitHub Repository** | [https://github.com/VishnuPrasaath-182006/Guardian](https://github.com/VishnuPrasaath-182006/Guardian) |

> **Hosting:** Both the React/Vite frontend and FastAPI Python backend run together under a single HTTPS URL via **Vercel Services (Beta)** in Mumbai (`bom1`), connected to a managed **Supabase PostgreSQL** database in Mumbai (`ap-south-1`). Because the backend runs on Vercel Fluid Compute, there is no 15-minute free-tier sleep delay.

---

## Table of Contents

1. [Key Features](#key-features)
2. [System Architecture](#system-architecture)
3. [Detailed Workflows](#detailed-workflows)
   - [AI Legal Chatbot Workflow](#1-ai-legal-chatbot-workflow)
   - [Authentication & Cross-Role Visibility Workflow](#2-authentication--cross-role-visibility-workflow)
   - [Document Legal Analyzer Workflow](#3-document-legal-analyzer-workflow)
   - [Connection & Direct Messaging Workflow](#4-connection--direct-messaging-workflow)
4. [Legal Accuracy & Safety Guardrails](#legal-accuracy--safety-guardrails)
5. [Tech Stack](#tech-stack)
6. [Repository Structure](#repository-structure)
7. [Database Schema](#database-schema)
8. [Frontend Routes](#frontend-routes)
9. [Backend API Reference](#backend-api-reference)
10. [Sample Demo Accounts](#sample-demo-accounts)
11. [Local Development Setup](#local-development-setup)
12. [Environment Variables](#environment-variables)
13. [Deployment Guide & Production Notes](#deployment-guide--production-notes)
14. [Security Notes](#security-notes)
15. [Disclaimer](#disclaimer)

---

## Key Features

- **NyayaGuru-Style AI Legal Advocate (`/chat`):**
  - Acts as a calm, reassuring, positive **human Indian advocate** strictly grounded in Indian law.
  - Structures every legal scenario neatly into **8 ChatGPT-style Markdown sections** with tables (`Scenario Classification`, `Scenario Analysis`, `Applicable Legal Provisions`, `Practical Solutions & Legal Remedies`, `Step-by-Step Action Plan`, `Evidence Requirements`, `Risks and Limitations`, `Legal References`).
  - **Law-only scope:** Politely refuses non-legal questions (coding, math, recipes, sports, trivia, etc.).
  - **Natural greetings & farewells:** Responds warmly to `Hello`, `Hi`, `Namaste`, `Vanakkam`, `How are you`, `Thank you`, and `Bye`.
  - **Strict safety guardrails:** Refuses criminal/harmful intent (e.g., planning robbery, murder, armed attacks, harassment, stalking, fraud, hacking, evading police) while actively supporting **victims** seeking lawful protection and helplines (`112`, `1930`, `1091/181`, `1098`, `1915`).
  - **Dual-AI with automatic failover:** Uses **Google Gemini (`gemini-3.5-flash-lite` → `gemini-3.5-flash`)** for *Detailed* mode and **Groq (`qwen/qwen3.8-27b` → `openai/gpt-oss-120b`)** for *Fast* mode, with seamless cross-provider failover and offline template fallback.
- **Strict Role-Based Authentication (Users & Advocates):**
  - Real JWT authentication backed by PostgreSQL with direct `bcrypt` password hashing.
  - Login supports **Email (case-insensitive) or Phone Number** and blocks any unregistered account or wrong password (no mock/guest bypass).
  - **Cross-role email uniqueness:** A single email cannot be registered as both a **User** and an **Advocate**.
- **Live Two-Way Directories:**
  - Newly registered **Users (Citizens/Victims)** appear immediately at the top of the **Victims Directory** (`/victims`) for **Advocates**.
  - Newly registered **Advocates (Lawyers)** appear immediately at the top of the **Advocates Directory** (`/advocates`) for **Users**.
  - Auto-refreshes every **15 seconds** and on browser tab focus with cache-busting query params.
- **Connections, Notifications & Direct Messaging:**
  - Users and Advocates can send, accept, or reject connection requests and exchange messages and file attachments.
- **Legal Document Analyzer (`/api/documents/*`):**
  - Extracts text from uploaded PDF/DOCX/TXT notices and returns structured JSON (`summary`, `detected_sections`, `actionable_remedies`) powered by Gemini/Groq with a keyword fallback.
- **Clean, Accessible UI:**
  - Custom legal aesthetic (Cinzel & Noto Serif typography, warm gold/bronze palette), responsive Markdown tables via `react-markdown` + `remark-gfm`, compact disclaimers below each response and in the chat footer, and emergency helpline footer.

---

## System Architecture

```mermaid
flowchart LR
    User["Citizen / Advocate Browser"] --> Vercel["Vercel Services Router\nguardian-legal-ai.vercel.app"]

    subgraph V["Vercel Project (Region: bom1)"]
        Vercel -- "/, /chat, /advocates, /victims, /signin..." --> FE["Frontend Service\nReact 18 + Vite SPA"]
        Vercel -- "/auth/*, /api/*, /uploads/*, /ws/*" --> BE["Backend Service\nFastAPI (Python 3.12)"]
    end

    BE -- "SQLAlchemy + psycopg2\n(Transaction Pooler, TLS)" --> DB[("Supabase PostgreSQL\nguardian-db (ap-south-1)")]
    BE -- "Primary (Detailed Mode)\n+ Fallback" --> Gemini["Google Gemini API\ngemini-3.5-flash-lite / 3.5-flash"]
    BE -- "Primary (Fast Mode)\n+ Fallback" --> Groq["Groq API\nqwen/qwen3.8-27b / gpt-oss-120b"]
```

Routing is declared in [`vercel.json`](./vercel.json):
- `/auth/(.*)`, `/api/(.*)`, `/uploads/(.*)`, `/ws/(.*)` → routed to the **FastAPI backend** service (`Backend/`, entrypoint `app.main:app`).
- `/(.*)` → routed to the **Vite React frontend** service (`Frontend/`), with a service-scoped SPA rewrite to `/index.html` so refreshing deep routes like `/chat` or `/advocates` never returns 404.

---

## Detailed Workflows

### 1. AI Legal Chatbot Workflow

```mermaid
flowchart TD
    A["User sends message in /chat\n(Detailed or Fast mode)"] --> B["POST /api/chat\n(message, speed, history, optional api_key)"]
    B --> C{"Pre-LLM Guardrails\n(ai_client.py)"}
    C -- "Explicit criminal / harmful intent\n(not victim protection)" --> R["Calm Safety Refusal\n(Emergency: 112)"]
    C -- "Short greeting / thanks / farewell" --> G["Warm Advocate Reply\n(Hello / Welcome / Bye)"]
    C -- "Legal query or general text" --> D{"Mode / Provider Selection"}
    D -- "Detailed (default)" --> G1["1. Gemini (gemini-3.5-flash-lite)\n2. Gemini (gemini-3.5-flash)"]
    D -- "Fast" --> Q1["1. Groq (qwen/qwen3.8-27b)\n2. Groq (openai/gpt-oss-120b)"]
    G1 -- "Failover on error/timeout" --> Q1
    Q1 -- "Failover on error/timeout" --> G1
    G1 --> S["Output Sanitizer\n(strip <think>, Section 9, dup disclaimers)"]
    Q1 --> S
    G1 & Q1 -- "All providers unavailable" --> F["Offline Template Fallback\n(groq_client.py)"]
    F --> S
    S --> U["Frontend cleanBotMessageForDisplay()\n+ ReactMarkdown (remark-gfm)\n+ compact Disclaimer"]
```

**Step-by-step execution:**
1. User enters a message in [`AIChatPage.jsx`](./Frontend/src/pages/AIChatPage.jsx) and chooses **Detailed** or **Fast** mode (optional custom API key supported; `gsk_*` keys route to Groq, otherwise Gemini).
2. Frontend sends `POST /api/chat` with the message, speed mode, and conversation history (last 10 sanitized turns).
3. [`ai_client.py`](./Backend/app/ai/ai_client.py) runs **pre-LLM deterministic guardrails**:
   - **Safety check first:** Detects explicit offensive/illegal intent (e.g., planning robbery, murder, armed attacks, stalking, harassment) while distinguishing **victims** asking for protection (e.g., *"someone threatened to kill me"* → allowed and helped).
   - **Instant social turns:** Responds naturally to pure greetings, `how are you`, `thanks`, and `bye`.
4. Otherwise, it sends the query with the comprehensive Indian-law [`SYSTEM_PROMPT`](./Backend/app/ai/legal_prompts.py) (`temperature=0.15`, `max_tokens=4096`, `25s` timeout per attempt).
5. If the primary provider hits a rate limit, `503`, or timeout, it **automatically fails over** to the backup model and then to the alternate provider (Gemini ↔ Groq).
6. Output is sanitized (`_clean_model_output` strips reasoning `<think>` tags, any unwanted `Section 9`, or duplicate disclaimers).
7. Response returns `{ response, reply, provider, model, session_id }` and renders cleanly in the UI with a small disclaimer below the response bubble and in the input footer.

### 2. Authentication & Cross-Role Visibility Workflow

```mermaid
sequenceDiagram
    participant U as User (Citizen)
    participant A as Advocate (Lawyer)
    participant FE as React Frontend
    participant BE as FastAPI Backend
    participant DB as Supabase PostgreSQL

    U->>FE: Register at /register/user
    FE->>BE: POST /auth/register (role=User)
    BE->>DB: Check email NOT in Users AND NOT in Advocates
    DB-->>BE: Unique -> Insert into "Users" (bcrypt hash)
    BE-->>FE: 200 OK + JWT token
    FE->>FE: Store session in localStorage & navigate to /advocates

    A->>FE: Sign in at /signin?role=advocate
    FE->>BE: POST /auth/login (email/phone, password, role=Advocate)
    BE->>DB: Lookup in "Advocates" & verify bcrypt password
    DB-->>BE: Match
    BE-->>FE: 200 OK + JWT token
    A->>FE: Open /victims
    FE->>BE: GET /api/v1/victims?_t=timestamp
    BE->>DB: SELECT active Users ORDER BY created_at DESC
    DB-->>BE: Returns newly signed-up User at the top!
    BE-->>FE: Live directory rendered (auto-refreshes every 15s + tab focus)
```

- Attempting to log in with an **unregistered email/phone** or **wrong password** returns **`401 Unauthorized`** and displays the exact error message in the Sign In form.
- Attempting to register an **Advocate** with an existing **User's email** (or vice versa) returns **`400 Bad Request`**.
- If the database is temporarily unreachable, endpoints return **`503 Service Unavailable`** with a clear message rather than letting users bypass authentication or displaying fake data.

### 3. Document Legal Analyzer Workflow

1. Client uploads a legal notice / petition (`POST /api/documents/upload`) or pastes raw text (`POST /api/documents/analyze`).
2. [`document_parser.py`](./Backend/app/ai/document_parser.py) extracts text from PDF (`pypdf`), DOCX (`python-docx`), or plain text files.
3. [`rag_engine.py`](./Backend/app/ai/rag_engine.py) calls `ai_client.analyze_document_json(...)` using `DOCUMENT_ANALYSIS_PROMPT` in strict JSON mode to return:
   - `summary` — dispute classification, parties, key missing facts
   - `detected_sections` — verified Indian statutory provisions
   - `actionable_remedies` — chronological next steps
4. If both AI providers fail, a deterministic Indian-law keyword analyzer provides a structured fallback response.

### 4. Connection & Direct Messaging Workflow

1. A User discovers an Advocate on `/advocates` (or vice versa on `/victims`) and clicks their profile card.
2. Sending a connection request invokes `POST /api/direct_messages/notify_connection`.
3. Accepting (`POST /api/direct_messages/accept_connection`) creates or retrieves a deterministic conversation record (`conv_user_{id}__advocate_{id}`) in the `conversations` table.
4. Messages (`POST /api/direct_messages/send`) and file attachments (`POST /api/direct_messages/upload`) persist in the `"Messages"` table and load via `GET /api/direct_messages/messages`.
5. Clicking a connected card routes directly to `/user/messages` or `/advocate/messages`.

---

## Legal Accuracy & Safety Guardrails

[`Backend/app/ai/legal_prompts.py`](./Backend/app/ai/legal_prompts.py) enforces strict statutory verification rules:

- **Current Criminal Law Framework (effective July 1, 2024):** Properly distinguishes **BNS, 2023** (substantive), **BNSS, 2023** (procedure), and **BSA, 2023** (evidence), without confusing them with repealed IPC/CrPC/IEA.
- **Built-in Common Error Prevention:**
  - **Specific Relief Act, 1963:** Correctly maps `s. 5` (recovery), `s. 6` (dispossession), `s. 34` (declaration), `s. 38` (perpetual injunction), `s. 39` (mandatory injunction).
  - **CPC, 1908:** Never cites `s. 148 CPC` as a pre-litigation legal notice provision (`s. 148` is enlargement of time; `s. 80` governs government suit notice).
  - **Transfer of Property Act, 1882:** Never cites `s. 108` (lessor/lessee) for partition suits.
  - **Indian Registration Act, 1908:** Explains `ss. 17, 18, 49` accurately including the `s. 49` proviso.
  - **BNS, 2023:** Requires factual ingredients of deception for `s. 318(4)` (does not treat every civil/property dispute as cheating); distinguishes `s. 115` (hurt), `s. 117` (grievous hurt), `s. 131` (assault/criminal force), `s. 351` (criminal intimidation), and `s. 352` (intentional insult).
  - **BNSS, 2023:** Correctly attributes written SP escalation on FIR refusal to `s. 173(4)` (and Magistrate application to `s. 175(3)`).
  - **BSA, 2023:** Correctly describes `s. 63` electronic record certification without wrongly requiring a Cyber-Crime Police Station for every certificate.
- **Accurate Official Portals:**
  - **India Code:** [https://www.indiacode.nic.in](https://www.indiacode.nic.in)
  - **Supreme Court of India:** [https://www.sci.gov.in](https://www.sci.gov.in)
  - **eCourts Services** *(court case status)*: [https://services.ecourts.gov.in](https://services.ecourts.gov.in)
  - **Official e-Gazette:** [https://egazette.gov.in](https://egazette.gov.in)
  - **NALSA** *(free legal aid / Lok Adalat)*: [https://nalsa.gov.in](https://nalsa.gov.in)
  - **National Cyber Crime Portal** *(cyber complaints)*: [https://cybercrime.gov.in](https://cybercrime.gov.in)
  - **e-Daakhil** *(Consumer Commission filings only)*: [https://edaakhil.nic.in](https://edaakhil.nic.in)
- **8-Section Output Format:** Every legal response uses clean Markdown headings (`SECTION 1` through `SECTION 8`) without emojis, without a Confidence/Verification footer, and without fabricating case citations or URLs.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, React Router DOM 6, Axios, `react-markdown`, `remark-gfm` |
| **Backend** | FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`, `email-validator`), SQLAlchemy 2, `psycopg2-binary`, `httpx` |
| **Auth & Security** | Direct `bcrypt` password hashing, JWT (`python-jose[cryptography]`, HS256), Cross-role email uniqueness, RLS enabled on Supabase |
| **AI Providers** | Google Gemini API (`gemini-3.5-flash-lite`, `gemini-3.5-flash`) + Groq API (`qwen/qwen3.8-27b`, `openai/gpt-oss-120b`) |
| **Document Parsing** | `pypdf`, `python-docx`, `python-multipart` |
| **Database** | PostgreSQL (Supabase `guardian-db` in production, local PostgreSQL for dev) |
| **Deployment** | Vercel Services (Beta) in `bom1` + Supabase in `ap-south-1` |

---

## Repository Structure

```text
Guardian/
├── vercel.json                        # Vercel Services config (frontend + backend routing)
├── README.md                          # Project documentation
├── Backend/
│   ├── .env.example                   # Environment variable template (no real secrets)
│   ├── requirements.txt               # Python dependencies (includes psycopg2-binary, email-validator)
│   ├── run.py                         # Local Uvicorn launcher
│   └── app/
│       ├── main.py                    # FastAPI app, CORS, lifespan init_db(), /api/health
│       ├── core/
│       │   ├── config.py              # Pydantic settings, postgres:// -> postgresql+psycopg2://, /tmp on Vercel
│       │   └── security.py            # Direct bcrypt hashing/verification & JWT helpers
│       ├── db/
│       │   ├── base.py                # SQLAlchemy DeclarativeBase
│       │   └── init_db.py             # Engine (pool_pre_ping), schema creation & 5-account seed data
│       ├── models/                    # User, Advocate, Conversation, Message, ChatSession, ChatMessage
│       ├── schemas/                   # Pydantic request/response schemas
│       ├── services/                  # auth_service, advocate_service, chat_service, document_service
│       ├── ai/
│       │   ├── ai_client.py           # Dual Gemini + Groq client, preflight guardrails, failover, sanitizer
│       │   ├── legal_prompts.py       # 8-section Indian legal accuracy & NyayaGuru advocate prompts
│       │   ├── rag_engine.py          # Chat & document analysis orchestrator
│       │   ├── groq_client.py         # Offline legal template fallback
│       │   └── document_parser.py     # PDF/DOCX/TXT text extraction
│       ├── websockets/                # ConnectionManager & /ws/{entity_id} routes
│       └── api/v1/
│           ├── api_router.py          # Combines all routers (mounted at /api and /api/v1)
│           └── endpoints/             # auth, advocates, victims, users, ai_chat, direct_messages, documents
└── Frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js                 # Local dev proxy (/auth, /api, /uploads, /ws -> localhost:8000)
    ├── public/                        # Static assets (Guardian.png, Justice.png, Cinzel/NotoSerif fonts)
    └── src/
        ├── App.jsx                    # Client-side routes
        ├── index.css                  # Theme & global styles
        ├── services/api.js            # Axios client, auth, AI chat, directories, DM & WebSocket helpers
        ├── components/                # Navbar, HelplineFooter, ErrorBoundary
        └── pages/                     # Home, SignIn, Register (User/Advocate), Directories, Profiles, AI Chat, DMs
```

---

## Database Schema

All 6 tables are created in PostgreSQL with **Row Level Security (RLS)** enabled on Supabase so the public PostgREST Data API cannot expose user data directly (FastAPI connects securely via the Postgres pooler role):

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `"Users"` | Registered citizens / victims | `id`, `name`, `region`, `email` (unique), `phone`, `password` (bcrypt), `aadhar`, `costPreferences`, `image`, `is_active`, `created_at` |
| `"Advocates"` | Registered lawyers | `id`, `name`, `region`, `email` (unique), `phone`, `password` (bcrypt), `aadhar`, `barcouncilno` (unique), `case`, `description`, `image`, `is_active`, `is_verified`, `created_at` |
| `conversations` | User ↔ Advocate chat threads | `id`, `conv_key` (unique), `user_id` (FK), `advocate_id` (FK), `last_message`, `last_message_at`, `is_active` |
| `"Messages"` | Direct messages & attachments | `id`, `conversation_id` (FK), `sender_id`, `sender_role`, `recipient_id`, `text`, `file_url`, `is_read`, `created_at` |
| `chat_sessions` | Saved AI consultation sessions | `id`, `user_id` (FK, nullable), `title`, `language`, `created_at`, `updated_at` |
| `chat_messages` | Messages within AI sessions | `id`, `session_id` (FK), `role`, `content`, `created_at` |

---

## Frontend Routes

| Route | Page |
| :--- | :--- |
| `/` , `/home` | Home landing page |
| `/signin` | Role-aware Sign In (`?role=user` or `?role=advocate`) |
| `/register/user` | Citizen / Victim registration |
| `/register/advocate` | Advocate / Lawyer registration |
| `/advocates` | Live Advocates directory (filters: All, Civil, Criminal + search) |
| `/victims` | Live Users/Victims directory (filters: All, Property, Employment, Consumer + search) |
| `/profile/advocate`, `/profile/advocate/:id` | Advocate profile & connection panel |
| `/profile/user`, `/profile/user/:id` | User profile & connection panel |
| `/chat` | Guardian AI Legal Advocate Chatbot |
| `/messages`, `/user/messages`, `/advocate/messages` | Direct messaging between connected Users and Advocates |

---

## Backend API Reference

All routes under `/api` are also mirrored under `/api/v1` (and `/auth` is additionally mounted at root).

| Group | Method & Path | Description |
| :--- | :--- | :--- |
| **Health** | `GET /` , `GET /api/health` | Service status check |
| **Auth** | `POST /auth/register` , `/auth/register/user` , `/auth/register/advocate` | Register User or Advocate (enforces cross-role email uniqueness) |
| **Auth** | `POST /auth/login` | Login with email or phone + password (returns JWT) |
| **Auth** | `GET /auth/me` | Fetch current authenticated profile |
| **Advocates** | `GET /api/v1/advocates` | List active advocates (newest first; supports `region`, `case`, `search`) |
| **Advocates** | `GET / PUT / DELETE /api/v1/advocates/{id}` | Fetch, update, or deactivate an advocate |
| **Victims / Users** | `GET /api/v1/victims` , `GET /api/v1/users` | List active users (newest first; supports `region`, `search`) |
| **Victims / Users** | `GET / PUT / DELETE /api/v1/users/{id}` | Fetch, update, or deactivate a user |
| **AI Chat** | `POST /api/chat` | Send message to Guardian AI (`message`, `speed`, `history`, optional `api_key`, `session_id`) |
| **AI Chat** | `GET / POST / DELETE /api/sessions` | Manage persistent AI chat sessions |
| **AI Chat** | `POST /api/clear_history` | Clear AI chat history |
| **Documents** | `POST /api/documents/upload` | Upload PDF/DOCX/TXT for AI legal analysis |
| **Documents** | `POST /api/documents/analyze` | Analyze pasted legal text |
| **Direct Messages** | `POST /api/direct_messages/connect` | Connect User & Advocate conversation |
| **Direct Messages** | `GET /api/direct_messages/conversations` | List conversations for an entity |
| **Direct Messages** | `GET /api/direct_messages/messages` | Fetch message history (marks read) |
| **Direct Messages** | `POST /api/direct_messages/send` | Send message |
| **Direct Messages** | `POST /api/direct_messages/upload` | Upload attachment inside a conversation |
| **Direct Messages** | `POST /api/direct_messages/notify_connection` , `/accept_connection` , `/reject_connection` | Connection request lifecycle |
| **WebSockets** | `WS /ws/{entity_id}` | Real-time notification & chat room channel (persistent servers / local dev) |

---

## Sample Demo Accounts

Both production (Supabase) and local PostgreSQL seed the same 5 unique Users and 5 unique Advocates with **zero email overlap**:

| # | Name | User Email *(password: `User@123`)* | Advocate Email *(password: `Advocate@123`)* | Bar Council No. |
| :-: | :--- | :--- | :--- | :--- |
| 1 | Vishnu | `vishnu.user@gmail.com` | `vishnu.advocate@guardian.law` | `TN/2345/2016` |
| 2 | Sriraam | `sriraam.user@gmail.com` | `sriraam.advocate@guardian.law` | `TN/3456/2014` |
| 3 | Sethu | `sethu.user@gmail.com` | `sethu.advocate@guardian.law` | `TN/4567/2012` |
| 4 | Udhaya | `udhaya.user@gmail.com` | `udhaya.advocate@guardian.law` | `TN/1234/2010` |
| 5 | Maddy | `maddy.user@gmail.com` | `maddy.advocate@guardian.law` | `TN/5678/2018` |

> Change or remove sample passwords before using this app with real citizens or clients.

---

## Local Development Setup

### Prerequisites
- **Python 3.12+**
- **Node.js 18+** & npm
- **PostgreSQL** (local instance with a database named `guardian_db`, or a Supabase Transaction Pooler URL)

### 1. Clone the repository
```bash
git clone https://github.com/VishnuPrasaath-182006/Guardian.git
cd Guardian
```

### 2. Backend Setup
```bash
cd Backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your DATABASE_URL, SECRET_KEY, GEMINI_API_KEY, and GROQ_API_KEY
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- On startup, `init_db()` automatically creates any missing tables and seeds the 5 sample Users and 5 sample Advocates if the tables are empty.
- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Frontend Setup
```bash
cd Frontend
npm install
npm run dev
```
- Open [http://localhost:5173/](http://localhost:5173/)
- [`vite.config.js`](./Frontend/vite.config.js) automatically proxies `/auth`, `/api`, `/uploads`, and `/ws` to `http://localhost:8000`.

---

## Environment Variables

Configure these in `Backend/.env` locally (never commit `.env`!) and in **Vercel → Project Settings → Environment Variables** in production:

| Variable | Required | Description / Example |
| :--- | :---: | :--- |
| `DATABASE_URL` | Yes | PostgreSQL connection string (on Vercel, use Supabase **Transaction Pooler** URI for IPv4 support; `postgres://` and `postgresql://` are automatically normalized to `postgresql+psycopg2://`) |
| `SECRET_KEY` | Yes | Strong random string used to sign JWT tokens |
| `ALGORITHM` | No | `HS256` (default) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `1440` (24 hours, default) |
| `GEMINI_API_KEY` | Yes* | Google Gemini API key |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` (default) |
| `GEMINI_FALLBACK_MODEL` | No | `gemini-3.5-flash` (default) |
| `GROQ_API_KEY` | Yes* | Groq API key |
| `GROQ_MODEL` | No | `qwen/qwen3.8-27b` (default) |
| `GROQ_FALLBACK_MODEL` | No | `openai/gpt-oss-120b` (default) |
| `AI_PRIMARY_PROVIDER` | No | `gemini` (default) or `groq` |
| `VITE_API_URL` | Optional | Leave blank on same-origin Vercel Services; set to backend URL only if frontend and backend are deployed on separate domains |

*\*At least one of `GEMINI_API_KEY` or `GROQ_API_KEY` is required for live AI responses; configuring both enables automatic failover.*

---

## Deployment Guide & Production Notes

1. **Database (Supabase):** Create a Postgres project (region `ap-south-1`), run the schema tables with RLS enabled, and copy the **Transaction Pooler** URI (URL-encode special characters in the password, e.g., `@` → `%40`).
2. **Vercel Services:** Import this GitHub repository on Vercel (root directory = repo root). [`vercel.json`](./vercel.json) automatically builds both `Frontend/` (Vite) and `Backend/` (FastAPI Python 3.12) into a single deployment with Mumbai (`bom1`) compute.
3. **Environment Variables:** Add all required variables above in Vercel (**Production** & **Preview**), then deploy.
4. **Known Serverless Trade-offs (Vercel Free / Hobby):**
   - **WebSockets & in-memory notifications:** Serverless functions are stateless, so real-time cross-instance WebSocket pushes (`/ws/{entity_id}`) are best supported when running locally or on a persistent server (e.g., Render/Railway). Messages and directories still persist and sync cleanly via REST + PostgreSQL + 15s polling.
   - **File uploads:** On Vercel, uploads are written to `/tmp/uploads` (ephemeral, 4.5 MB body limit). For permanent production file storage, integrate Supabase Storage or Cloudinary.
   - **Supabase Free idle pause:** Free Supabase projects pause after 7 days of zero database activity (resumable with one click in the Supabase dashboard).

---

## Security Notes

- `Backend/.env` is **excluded from Git** via `.gitignore` and untracked (`git rm --cached`).
- All passwords are hashed with **`bcrypt`**.
- **Row Level Security (RLS)** is enabled on all 6 Supabase tables to block unauthorized public PostgREST access.
- Cross-role email uniqueness prevents account confusion between User and Advocate roles.
- Rotate your API keys, JWT `SECRET_KEY`, and database password regularly in production.

---

## Disclaimer

Guardian AI provides general Indian legal information for **educational and awareness purposes only** and does **not** constitute formal legal advice or establish an advocate-client relationship. Always verify statutory applicability, limitation periods, and court filings with a qualified practicing advocate in your jurisdiction.
