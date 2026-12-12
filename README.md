# CodeTrace — Your Code Can Pass. Can You Explain It?

**Understand → Trace → Explain → Prove**

CodeTrace is an AI-powered programming viva platform that helps students prove they understand the code they write.

Instead of simply checking whether code works, CodeTrace asks students to explain **why it works**.

Students upload their lecture notes or lab PDFs, submit their own source code, and answer AI-generated, line-specific viva questions. Their answers are evaluated for actual conceptual understanding, with personalized Socratic hints and adaptive follow-up questions.

**Our goal:** Move students beyond copying working code towards becoming developers who truly understand it.

---

## The Problem

Students can often submit programs that pass test cases without understanding the underlying logic.

Traditional programming assessments mainly evaluate the output, not the student's reasoning.

CodeTrace addresses this gap by connecting three things:

- **Study material:** What the student was taught.
- **Source code:** What the student actually wrote.
- **Student reasoning:** Whether they understand their implementation.

## How CodeTrace Works

1. **Upload Learning Material** — Add lecture notes, lab manuals, or DSA PDFs.
2. **Submit Your Code** — Work with your own source code in the integrated Monaco Editor.
3. **Face an AI Viva** — Receive questions targeting actual lines of your program.
4. **Explain Your Reasoning** — Answer questions in English or Tamil.
5. **Get Evaluated** — Receive a MASTERED, PARTIAL, or MISCONCEPTION assessment.
6. **Improve Your Understanding** — Receive Socratic hints and practice weaker concepts.
7. **Trace Execution** — Predict variable changes and understand program execution step by step.

---

## What Makes CodeTrace Different?

### 1. Learning-Material Grounding

<sub>AI answers backed by the student's own study material.</sub>

- Extracts PDF content page by page using PyMuPDF.
- Retrieves relevant chunks for each question.
- Preserves document and page references.
- Verifies generated citations against retrieved content.
- Discloses when a concept is not covered by the uploaded material.

### 2. Line-Specific Programming Viva

<sub>Questions about the student's actual implementation.</sub>

- Generates questions targeting specific source-code lines.
- Validates target line numbers.
- Highlights the relevant line in Monaco Editor.
- Focuses on execution, conditions, boundaries, and algorithmic reasoning.

### 3. Socratic Answer Evaluation

<sub>Guidance instead of giving away solutions.</sub>

Every answer receives one of three assessments:

| Result | Score | Meaning |
|---|---:|---|
| MASTERED | +25 | Demonstrates correct understanding |
| PARTIAL | +5 | Shows incomplete understanding |
| MISCONCEPTION | -15 | Contains incorrect reasoning |

Students receive explanations and guiding hints instead of corrected solution code.

### 4. Adaptive Concept Mastery

<sub>The next question responds to previous performance.</sub>

- Tracks understanding of individual concepts.
- Persists attempts and mastery scores in SQLite.
- Identifies weak concepts below 70%.
- Prioritizes weaker topics in subsequent viva questions.

### 5. Execution Replay

<sub>Understand what happens inside the program.</sub>

Students step through execution, predict variable values, and check their predictions before revealing the next transition.

Replay uses validated deterministic scenarios or explicitly labelled static AI analysis.

**Safety:** Student-submitted code is never executed on the backend.

### 6. English & Tamil Support

Students can interact with the viva system in English or Tamil while retaining programming syntax and technical terminology.

### 7. Prompt-Injection Protection

Student code, answers, and uploaded document content are treated as untrusted input. The system includes input sanitization and safeguards against instruction-hijacking attempts.

---

## System Architecture

```mermaid
flowchart TD
    A["Student"] --> B["React + Vite Frontend"]
    B --> C["FastAPI Backend"]

    C --> D["PDF Processing"]
    D --> E["RAG Retrieval + Citation Verification"]

    C --> F["Code Analysis + Line Validation"]
    E --> G["Gemini AI"]
    F --> G

    G --> H["Viva Question Generator"]
    H --> I["Answer Evaluation"]
    I --> J["Socratic Hint Engine"]
    I --> K["Concept Mastery Tracking"]

    C --> L["Execution Replay"]
    C --> M["SQLite Database"]

    K --> M
    H --> B
    J --> B
    L --> B
```

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS |
| Code Editor | Monaco Editor |
| Backend | Python 3.12, FastAPI |
| AI | Google Gemini API |
| RAG | PyMuPDF, NumPy, Vector Retrieval |
| Validation | Pydantic v2 |
| Database | SQLite |
| Deployment | Vercel + Render |

---

## Testing & Verification

CodeTrace includes automated backend and frontend verification.

### Backend Tests

The repository's documented test suite covers:

- PDF extraction and page preservation.
- Citation validation and fabricated citation rejection.
- English and Tamil viva generation and evaluation.
- Valid and invalid source-code line targeting.
- MASTERED, PARTIAL, and MISCONCEPTION classifications.
- Socratic hint restrictions and code-spoiler removal.
- Prompt-injection handling.
- Session creation and complete SQLite-backed workflows.
- Concept mastery and weak-topic prioritization.
- Rate limiting and invalid PDF handling.
- Execution Replay integration.

**Previously recorded result:** 13 backend tests passed in 5.33 seconds.

### Frontend Verification

- Vite production build completed successfully.
- 1,594 modules transformed.

*Update these figures whenever the latest test suite changes.*

---

## Three-Minute Product Demonstration

The following workflow demonstrates CodeTrace's core functionality:

| Time | Demonstration |
|---|---|
| 0:00–0:30 | Introduce CodeTrace and the problem it solves |
| 0:30–1:10 | Create a session and upload study material |
| 1:10–2:10 | Submit code, generate a viva question, demonstrate incorrect and correct answers, and receive Socratic feedback |
| 2:10–2:50 | Demonstrate Execution Replay and variable prediction |
| 2:50–3:00 | Show the mastery dashboard |

**The demonstration uses the actual running application and real interactions.**

---

## Run Locally

### Prerequisites

- Python 3.12
- Node.js
- Gemini API key

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd CodeTrace
```

### 2. Configure the backend

Create `backend/.env`:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_EMBEDDING_MODEL=text-embedding-004
DATABASE_PATH=./data/codetrace.db
UPLOAD_DIR=./data/uploads
MAX_UPLOAD_MB=10
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
RATE_LIMIT_PER_MINUTE=30
```

Optional AI fallback providers can be configured using `GROQ_API_KEY`, `OPENROUTER_API_KEY`, and `AI_PROVIDER_ORDER`.

Never expose provider API keys in frontend files or `VITE_*` environment variables.

### 3. Start the backend

```powershell
cd backend

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 4. Start the frontend

Open another terminal:

```powershell
cd frontend

npm install
npm run dev
```

Open:

`http://localhost:5173`

---

## Deployment

CodeTrace uses a separate frontend and backend deployment.

- **Frontend:** Vercel
- **Backend:** Render

Configure the frontend environment variable:

```env
VITE_API_BASE_URL=https://YOUR_RENDER_BACKEND_URL
```

Configure the backend's `GEMINI_API_KEY` and `ALLOWED_ORIGINS` in Render.

See `render.yaml` and `frontend/vercel.json` for deployment configuration.

---

## AI Usage Disclosure

**Runtime AI:** Google Gemini API powers structured viva generation, answer evaluation, Socratic hints, static trace analysis, and optional embeddings.

**Development Assistance:** Antigravity AI coding assistance was used during development, including scaffolding, implementation, and test authoring.

CodeTrace's functionality is demonstrated through its actual application and backend workflows.

---

## Our Vision

We believe programming education should measure more than whether a program produces the correct output.

A student should be able to explain the logic, predict execution, identify mistakes, and defend their decisions.

**CodeTrace turns programming assessment into a process of understanding.**

**Understand your code. Prove your reasoning. Become a better developer.**
