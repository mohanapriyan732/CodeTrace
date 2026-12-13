# Noevanta demo recording report

## Deliverables

| Item | Value |
|---|---|
| Video | `frontend/demo-output/noevanta-demo-1080p.webm` |
| Duration | **239.88 s (3:59.88)** |
| Resolution | **1920 × 1080**, 25 fps, VP9 (yuv420p) |
| Size | 35.29 MB |
| Playability | Verified: header parsed and frames decoded at 8 s, 55 s, 125 s, 205 s and 235 s |
| Screenshots | `frontend/screenshots/01-landing.png` … `17-understanding-receipt.png` |
| Script | `frontend/demo.js` (headed Chromium, native Playwright video, no mocks) |
| Report | this file |

## Target

- Frontend: https://codetrace-frontend-one.vercel.app
- API: https://codetrace-3zxz.onrender.com (production)
- Backend health at recording time: PostgreSQL ready, Supabase Storage ready, environment `production`, all three AI providers available.
- Auth: anonymous HttpOnly owner cookie. No credentials used or printed.

## Recording configuration

- Chromium via Playwright 1.66, **headed**, slow-motion 120 ms.
- Viewport and video: 1920 × 1080, 25 fps.
- Native Playwright WebM recording; no `page.route()`, no mocked APIs, no altered responses, no source changes.
- Every step waited on a real HTTP response or a visible UI change; AI steps used long timeouts, not fixed sleeps.

## Scenes completed

1. **Landing page** — real deployed app, hero held ~8 s.
2. **Document-based learning**
   - Real upload of `demo_dsa_binary_search_notes.pdf`: `PDF indexed (3 pages, 3 chunks)`.
   - Topic map extracted: Searching Algorithms & Preconditions (p.1), Midpoint Calculation & Loop Termination (p.2), Common Off-by-One Misconceptions (p.3).
   - Question generated: *"Why does Binary Search achieve a time complexity of O(log n) compared to linear search?"* with verified citation from page 1.
   - Answer evaluated: **MASTERED (75/100)**, reasoning checks shown.
   - "Ask material" answered from the PDF with verified page-2 evidence.
3. **AI-powered viva**
   - Loaded the Binary Search sample, submitted code, generated a line-4 viva question (midpoint overflow).
   - Deliberately incomplete answer → real **PARTIAL (+5), 55/100**, with missing-reasoning checks.
   - Requested and displayed the real **Socratic hint**.
   - Corrected answer → **MASTERED (+25), 80/100**.
   - Microphone control shown (not dictated — see limitations).
4. **Dashboard** — live metrics: 1 session, 1 indexed material, 2 viva attempts, 1 study answer, 77.5% average mastery; session history; spaced-repetition queue with `midpoint-calculation` upcoming.
5. **Understanding Receipt** — 1 study attempt, 2 viva attempts, 2 concepts, 1 verified source, strengths and next-practice guidance.

## Features demonstrated

- Real PDF ingestion with page-level citations.
- Topic extraction and topic map.
- Material-grounded question generation.
- Answer evaluation with status, mastery delta, and reasoning checks.
- Grounded "Ask material" Q&A with a verified source card.
- Programming viva: code submission, line-targeted questioning, Socratic hint, re-evaluation.
- Dashboard metrics, session history, concept mastery and spaced repetition.
- Understanding Receipt.
- Speech control present in the answer box (not exercised).

## Not demonstrated / limitations

- **Spoken answers:** the real microphone button is visible and was hovered, but dictation was not exercised because Playwright cannot supply live microphone audio. No permission prompt was triggered.
- **Execution Replay:** link visible, not opened; not required by the five scenes.
- **MP4 export:** the Playwright-bundled FFmpeg contains only the VP9 encoder and cannot produce H.264/AAC. The delivered file is the native WebM recording, which plays in Chrome, Edge and Firefox.
- **Viva citation badge observation:** the verified-source card showed a green *Verified* badge before the corrected answer, then an amber *Not in Notes* badge afterwards, while the quoted page-2 text was unchanged and the study/ask citations stayed verified. Recorded as observed product behaviour; it was not staged or hidden.

## Runtime evidence

- **API calls observed:** 33, **0 with status ≥ 400**.
- **Console errors:** 0.
- **Page errors:** 0.
- Key responses: `POST /study/generate → 201`, `POST /study/evaluate → 200`, `POST /study/ask → 200`, `POST /viva/generate → 201`, `POST /viva/evaluate → 200` (twice), `POST /viva/hint → 200`, `GET /dashboard/overview → 200`, `GET /study/receipt → 200`.

## Earlier attempts (not the final video)

- Attempt 1 stopped honestly at question generation: production AI returned `503` because all providers were down (`gemini: 503, groq: 502, openrouter: 502`). Video: `page@e1101a16….webm`.
- Attempt 2 was stopped by the user to change the AI key, mid-way through the grounded Q&A. Video: `page@fa268b45….webm`.
- Attempt 3 hit a recorder selector bug (the tab is labelled "Ask material"); fixed and re-run. Video: `page@4b2f20b6….webm`.
- These three files were left in `demo-output/` for audit and are **not** the deliverable.

## Data created

The run created one anonymous production session (subject "Data Structures & Algorithms", topic "Binary Search") containing the uploaded PDF, one study attempt, two viva attempts, mastery records and one review item. This was approved in advance; nothing was deleted or modified outside that session.
