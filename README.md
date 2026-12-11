# CodeTrace — Your code can pass. Can you explain it?

> **Understand → Trace → Explain → Prove**

CodeTrace is a source-grounded Socratic programming viva platform. Instead of letting students pass labs with unexamined code, CodeTrace pairs **their own uploaded lecture notes / lab PDFs** with **their submitted source code** to ask line-specific execution questions, evaluate genuine causal reasoning, give Socratic hints without revealing solution code, and adaptively target weak concepts in **English** or **தமிழ் (Tamil)**.

---

## Core Differentiators & Guardrails

- **Source-Grounded (Real Page Citations):** Extracts PDF text page-by-page using PyMuPDF, chunks while preserving `(document_id, chunk_id, page_number)`, indexes vectors with Gemini embeddings (or local deterministic TF-IDF/n-gram fallback when offline), and verifies every LLM citation against retrieved chunks. Uncovered concepts are explicitly disclosed.
- **Code-Grounded (Actual Numbered Lines):** Targets verified non-blank line numbers in Monaco Editor and highlights the active target line in-place.
- **History-Grounded (Adaptive Mastery):** Tracks concept mastery (`MASTERED +25`, `PARTIAL +5`, `MISCONCEPTION -15`) in SQLite and prioritizes weak concepts (`< 70%`) in future viva questions.
- **Socratic (Never Spoils Code):** Guides students with Socratic questions when `PARTIAL` or `MISCONCEPTION`, and strips fenced code solutions so corrected code is never handed out.
- **Execution Replay (Predict Before Reveal):** Interactive variable-tracing walkthrough where students predict `variables_after` before seeing the transition explanation—using validated deterministic scenarios or explicitly labeled static AI analysis (untrusted student code is **never** executed on the server).
- **Prompt-Injection Defense:** Untrusted student answers, code, and PDF chunks are sanitized and isolated inside `<untrusted_*>` delimiters, with deterministic overrides against instruction-hijack attempts.

---

## Architecture Diagram

```mermaid
flowchart LR
    U["Student (React + Vite + Tailwind + Monaco)"] -->|"REST + Multipart PDF"| API["FastAPI Backend + Rate Limiter + CORS"]
    API -->|"PyMuPDF Page Extraction"| RAG["RAG Service (Chunking + Vector Search + Citation Verifier)"]
    API -->|"Context + Weak Concepts + Language (EN/TA)"| VIVA["Viva Generator (Pydantic Schema + Line Validator)"]
    API -->|"Student Reasoning + Expected Points"| EVAL["Answer Evaluator + Socratic Hint Engine"]
    API -->|"Validated Scenarios / Static Analysis"| REPLAY["Execution Replay Service (No Server Code Exec)"]
    RAG & VIVA & EVAL -->|"Structured JSON / Embeddings"| GEM["Gemini API (google-genai)"]
    API -->|"Sessions, Chunks, Questions, Attempts, Mastery"| DB["SQLite Database"]
```

---

## Tech Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Monaco Editor (`@monaco-editor/react`), Lucide Icons
- **Backend:** Python 3.12, FastAPI, Pydantic v2, Pydantic Settings, SQLite
- **PDF & RAG:** PyMuPDF (`pymupdf`), NumPy normalized inner-product vector retrieval + lexical overlap, Gemini Embeddings (`text-embedding-004`) with local deterministic fallback
- **LLM:** Google Gemini API (`google-genai`, structured JSON outputs via `response_schema`)
- **Deployment:** Render (`render.yaml`) for FastAPI backend + Vercel (`frontend/vercel.json`) for React frontend

---

## Local Setup & Environment Instructions

### 1. Configure Environment Variables

Copy `.env.example` to `.env` (or `backend/.env`) and add your Gemini API key:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=text-embedding-004
DATABASE_PATH=./data/codetrace.db
UPLOAD_DIR=./data/uploads
MAX_UPLOAD_MB=10
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
RATE_LIMIT_PER_MINUTE=30
```

Optional fallback providers use their own server-side keys:

```env
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free
AI_PROVIDER_ORDER=gemini,groq,openrouter
AI_PROVIDER_COOLDOWN_SECONDS=300
```

Provider priority is Gemini, Groq, then OpenRouter. Missing keys are skipped.
Retryable provider failures move to the next provider, while authentication
errors and invalid request configuration stop immediately. Quota-limited
providers enter a cooldown and are retried after recovery. Provider keys must
never be placed in `VITE_*` variables or frontend files.

Create provider keys from the provider dashboards:

- Gemini: Google AI Studio
- Groq: Groq Console
- OpenRouter: OpenRouter Keys page

To disable a provider, leave its API-key variable empty. To change provider
priority, update `AI_PROVIDER_ORDER`. The existing Gemini embedding model is
not changed by fallback configuration.

For a public judging deployment, set `ENVIRONMENT=production`,
`DEMO_ACCESS_CODE` to a judge-only value, and list the exact Vercel frontend
origin in `ALLOWED_ORIGINS`. The demo access code is read only by the backend
and must never be placed in `VITE_*` environment variables.

For the frontend, create `frontend/.env` if your backend is not on `http://localhost:8000`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

### 2. Run the Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Generate the sample DSA Binary Search PDF for testing/demoing:

```powershell
.\.venv\Scripts\python.exe scripts\create_demo_pdf.py
```

### 3. Run the Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## REST API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Service health & Gemini key configuration check |
| `POST` | `/api/sessions` | Create study session (`subject`, `assignment`, `programming_language`, `feedback_language`) |
| `GET` | `/api/sessions` | List all sessions |
| `GET` | `/api/sessions/{session_id}` | Full session detail, documents, code, questions, attempts, mastery |
| `GET` | `/api/dashboard/overview` | Aggregate real SQLite metrics and weakest concepts |
| `POST` | `/api/sessions/{session_id}/documents` | Upload PDF, validate header/size, extract pages, chunk & index |
| `POST` | `/api/sessions/{session_id}/code` | Submit source code from Monaco Editor |
| `POST` | `/api/sessions/{session_id}/viva/generate` | Generate 1 line-verified, citation-verified viva question |
| `POST` | `/api/sessions/{session_id}/viva/evaluate` | Evaluate reasoning (`MASTERED`/`PARTIAL`/`MISCONCEPTION`) & update mastery |
| `POST` | `/api/sessions/{session_id}/viva/hint` | Generate Socratic hint without revealing solution code |
| `GET` | `/api/replay/scenarios` | List validated Execution Replay scenarios |
| `GET` | `/api/replay/scenarios/{scenario_id}` | Retrieve step-by-step Execution Replay states |
| `POST` | `/api/replay/analyze` | Static AI trace analysis on submitted code (never executed on server) |

---

## Deployment (Render + Vercel)

1. **Backend (Render):** Push repo to GitHub and create a Blueprint / Web Service using [`render.yaml`](render.yaml). Set `GEMINI_API_KEY` and `ALLOWED_ORIGINS` (your Vercel URL) in Render's environment settings.
2. **Frontend (Vercel):** Import the repository with Root Directory `frontend`, build command `npm run build`, output directory `dist` (uses [`frontend/vercel.json`](frontend/vercel.json)), and set `VITE_API_BASE_URL` to your Render service URL.

---

## Actual Testing Evidence

Verified in this repository using `pytest` and `vite build`:

- **Backend Automated Suite (`cd backend; .\.venv\Scripts\python.exe -m pytest -v`):** **13 passed in 5.33s**
  - `tests/test_health.py`: `/health` endpoint check
  - `tests/test_rag.py`: PyMuPDF page-preserving extraction, vector retrieval, valid/fabricated/page-mismatch citation verification, uncovered concept disclosure (English & Tamil), PDF upload validation (extension, header, 10 MB limit), and prompt-injection detection/sanitization
  - `tests/test_viva_and_eval.py`: Valid & invalid target line rejection, all 3 grading statuses (`MASTERED +25`, `PARTIAL +5`, `MISCONCEPTION -15`), Socratic hint rules, fenced code stripping, prompt-injection override protection, Tamil (`ta`) generation, and missing API key (`503`) handling
  - `tests/test_api_e2e.py`: Full SQLite-backed workflow (create session → upload PDF → submit code → generate question → wrong answer `MISCONCEPTION` → hint endpoint → retry `MASTERED` → weak-concept prioritization → dashboard overview → Execution Replay)
  - `tests/test_api_edge_cases.py`: Burst rate limiting (`429`), invalid PDF upload (`400`), missing API key (`503`), and Tamil end-to-end evaluation (`PARTIAL +5`)
- **Frontend Production Build (`cd frontend; npm run build`):** Succeeded (`1594 modules transformed`).

---

## Three-Minute Demo Script

1. **0:00 – 0:30 | Landing & Problem Statement:** Open CodeTrace (`http://localhost:5173`). Highlight the tagline *"Your code can pass. Can you explain it?"* and why passing test cases without conceptual understanding creates fragile engineers.
2. **0:30 – 1:10 | Session Setup & PDF Grounding:** Click **Start Viva Session**, enter *Data Structures & Algorithms / Binary Search Lab*, choose Python + English (or Tamil), and upload `demo_dsa_binary_search_notes.pdf`. Show PyMuPDF page-level indexing in the **Evidence & Mastery** pane.
3. **1:10 – 2:10 | Monaco Viva, Wrong Answer, Socratic Hint & Retry:** Click **Load Binary Search Sample** → **Submit Code** → **Generate Viva Question**. Show Line 9 (`low = mid + 1`) highlighted in Monaco and verified citation `p.2` on the right. Submit a shallow answer (e.g., *"To make it faster"*), observe **MISCONCEPTION (-15)** and the Socratic hint without any code spoiler. Retry with accurate interval-shrinkage reasoning, observe **MASTERED (+25)** and the mastery bar updating live.
4. **2:10 – 2:50 | Execution Replay (Signature Feature):** Click **Open Execution Replay**, step through `Binary Search Trace`, enter a prediction for `mid` and `low` before clicking **Check Prediction**, and show the transition state reveal.
5. **2:50 – 3:00 | Mastery Dashboard:** Open **Dashboard** to show real persisted SQLite metrics, attempt breakdown, and weak-concept tracking.

---

## AI Tool Usage Disclosure

- **Runtime AI:** CodeTrace integrates Google's Gemini API (`google-genai` SDK) for structured viva generation, reasoning evaluation, Socratic hint generation, static trace analysis, and optional text embeddings (`text-embedding-004`).
- **Development Assistance:** Built with Antigravity AI coding assistance for scaffolding, backend/frontend implementation, and automated test authoring. All tests and production builds were executed directly against the repository code.
#   C o d e T r a c e  
 