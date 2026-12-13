"""Generate the Noevanta narration track, SRT and script from the real timeline.

Uses Microsoft Edge's free neural TTS (no account, no API key) and mixes each
section onto the exact time window of the screen recording.
"""

import asyncio
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from edge_tts import Communicate
from imageio_ffmpeg import get_ffmpeg_exe

HERE = Path(__file__).resolve().parent
WORK = HERE / "voice"
WORK.mkdir(parents=True, exist_ok=True)
VIDEO_SECONDS = 239.88
FFMPEG = get_ffmpeg_exe()
VOICE = "en-US-AndrewNeural"
SAMPLE_RATE = 48000

# start, latest allowed end, text
SEGMENTS = [
    ("s01", 1.2, 12.8, "Most study tools help you remember answers. Noevanta asks a harder question: can you explain what you've learned? This is learning, made visible."),
    ("s02", 15.0, 28.5, "Start with any material: lecture notes, a textbook chapter, a research paper. Noevanta reads it page by page, so every idea stays tied to its source."),
    ("s03", 29.3, 37.5, "Three pages of Data Structures notes become a structured session, with topics, concepts, and the exact pages they came from."),
    ("s04", 39.5, 52.5, "Instead of a generic quiz, it builds a topic map: searching algorithms, midpoint calculation, and the off-by-one errors students actually get wrong. Every topic is anchored to a verified page."),
    ("s05", 53.8, 62.0, "Then it asks you to explain the mechanism: why binary search is logarithmic, not simply what its complexity is."),
    ("s06", 63.5, 78.5, "Your answer is evaluated on reasoning, not keywords. Noevanta checks whether you explained how the search interval halves, and where the explanation is still incomplete."),
    ("s07", 80.0, 89.8, "Seventy-five out of one hundred: mastered, with the exact reasoning that earned it. That is evidence, not a participation score."),
    ("s08", 91.0, 104.5, "You can also question the material directly. Answers stay inside your sources, citations are checked against the page, and when something is not covered, Noevanta says so instead of guessing."),
    ("s09", 106.5, 125.8, "The same discipline applies to code. In Programming Viva, Noevanta reads the submitted solution, targets the exact line that matters, and asks you to defend that decision."),
    ("s09b", 119.2, 125.8, "It saves the solution, then generates a question grounded in the submitted line."),
    ("s10", 127.2, 145.8, "A vague answer earns partial credit and a precise diagnosis: you said it returns the middle value, but you never explained integer overflow. That is the difference between grading an answer and teaching a student."),
    ("s11", 147.0, 159.5, "Stuck? The hint does not reveal the solution. It asks a Socratic question, so you find the missing idea yourself."),
    ("s12", 160.5, 170.5, "It asks: what happens when low and high are both very large? That question surfaces the overflow risk without giving the answer away."),
    ("s13", 171.0, 184.2, "The corrected explanation now names the overflow risk and the safe midpoint. The reasoning is complete."),
    ("s14", 185.2, 198.5, "Mastery rises to eighty. The attempt is recorded, and the concept is scheduled to return at the right moment, not at random."),
    ("s15", 200.5, 213.0, "The dashboard turns those moments into a learning history: sessions, attempts, mastery by concept, and the reviews that deserve attention next."),
    ("s16", 214.2, 222.2, "Finally, the Understanding Receipt: what you demonstrated, what you missed, and the sources behind it."),
    ("s17", 223.2, 233.0, "Not completion. Not time spent. Evidence of understanding, traceable to your own material, and ready to share."),
    ("s18", 233.6, 239.2, "Noevanta: learn, understand, master. In any subject."),
]

RATES = [-4, -1, 2, 5, 8]


async def synth(text: str, rate: int, raw_audio: Path):
    """Return word boundaries from Edge TTS and write the mp3 stream."""
    communicate = Communicate(
        text,
        VOICE,
        rate=f"{rate:+d}%",
        boundary="WordBoundary",
    )
    audio = bytearray()
    words = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            words.append(
                {
                    "text": chunk["text"],
                    "offset": chunk["offset"] / 10_000_000,
                    "duration": chunk["duration"] / 10_000_000,
                }
            )
    raw_audio.write_bytes(bytes(audio))
    return words


def resample(raw_audio: Path, out_wav: Path):
    subprocess.run(
        [
            FFMPEG,
            "-hide_banner",
            "-v",
            "error",
            "-y",
            "-i",
            str(raw_audio),
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
    )


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as handle:
        frames = handle.readframes(handle.getnframes())
    return np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0


def srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_cues(entries):
    cues = []

    def norm(token: str) -> str:
        return re.sub(r"[^a-z0-9']", "", token.lower())

    for entry in entries:
        boundaries = entry["words"]
        tokens = re.findall(r"\S+", entry["text"])
        aligned = []
        cursor = 0
        for token in tokens:
            target = norm(token)
            match = None
            for lookahead in range(cursor, min(cursor + 4, len(boundaries))):
                if norm(boundaries[lookahead]["text"]) == target:
                    match = lookahead
                    break
            if match is None and cursor < len(boundaries):
                match = cursor
            if match is None:
                continue
            word = boundaries[match]
            aligned.append({"text": token, "start": word["offset"], "duration": word["duration"]})
            cursor = match + 1

        current = []

        def flush():
            if not current:
                return
            text = " ".join(w["text"] for w in current).strip()
            text = re.sub(r"\s+([,.;:!?])", r"\1", text)
            if not text:
                current.clear()
                return
            start = entry["start"] + current[0]["start"]
            end = entry["start"] + current[-1]["start"] + current[-1]["duration"] + 0.12
            cues.append({"start": start, "end": min(end, VIDEO_SECONDS - 0.1), "text": text})
            current.clear()

        for word in aligned:
            current.append(word)
            span = current[-1]["start"] + current[-1]["duration"] - current[0]["start"]
            chars = len(" ".join(w["text"] for w in current))
            ends_sentence = re.search(r"[.!?]$", word["text"]) is not None
            if len(current) >= 9 or chars >= 64 or span >= 4.6 or ends_sentence:
                flush()
        flush()

    cues.sort(key=lambda cue: cue["start"])
    for index, cue in enumerate(cues):
        if index:
            cue["start"] = max(cue["start"], cues[index - 1]["end"] + 0.04)
        if cue["end"] - cue["start"] < 0.9:
            cue["end"] = cue["start"] + 0.9
    return cues


async def main():
    timeline = np.zeros(int(VIDEO_SECONDS * SAMPLE_RATE), dtype=np.float32)
    entries = []

    for seg_id, start, latest_end, text in SEGMENTS:
        chosen = None
        for rate in RATES:
            raw = WORK / f"{seg_id}-raw.mp3"
            wav = WORK / f"{seg_id}.wav"
            words = await synth(text, rate, raw)
            resample(raw, wav)
            duration = wav_duration(wav)
            if start + duration <= latest_end:
                chosen = (rate, wav, duration, words)
                break
            print(f"{seg_id}: rate {rate:+d}% -> {duration:.2f}s does not fit window")
        if chosen is None:
            raise SystemExit(f"{seg_id}: narration does not fit its window even at {RATES[-1]:+d}%")

        rate, wav, duration, words = chosen
        audio = read_wav(wav)
        fade = int(0.015 * SAMPLE_RATE)
        if len(audio) > 2 * fade:
            audio[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
            audio[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        offset = int(round(start * SAMPLE_RATE))
        end = offset + len(audio)
        if end > len(timeline):
            raise SystemExit(f"{seg_id}: audio exceeds the video")
        timeline[offset:end] += audio

        entries.append(
            {
                "id": seg_id,
                "start": start,
                "end": start + duration,
                "duration": round(duration, 3),
                "rate": rate,
                "text": text,
                "words": words,
            }
        )
        print(f"{seg_id}: start {start:6.2f}s  dur {duration:5.2f}s  ends {start + duration:6.2f}s  rate {rate:+d}%")

    peak = float(np.max(np.abs(timeline))) or 1.0
    timeline *= 0.89 / peak
    pcm = np.clip(timeline * 32767.0, -32768, 32767).astype("<i2")

    master = HERE / "voiceover-premaster.wav"
    with wave.open(str(master), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(pcm.tobytes())

    cues = build_cues(entries)
    srt_lines = []
    for index, cue in enumerate(cues, start=1):
        srt_lines.append(f"{index}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['text']}\n")
    (HERE / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    script_lines = [
        "# Noevanta — final narration script",
        "",
        f"Voice: {VOICE} (Microsoft Edge neural TTS, free tier, rate adjusted per section)",
        f"Total video: {VIDEO_SECONDS:.2f}s",
        "",
        "| Start | End | Section | Words |",
        "|---:|---:|---|---:|",
    ]
    for entry in entries:
        script_lines.append(
            f"| {entry['start']:.1f}s | {entry['end']:.1f}s | {entry['id']} | {len(entry['text'].split())} |"
        )
    script_lines.append("")
    for entry in entries:
        script_lines.append(f"## {entry['id']} — {entry['start']:.1f}s")
        script_lines.append("")
        script_lines.append(entry["text"])
        script_lines.append("")
    (HERE / "narration.md").write_text("\n".join(script_lines), encoding="utf-8")

    meta = {
        "voice": VOICE,
        "video_seconds": VIDEO_SECONDS,
        "sample_rate": SAMPLE_RATE,
        "segments": [{k: v for k, v in e.items() if k != "words"} for e in entries],
        "cue_count": len(cues),
        "speech_seconds": round(sum(e["duration"] for e in entries), 2),
        "last_speech_end": round(max(e["end"] for e in entries), 2),
    }
    (HERE / "narration.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\nmaster: {master}")
    print(f"speech: {meta['speech_seconds']}s, last end {meta['last_speech_end']}s, cues {len(cues)}")


if __name__ == "__main__":
    asyncio.run(main())
