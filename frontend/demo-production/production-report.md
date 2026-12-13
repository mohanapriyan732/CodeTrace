# Noevanta final demo — production report

## 1. Deliverables

| Asset | Path | Size |
|---|---|---:|
| Final narrated video | `frontend/demo-output/noevanta-final-demo.mp4` | 13.12 MB |
| Original recording (untouched) | `frontend/demo-output/noevanta-demo-1080p.webm` | 35.29 MB |
| Voiceover (normalized, as heard in the video) | `frontend/demo-production/voiceover.wav` | 43.92 MB |
| Voiceover (normalized MP3) | `frontend/demo-production/voiceover.mp3` | 5.49 MB |
| Voiceover premaster (pre-loudness, for rebuilds) | `frontend/demo-production/voiceover-premaster.wav` | 21.96 MB |
| Subtitles | `frontend/demo-production/captions.srt` | 64 cues |
| Narration script + timings | `frontend/demo-production/narration.md` | — |
| Narration metadata | `frontend/demo-production/narration.json` | — |
| Build scripts | `frontend/demo-production/build_narration.py`, `render_video.py` | — |

## 2. Voice generation

- **Method:** Microsoft Edge neural TTS through the free `edge-tts` 7.4.2 Python client.
- **Voice:** `en-US-AndrewNeural`.
- **Rate:** `-4%` for every section (the measured, natural pace; no section needed a faster fallback).
- **Credentials:** none. No API key, account, subscription or payment was used. A short test synthesis was made before committing to the voice.
- **Disclosure:** the narration is synthetic. It is not a human recording, and the report does not claim otherwise.

Each of the 19 narration sections was synthesized separately, resampled to 48 kHz mono, and placed on the exact part of the timeline it describes. Word-boundary events returned by the TTS engine were used to build the subtitle cues from the original script text, so captions keep their punctuation and match the spoken timing.

## 3. Edit decisions

- **Footage:** the existing `noevanta-demo-1080p.webm` is the only visual source. Nothing was re-recorded, cropped, zoomed, or reordered.
- **Opening / closing:** 0.5 s fade from black at the start and 0.7 s fade to black over the last frames, plus matching audio fades. No title cards, lower-thirds or fabricated UI were added; the deployed application remains the evidence.
- **Transitions:** hard cuts retained. The recording's cuts follow real route changes, and crossfades would briefly blend two different screens, which risks misrepresenting the product. Restraint was preferred over decoration.
- **Music:** none. A bed was deliberately omitted rather than adding a licensed or synthetic track that could compete with the narration; this also avoids any licensing ambiguity for a public submission.
- **Captions:** soft `mov_text` track embedded in the MP4 plus the external `captions.srt`. They are not burned in, so they never cover the interface.
- **Audio:** EBU R128 loudness normalization to approximately −16 LUFS, AAC-LC 192 kbps, 48 kHz stereo, with a short fade-in and a fade-out that starts after the final word.

## 4. Synchronization map

| Time | Screen | Narration |
|---|---|---|
| 1.2 s | Landing page | Why explanation matters |
| 15.0 s | Session setup / real PDF upload | Any material, read page by page |
| 29.3 s | PDF indexed (3 pages, 3 chunks) | Structured session and page anchors |
| 39.5 s | Study Mode topic map | Topic map and verified pages |
| 53.8 s | Generated O(log n) question | Explain the mechanism |
| 63.5 s | Answer typed and evaluated | Reasoning, not keywords |
| 80.0 s | MASTERED 75/100 | Evidence, not a participation score |
| 91.0 s | Ask Material answer | Sources, verified citations, refusal when absent |
| 106.5 s | Programming Viva workspace | Code-specific viva |
| 119.2 s | Code saved / viva generated | Solution saved, question grounded in the line |
| 127.2 s | Line-4 viva question | Partial credit and precise diagnosis |
| 147.0 s | PARTIAL (+5), 55/100 | Socratic hint, not the answer |
| 160.5 s | Socratic hint visible | The hint's actual question |
| 171.0 s | Corrected answer typed | Overflow risk and safe midpoint |
| 185.2 s | MASTERED (+25), 80/100 | Mastery update and scheduled review |
| 200.5 s | Dashboard | Learning history and spaced repetition |
| 214.2 s | Receipt building | What the receipt records |
| 223.2 s | Receipt populated | Evidence of understanding |
| 233.6 s | Receipt held | Closing line |

Speech totals **162.26 s** across the 239.88 s video; the remaining time is intentional breathing room around real interactions.

## 5. Export specification

| Property | Value |
|---|---|
| Container | MP4 (`+faststart`) |
| Duration | **239.88 s (3:59.88)** |
| Resolution | **1920 × 1080** |
| Frame rate | **25 fps**, 5997 frames |
| Video | H.264 High, yuv420p, BT.709, CRF 18, `preset slow` |
| Audio | AAC-LC, 48 kHz, stereo, 192 kbps |
| Subtitles | `mov_text`, English, soft track |
| Video bitrate | ~327 kb/s (static UI compresses well) |
| Total bitrate | ~458 kb/s |

## 6. Quality assurance results

| Check | Result |
|---|---|
| Full decode | **Clean** — no decode errors across all 5997 frames |
| Duration | 239.88 s, matches the source to the frame |
| Streams | Video + audio + subtitle track all present |
| Loudness | **−16.14 LUFS** integrated, true peak **−4.28 dBFS**, LRA 7.9 |
| Speech boundaries | First speech at 1.46 s; last speech ends 238.45 s; final silence 1.43 s |
| Narration placement | `silencedetect` onsets land within ~0.3 s of every planned section start |
| Subtitles | Stream extract matches `captions.srt`; 64 cues, 1.3 s → 3:58.5 |
| Visual fidelity | SSIM vs source at 55 s, 146 s, 205 s: **0.9988 / 0.9990 / 0.9988** (Y ≈ 0.999) |
| Fades | Opening frame black → visible by 1.2 s; receipt visible at 238.6 s; near-black at 239.7 s |
| Original preserved | SHA-256 `C9F71D52…0224F`, unmodified |
| Final checksum | SHA-256 `6AE88DE0…D923D` |

### Honest QA limitation

This environment has no audio playback device. The narration was **not** listened to by a human during production. Verification was signal-level (decode, loudness, true peak, silence onsets, duration) plus the TTS engine's returned word boundaries, which confirm the audio corresponds to the scripted words. A quick human listen before submission is still recommended.

## 7. Known issue visible in the footage

At the second viva evaluation the source recording shows the verified-source badge changing to **“Not in Notes”**, although the quoted page-2 text is unchanged and the study/ask citations remain verified. The edit does not hide, cut around or otherwise disguise this; it is visible at approximately 2:40–3:15. No feature was fabricated to explain it.

## 8. Reproduction

```powershell
# from the repository root, using the backend virtual environment
cd frontend\demo-production
..\..\backend\.venv\Scripts\python.exe build_narration.py
..\..\backend\.venv\Scripts\python.exe render_video.py
```

`build_narration.py` requires only free Edge TTS network access; `render_video.py` uses the FFmpeg build shipped by `imageio-ffmpeg`. The source WebM is never written to.
