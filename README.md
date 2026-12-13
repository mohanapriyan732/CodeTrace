# Noevanta — Grounded Study Mode + Programming Viva

**Understand → Practise → Explain → Prove**

Live application: **https://codetrace-frontend-one.vercel.app**

Demo video: **[Watch the narrated walkthrough](frontend/demo-output/noevanta-final-demo.mp4)** (3:59, 1920×1080, English captions).

Noevanta is an AI-for-Learning platform that turns a learner's own study material into evidence-backed practice. Upload a PDF or paste text in any subject, review the extracted topic map, answer Socratic questions, and see exactly which reasoning is correct, missing or wrong. The original programming viva remains available for code understanding, line-specific questioning and Execution Replay.

The central rule is simple: **if Noevanta presents something as supported by your material, the server has verified the quote and page against the stored source.**

## Demo

**[Watch the narrated demo →](frontend/demo-output/noevanta-final-demo.mp4)** (3:59 · 1920×1080 · H.264/AAC · English captions)

The recording follows one real session on the deployed application: a three-page Data Structures PDF is uploaded and indexed, a grounded question is generated and evaluated, the material is queried directly, a Programming Viva answer is diagnosed, hinted and repaired, and the final Understanding Receipt is opened. No UI was mocked or recreated. Narration is synthetic (Microsoft Edge neural TTS); the script, subtitles and full QA record are in [`frontend/demo-production/`](frontend/demo-production/).

| Study Mode | Programming Viva | Understanding Receipt |
|---|---|---|
| ![Study Mode topic map](frontend/screenshots/04-study-mode.png) | ![Programming Viva question](frontend/screenshots/10-viva-question.png) | ![Understanding Receipt](frontend/screenshots/17-understanding-receipt.png) |

## Brand

**Noevanta** means *beyond information, understanding*. The supplied master artwork lives in `frontend/src/assets/brand/`. The UI renders it as the transparent, scalable `NoevantaLogo` SVG component (icon variant in navigation, full curved-text variant on the landing page), using `currentColor` so it works on light and dark surfaces without an image background box. See `frontend/src/assets/brand/README.md`.

Internal identifiers are intentionally retained for compatibility: API routes, the `codetrace_owner_id` cookie, `codetrace.db`, Render/Vercel service names, environment variables and the current deployment URL. Renaming those would risk existing sessions and deployments without improving the product experience.

The visual system (Graphite & Electric Cobalt, light-first with a persisted dark mode) is documented in `docs/brand/NOEVANTA_DESIGN_SYSTEM.md` and implemented through semantic tokens in `frontend/src/styles/noevanta-tokens.css`.

---

## The Problem

Students spend hours re-reading notes and still discover during exams that they only recognise the material. Re-reading is not active recall, and a general chatbot is not a reliable tutor: it may answer from unrelated knowledge, invent citations, or accept a keyword list as an explanation.

Noevanta addresses that gap by combining:

- **The learner's material** as the only source of truth for grounded answers.
- **Understanding-based questions** rather than definition recall.
- **Rubric-based evaluation** of free-text answers.
- **Server-side citation verification** before evidence is displayed.
- **Weak-topic tracking, spaced review and a repair loop** so a wrong answer becomes the next lesson.

## Who It Serves

High-school and university students, programming students, science and humanities students, certification learners and multilingual learners. Study Mode is subject-independent; the material determines the subject, not a hardcoded list.

---

## The Learning Journey

1. **Add material** — upload a PDF or paste plain text.
2. **Extract topics** — the document is chunked page by page and structured into a topic map.
3. **Review the topic map** — titles, concepts, page ranges and confidence are visible and editable.
4. **Choose a mode** — general Study Mode or Programming Viva.
5. **Answer understanding questions** — explain, why, what-if, compare, spot the mistake, apply, predict, analyse.
6. **Receive evidence-backed feedback** — score, correct points, missing points, incorrect claims and source references.
7. **Identify weak concepts** — mastery below 70 is surfaced with next review dates.
8. **Repair misconceptions** — a targeted follow-up question, then a re-evaluation that records whether the misconception was repaired.
9. **Measure improvement** — mastery, attempts, spaced repetition and an Understanding Receipt.

---

## What Makes Noevanta Different

### 1. Material-First Study Mode (no code required)

- Works with PDFs and pasted plain text.
- Subject-independent AI topic extraction with a deterministic fallback.
- Topics are visible, editable and tied to real page ranges.
- Questions are generated from the selected topic, not from unrelated model knowledge.

### 2. Grounding and Citation Firewall

- Retrieval happens before generation; the model receives real chunks with IDs and pages.
- A generated question is only accepted when its quote is an exact substring of the cited chunk and its page matches.
- Every claim-level citation is re-verified server-side; the model's own `verified: true` flag is ignored.
- No quote means no verified citation. No verified evidence means no material-supported claim.
- Unrelated pages are never labelled as covered.

### 3. Honest Refusal for Out-of-Scope Questions

"Ask your material" answers only from verified sources. If the evidence is insufficient, it returns:

> This topic is not covered in your uploaded study material. I cannot verify an answer from this source.

No citation is invented and no unrelated chunk is presented as support.

### 4. Rubric-Based Evaluation

Each question carries expected reasoning, required points, acceptable alternatives and common misconceptions. Deterministic guards prevent a keyword list from earning MASTERED and prevent an off-topic answer from earning positive mastery. A selective second pass challenges thin MASTERED verdicts.

Results use **MASTERED (+25)**, **PARTIAL (+5)** and **MISCONCEPTION (−15)**. Evidence coverage is reported separately as SUPPORTED, PARTIALLY SUPPORTED, EXTERNAL KNOWLEDGE, INCORRECT or INSUFFICIENT EVIDENCE.

### 5. Weak Topics, Dedicated Practice and Spaced Repetition

- Mastery starts at 50 per concept and is bounded 0–100.
- A concept below 70 is weak.
- "Practise all weak topics" and per-concept practice are available in the UI.
- Reviews are scheduled after 1, 3, 7 then 14 days; a misconception resets the interval to 1 day.
- The dashboard explains the mastery formula instead of showing an opaque percentage.

### 6. Misconception Repair Loop

A PARTIAL or MISCONCEPTION result offers a repair follow-up that targets the exact missing reasoning without revealing the answer. The next evaluation records whether the original misconception was repaired.

### 7. Understanding Receipt

A print-friendly summary built only from recorded attempts: concepts practised, demonstrated reasoning, missing reasoning, verified source quotations, strengths, weak concepts and recommended next practice.

### 8. Programming Viva and Execution Replay

- Submit code in Monaco Editor.
- Receive line-specific questions about runtime state, invariants, boundaries and complexity.
- Recent line/concept pairs are avoided to reduce repetition.
- Execution Replay asks the learner to predict variable state before revealing a step.
- **Safety:** submitted code is never executed on the backend.

### 9. English and Tamil

Learners choose the question and feedback language per session. Questions, feedback, hints and receipt recommendations are generated in English or Tamil; technical terms stay in English where translation would reduce clarity. The interface chrome is currently English.

### 10. Spoken Answers and Spaced Repetition

- **Spoken answers:** a small microphone inside the Study Mode and Programming Viva answer fields uses the browser's native Web Speech API (`en-US` / `ta-IN`). Transcripts are appended to the editable answer and never submitted automatically. Audio is not sent to or stored by the backend. Browser support varies; unsupported browsers keep the field fully usable for typing.
- **Spaced repetition:** weak concepts (mastery below 70 or a misconception) are enrolled automatically. Reviews progress **1 day → 3 days → 7 days → mastered**; a failed review resets to Stage 1. The Dashboard shows due and upcoming reviews, stage indicators, countdowns, and a Review Now action that opens a targeted question in the matching Study or Programming Viva flow. The demo fast-forward control is available only outside production unless `ENABLE_REVIEW_DEMO_TOOLS=true`.

### 11. Security and Privacy

- HttpOnly, SameSite owner cookie (Secure + SameSite=None under HTTPS), 7-day expiry.
- Explicit-origin credentialed CORS; wildcard origins are rejected.
- Session ownership filtering on reads, writes, deletion and dashboard queries.
- Upload type, header and size validation (10 MB default).
- Prompt-injection detection, untrusted-content wrapping and tag neutralisation.
- Security headers on API responses.
- Learner-controlled deletion of documents and sessions, including stored files and derived records.

---

## System Architecture

```mermaid
flowchart TD
    A["Learner"] --> B["React + Vite Frontend"]
    B --> C["FastAPI Backend"]

    C --> D["Study Mode"]
    C --> E["Programming Viva"]
    C --> F["Execution Replay"]

    D --> D1["PDF / text ingestion"]
    D1 --> D2["Chunking + page metadata"]
    D2 --> D3["AI topic extraction (heuristic fallback)"]
    D3 --> D4["Retrieval (NumPy cosine + lexical coverage)"]
    D4 --> D5["Grounded question generator"]
    D5 --> D6["Citation firewall"]
    D6 --> D7["Rubric evaluator + selective second pass"]
    D7 --> D8["Mastery, spaced review, repair loop, receipt"]

    E --> E1["Line-targeted question generator"]
    E1 --> E2["Socratic evaluator"]
    E2 --> E3["Weak-concept prioritisation"]

    D8 --> G["SQLite (local) or PostgreSQL (production)"]
    E3 --> G
    F --> G

    D5 --> H["AI providers: Gemini → Groq → OpenRouter"]
    E1 --> H
    D7 --> H
```

### Main API Surface

| Area | Endpoints |
|---|---|
| Sessions | `POST/GET /api/sessions`, `GET/PATCH/DELETE /api/sessions/{id}`, `PATCH /api/sessions/{id}/language` |
| Material | `POST /api/sessions/{id}/documents`, `POST /api/sessions/{id}/documents/text`, `GET /api/sessions/{id}/documents`, `DELETE /api/sessions/{id}/documents/{docId}` |
| Study Mode | `GET /api/sessions/{id}/study/topics`, `POST .../topics/refresh`, `PATCH .../topics/{topicId}`, `POST .../generate`, `POST .../evaluate`, `POST .../repair`, `POST .../ask`, `GET .../reviews`, `GET .../receipt` |
| Programming Viva | `POST /api/sessions/{id}/viva/generate`, `POST .../evaluate`, `POST .../hint` |
| Dashboard / Replay | `GET /api/dashboard/overview`, `GET /api/replay/scenarios`, `POST /api/replay/analyze` |

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS |
| Code Editor | Monaco Editor |
| Backend | Python 3.12, FastAPI |
| AI providers | Google Gemini, Groq, OpenRouter (ordered fallback with cooldowns) |
| Embeddings | Gemini embeddings when configured; deterministic hashed word/character n-gram vectors otherwise |
| Retrieval | NumPy cosine similarity + content-token coverage (no external vector database) |
| Document processing | PyMuPDF for page-preserving PDF extraction |
| Validation | Pydantic v2 |
| Database | SQLite for local development/tests; PostgreSQL (Supabase) for production persistence |
| Material storage | Local uploads in development; private Supabase Storage bucket in production |
| Deployment | Vercel (frontend) + Render free web service (backend) |

---

## Judge Test Procedures

### Test 1 — Sample document

1. Open the live app or `http://localhost:5173`.
2. Click **Start Learning**.
3. Select the bundled sample at the repository root: `demo_dsa_binary_search_notes.pdf` (3 pages, binary search).
4. Choose **C++**, upload the PDF and click **Create session & analyze PDF**.
5. Confirm metadata and choose **Start Study Mode**.
6. Select **All topics (mixed practice)** and generate a question.
7. Answer it (try a weak answer, then a strong one), inspect the verified citation and mastery change.
8. Click **Next question** and repeat for five questions.
9. Open **Weak topics** to see the review schedule.

The programming viva path is the same setup, then **Programming Viva**, load the binary-search sample code, submit and answer.

### Test 2 — Unfamiliar 10–20 page PDF

1. Create a session and upload an unfamiliar text-based PDF (biology, history or computer science).
2. Open Study Mode and inspect the extracted topics and page ranges.
3. Correct a topic title if needed and save it.
4. Generate a question and confirm it is about the uploaded material, not binary search.
5. Confirm the displayed citation page exists in that document.
6. Scanned image-only PDFs return a useful error (OCR is not included).

### Test 3 — Out-of-scope question

1. In Study Mode, open **Ask material**.
2. Ask something absent from the document (for example, "What is the capital of France?" for a biology document).
3. Expect an explicit refusal with **no** verified citation card.

### Test 4 — Language switching

1. In the session header, switch the language from English to **தமிழ் (Tamil)**.
2. Generate a question and answer it.
3. Expect the question, feedback, hint and repair follow-up in Tamil, with technical terms preserved.
4. The UI chrome remains English by design; AI-authored learning content is bilingual.

### Test 5 — Weak-topic detection

1. Generate a question and answer it incorrectly twice (or use the repair follow-up incorrectly).
2. Open **Weak topics**: mastery should fall, the concept should be weak and a next-review date should be shown.
3. Click **Practise** on that concept.
4. Answer the follow-up correctly and confirm mastery rises and the repair is recorded.

---

## Run Locally

### Prerequisites

- Python 3.12
- Node.js
- At least one AI provider key (Gemini, Groq or OpenRouter)

### 1. Clone

```bash
git clone https://github.com/mohanapriyan732/CodeTrace
cd CodeTrace
```

### 2. Configure the backend

Create `backend/.env` (see `.env.example`):

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=text-embedding-004
GROQ_API_KEY=
OPENROUTER_API_KEY=
AI_PROVIDER_ORDER=gemini,groq,openrouter
DATABASE_PATH=./data/codetrace.db
UPLOAD_DIR=./data/uploads
MAX_UPLOAD_MB=10
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
RATE_LIMIT_PER_MINUTE=30
REQUEST_TIMEOUT_SECONDS=30
ENVIRONMENT=development
```

Never expose provider keys in frontend files or `VITE_*` variables.

### 3. Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 4. Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

Use the same hostname for the page and the API (`localhost` with `localhost`, or `127.0.0.1` with `127.0.0.1`). Mixing them makes the owner cookie third-party and sessions will appear not to exist.

---

## Testing

Verified in the current repository:

| Suite | Command | Result |
|---|---|---|
| Backend (unit + API integration) | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | **61 passed** |
| Frontend (routing, brand, speech, API client) | `cd frontend; npm test` | **25 passed** |
| Production build | `cd frontend; npm run build` | **passed** |
| Browser E2E (real AI) | `cd frontend; npx playwright test` | **6 tests: 5 passed, 1 flaky (passed on retry)** |
| Retrieval benchmark | `cd backend; .\.venv\Scripts\python.exe benchmarks\retrieval_benchmark.py` | **Recall@3 1.00 · MRR 0.97 · quote verification 1.00 · refusal 1.00** |

The browser specs intentionally use the real AI and retrieval pipeline. During a free-tier provider outage the UI shows an honest provider error instead of fabricating output, and a spec may need a retry; this is an external-service limitation, not a mocked-away workflow.

The backend suite covers PDF page preservation, citation validation and fabricated-citation rejection, claim-level citation verification, material-only study flow, grounded question rejection, keyword-stuffing and off-topic guards, selective second-pass evaluation, honest refusal, text ingestion, deletion and ownership isolation, spaced-repetition scheduling, repair recording, receipt generation, provider fallback, prompt injection, Tamil output, rate limiting, CORS and health checks.

CI runs backend tests, frontend tests and the production build on every push/PR (`.github/workflows/ci.yml`).

### Retrieval benchmark

`backend/benchmarks/retrieval_benchmark.py` runs 20 questions across five subjects (Computer Science, Biology, Physics, Mathematics and History) using the deterministic local embedding path. It measures Recall@K, MRR, top-1 page accuracy, exact-quote verification and unsupported-question refusal. The measured report and its limitations are in [`docs/evaluation/RETRIEVAL_BENCHMARK.md`](docs/evaluation/RETRIEVAL_BENCHMARK.md).

The answer-evaluation calibration set (`backend/benchmarks/evaluation_calibration.py`) completed 9 of 10 gold cases with 9/9 label agreement and no false MASTERED results; the tenth hit a provider error. This is a small author-labelled set, not proof of general grading accuracy. See [`docs/evaluation/EVALUATION_CALIBRATION.md`](docs/evaluation/EVALUATION_CALIBRATION.md).

### Real-AI verification (unfamiliar material)

A 12-page biology PDF was uploaded through the live local API with the configured AI provider:

- Topic extraction returned **Biology** topics with page ranges (Photosynthesis, Cellular Respiration, Mitosis, Enzymes, DNA Replication, Genetics, Evolution, Homeostasis, Neural Signalling, Ecology) instead of a computer-science label.
- The generated question asked about chlorophyll and light absorption, with a **server-verified p.1 quote** from the biology notes.
- A Tamil question was generated in Tamil script with a verified citation.
- "What is the capital of France?" was **refused** with zero citations; "What role does RuBisCO play?" was answered with a verified p.1 citation.
- The weak concept appeared with a next-review date, and the Understanding Receipt recorded the verified citation.

---

## Deployment

- **Frontend:** Vercel (`frontend/vercel.json` adds SPA rewrites and security headers).
- **Backend:** Render free web service (`render.yaml`).
- **Persistence:** Supabase PostgreSQL + private Supabase Storage.

Set `VITE_API_BASE_URL` to the Render API URL and `ALLOWED_ORIGINS` to the Vercel origin. Configure provider keys and Supabase credentials only in Render.

Required Render variables:

```env
DATABASE_URL=postgresql://...
SUPABASE_URL=https://PROJECT.supabase.co
SUPABASE_SERVICE_ROLE_KEY=server-side-only
SUPABASE_STORAGE_BUCKET=noevanta-materials
```

SQLite and local uploads remain the default for local development when those variables are absent. Production durability requires the Supabase project to be configured and the existing data migrated; see:

- [`docs/deployment/PERSISTENCE.md`](docs/deployment/PERSISTENCE.md)
- [`docs/deployment/SUPABASE_SETUP.md`](docs/deployment/SUPABASE_SETUP.md)
- [`docs/deployment/DATA_MIGRATION.md`](docs/deployment/DATA_MIGRATION.md)

---

## Known Limitations

- No account system; identity is an HttpOnly owner cookie, so clearing cookies loses access to prior sessions.
- Durable production storage requires Supabase PostgreSQL + private Storage to be configured. Without it, the app falls back to local SQLite/uploads, which are ephemeral on Render.
- Original PDFs are stored in Supabase Storage; legacy documents uploaded before the migration may need re-uploading.
- Global UI localization is incomplete: Tamil is supported for AI-generated learning content, the spaced-repetition section and speech recognition, but much of the interface chrome remains English.
- Scanned/image-only PDFs require OCR, which is not included.
- Retrieval is local hashed-embedding + lexical scoring, not a dedicated vector database. The bundled benchmark is small and synthetic, so it is a regression signal rather than proof of accuracy on arbitrary 20-page PDFs.
- AI evaluation is probabilistic; the deterministic guards and second pass reduce but do not eliminate misgrading.

---

## AI Usage Disclosure

**Runtime AI:** AI providers (Gemini, with Groq and OpenRouter fallback) power topic extraction, structured question generation, answer evaluation, hints, repair questions, material Q&A and static replay analysis. Gemini embeddings are used when configured, with a deterministic local fallback.

**Development assistance:** AI coding assistance (Antigravity, OpenCode) was used during development, including scaffolding, implementation and test authoring. All product behaviour described above is exercised through the application and its automated tests.

---

## Vision

Learning should be measured by what a student can explain, apply and repair, not by how many pages they re-read.

Noevanta turns any study material into that measurement: grounded questions, honest feedback, verified evidence and a record of what changed.

**Read less. Prove what you understand.**
