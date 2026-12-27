"""Transcribe one audio file and print the result. Handy for quick checks.

Usage:
    python benchmark/try_one.py <audio> [tiny|base|small] [language]

Leave the language out to let Whisper guess it.
"""
import sys
import time

from faster_whisper import WhisperModel

from audio import load_audio, require_ffmpeg

if len(sys.argv) < 2:
    sys.exit(__doc__)
require_ffmpeg()

audio = load_audio(sys.argv[1])
model_size = sys.argv[2] if len(sys.argv) > 2 else "tiny"
language = sys.argv[3] if len(sys.argv) > 3 else None  # None = auto-detect

model = WhisperModel(model_size, device="cpu", compute_type="int8")

start = time.perf_counter()
segments, info = model.transcribe(audio, language=language)
# segments is a generator: the real work happens while we loop over it,
# so this line has to be inside the timed part.
text = " ".join(seg.text.strip() for seg in segments)
elapsed = time.perf_counter() - start

print(f"Detected language: {info.language} ({info.language_probability:.0%})")
print(f"Audio: {info.duration:.1f}s | Processing: {elapsed:.1f}s")
print(f"Transcript: {text}")
if info.all_language_probs:
    top3 = sorted(info.all_language_probs, key=lambda x: x[1], reverse=True)[:3]
    print("Top languages:", ", ".join(f"{lang} {p:.0%}" for lang, p in top3))
