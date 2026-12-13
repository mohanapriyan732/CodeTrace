# 15+ Page PDF Verification

**Status:** PASS for the tested document, in a local environment. Production was not touched.

## Document

- **Title:** *What's in your Petri* (Bugs in Space, Part 2) — NASA / Mission X: Train Like an Astronaut
- **Source:** https://www.nasa.gov/wp-content/uploads/2018/05/microbeactivitypart2-petri.pdf
- **Local file:** `C:\Users\abina\AppData\Local\Temp\opencode\nasa_petri.pdf` (not committed)
- **Actual page count:** 21
- **Extracted text:** 42,383 characters
- **Subject:** Microbiology / space biology (non-CS)

## Environment

- Local FastAPI app through `TestClient`
- Temporary SQLite database and local upload directory
- Real configured AI provider from `backend/.env` (Gemini) for topic extraction, question generation and Ask Material
- Embedding provider reported by the app: `local-tfidf-ngram`
- Timestamp: `2026-12-13T15:57:45Z`
- No production database, Supabase bucket, or deployed app was contacted

## Upload result

- HTTP `201`
- Upload time: **4.78 s**
- Document ID: `03bd2d20-9ea`
- Filename: `nasa_petri.pdf`
- Pages: **21**
- Chunks: **78**
- Topics: **12**
- Detected subject: **Microbiology**
- Detection confidence: **medium**
- Notes: none

The `GET /api/sessions/{id}/study/topics` response returned `topic_status: "ready"`.

## Extracted topics

All page ranges were within 1–21 and had `page_start <= page_end`.

| # | Topic | Pages | Confidence |
|---|---|---|---|
| 1 | Introduction to Microbes and Space Microbiology | 1–2 | high |
| 2 | Pre-lesson Preparation and Safety | 3 | high |
| 3 | Setting Up Petri Dishes and Incubators | 4–5 | high |
| 4 | Sampling and Observing Microbial Life | 6–8 | high |
| 5 | Section 1 | 9 | low |
| 6 | SCIENTIFIC INVESTIGATION RUBRIC | 10 | low |
| 7 | PART 2: Microbial Life Analysis Sheet - sample | 11 | low |
| 8 | Appendix B - Homemade Incubator Designs and Petri Dish Labelling | 12 | low |
| 9 | Student Section | 13 | low |
| 10 | Procedures | 14–15 | low |
| 11 | NP-2015-09-031-JSC Bugs in Space - Student Section | 16 | low |
| 12 | Student reading section | 17 | low |

**Honest observation:** the narrative/educator pages produced coherent high-confidence topics. Worksheet, rubric and student-form pages produced low-confidence, form-like topics. Page ranges were valid, but topic quality on those pages is a real limitation.

## Generated question

The last topic (`Student reading section`, page 17) was deliberately chosen as the least obvious target.

- HTTP `201`
- Generation time: **2.51 s**
- Question ID: `21f0fb82-6e3`
- Concept tag: `microbes`
- Type: `why`
- Difficulty: `intermediate`
- Generation source: `ai`
- Question: *“Why is proper disposal of garbage and maintaining cleanliness emphasized as such an important part of living on the International Space Station (ISS) in relation to microbes?”*

## Verified citation

- Citation document: `nasa_petri.pdf`
- Citation page: **17**
- Chunk: `03bd2d20-9ea_p17_c63`
- `verified: true`
- Quote: *“NASA scientists have reported that some germs on the ISS can increase to a higher number than they do on Earth. Therefore, cleanliness and proper disposal of garbage is an important part of living on the ISS.”*

Independent check: after normalizing whitespace and case, the quoted text **was found on page 17** of the source PDF.

## Ask Material

### Unsupported question

Question: *“What is the orbital period of the fictional planet Noevanta-9?”*

- HTTP `200`
- Time: **1.53 s**
- `refused: true`
- Answer: *“This topic is not covered in your uploaded study material. I cannot verify an answer from this source.”*
- Reason: the material does not mention Noevanta-9
- Citations: **0**
- Evidence coverage: `INSUFFICIENT EVIDENCE`

No citation was invented.

### Supported question

Question: *“Where do microbes live on the International Space Station?”*

- HTTP `200`
- Time: **1.56 s**
- `refused: false`
- Citations: **1**
- Citation page: **1**
- Quote: *“Microbes can also be found aboard the International Space Station (ISS).”*
- `verified: true`
- Evidence coverage: `SUPPORTED`

## Limitations

- This is a local API-level verification, not a test against the deployed Vercel/Render production app.
- Only one 15+ page non-CS PDF was tested.
- Topic extraction quality is mixed on worksheet/form pages (documented above).
- The PDF was downloaded to a temporary directory and is not part of the repository.
- No retrieval thresholds or citation checks were weakened to make this pass.

## Reproduce

```powershell
$tmp = "C:\Users\abina\AppData\Local\Temp\opencode"
Invoke-WebRequest -Uri "https://www.nasa.gov/wp-content/uploads/2018/05/microbeactivitypart2-petri.pdf" -OutFile "$tmp\nasa_petri.pdf" -UseBasicParsing

$env:PYTHONPATH = "C:\Users\abina\OneDrive\Desktop\projects\CodeTrace\backend"
& "C:\Users\abina\OneDrive\Desktop\projects\CodeTrace\backend\.venv\Scripts\python.exe" `
  "C:\Users\abina\OneDrive\Desktop\projects\CodeTrace\backend\scripts\verify_15_page_pdf.py" `
  "$tmp\nasa_petri.pdf" "$tmp\pdf_verify"
```

The verification script (`backend/scripts/verify_15_page_pdf.py`) uses a temporary SQLite database and upload directory. The machine-readable result is written to `$tmp\pdf_verify\verification_result.json`.
