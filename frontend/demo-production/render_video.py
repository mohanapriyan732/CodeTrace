"""Render the final narrated MP4 from the untouched screen recording."""

import json
import subprocess
from pathlib import Path

from imageio_ffmpeg import get_ffmpeg_exe

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = ROOT / "demo-output" / "noevanta-demo-1080p.webm"
AUDIO = HERE / "voiceover-premaster.wav"
SRT = HERE / "captions.srt"
OUTPUT = ROOT / "demo-output" / "noevanta-final-demo.mp4"
VOICE_WAV = HERE / "voiceover.wav"
MP3 = HERE / "voiceover.mp3"
FFMPEG = get_ffmpeg_exe()
DURATION = 239.88

video_filter = (
    "[0:v]"
    "fade=t=in:st=0:d=0.5,"
    f"fade=t=out:st={DURATION - 0.75:.2f}:d=0.7,"
    "format=yuv420p[v]"
)
audio_filter = (
    "[1:a]"
    "loudnorm=I=-16:TP=-1.5:LRA=11,"
    "afade=t=in:st=0:d=0.35,"
    f"afade=t=out:st={DURATION - 0.9:.2f}:d=0.85,"
    "aresample=48000[a]"
)

# Deliverable voiceover is extracted from the final MP4 after encoding, so it
# carries the same loudness, fades and timing as the video.

command = [
    FFMPEG,
    "-hide_banner",
    "-y",
    "-i", str(SOURCE),
    "-i", str(AUDIO),
    "-i", str(SRT),
    "-filter_complex", f"{video_filter};{audio_filter}",
    "-map", "[v]",
    "-map", "[a]",
    "-map", "2:0",
    "-c:v", "libx264",
    "-preset", "slow",
    "-crf", "18",
    "-profile:v", "high",
    "-level", "4.1",
    "-r", "25",
    "-pix_fmt", "yuv420p",
    "-colorspace", "bt709",
    "-color_primaries", "bt709",
    "-color_trc", "bt709",
    "-c:a", "aac",
    "-b:a", "192k",
    "-ar", "48000",
    "-ac", "2",
    "-c:s", "mov_text",
    "-metadata:s:s:0", "language=eng",
    "-metadata:s:s:0", "title=English",
    "-metadata", "title=Noevanta - Learn. Understand. Master.",
    "-metadata", "comment=Narration generated with Microsoft Edge neural TTS (free tier). Screen recording of the deployed Noevanta app.",
    "-movflags", "+faststart",
    "-t", f"{DURATION:.2f}",
    str(OUTPUT),
]

print("encoding", OUTPUT)
result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
if result.returncode != 0:
    print(result.stderr[-4000:])
    raise SystemExit(result.returncode)

subprocess.run(
    [FFMPEG, "-hide_banner", "-v", "error", "-y", "-i", str(OUTPUT),
     "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(VOICE_WAV)],
    check=True,
)
subprocess.run(
    [FFMPEG, "-hide_banner", "-v", "error", "-y", "-i", str(VOICE_WAV),
     "-c:a", "libmp3lame", "-b:a", "192k", str(MP3)],
    check=True,
)
print("done")
print(json.dumps({"output": str(OUTPUT), "size_mb": round(OUTPUT.stat().st_size / 1_048_576, 2)}))
