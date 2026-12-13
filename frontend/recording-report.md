# Noevanta demo recording report

- **Target:** https://codetrace-frontend-one.vercel.app (deployed frontend + production API)
- **PDF used:** demo_dsa_binary_search_notes.pdf (2.6 KB)
- **Browser:** Chromium (Playwright), headed, viewport 1920x1080
- **Video:** C:\Users\abina\OneDrive\Desktop\projects\CodeTrace\frontend\demo-output\page@e1101a16eccbb1d8fe53a95debeaacae.webm
- **Run duration:** 99.2 s
- **Result:** FAILED at generate-study-question: /study/generate returned HTTP 503
- **API calls observed:** 7 (1 with status >= 400)
- **Console errors:** 1

## Scenes completed

- **Scene 1 — Landing page** — deployed app at https://codetrace-frontend-one.vercel.app

## Not demonstrated

- Failure page text: NOEVANTA Home Study Mode Programming Viva Dashboard New Material Execution Replay Data Structures & Algorithms Binary Search Study Mode works with any subject. Programming Viva remains available separately. Language English தமிழ் (Tamil) Programming Viva Delete session All configured AI providers are temporarily unavailable (gemini: 503, groq: 502, openrouter: 502). Please retry shortly. Study material 1 source(s) Upload PDF Paste text demo_dsa_binary_search_notes.pdf PDF · 3p · 3 chunks Topics Refresh All topics (mixed practice) Searching Algorithms & Preconditions p.1 Computer Science · high

## API responses

- POST https://codetrace-3zxz.onrender.com/api/sessions -> 201
- POST https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f/documents -> 201
- PATCH https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f/metadata -> 200
- GET https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f -> 200
- GET https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f/study/reviews -> 200
- GET https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f/study/topics -> 200
- POST https://codetrace-3zxz.onrender.com/api/sessions/cb2f4927-82f/study/generate -> 503

## Console errors

- Failed to load resource: the server responded with a status of 503 ()
