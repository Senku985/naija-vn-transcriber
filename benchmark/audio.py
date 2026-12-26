"""Decode audio the same way in every script."""
import shutil
import subprocess
import sys

import numpy as np

SAMPLE_RATE = 16000  # Whisper was trained on 16 kHz audio


def require_ffmpeg():
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found on PATH. Restart your terminal/PyCharm after installing it.")


def load_audio(path):
    """Decode any audio file to the format Whisper expects:
    mono, 16 kHz, float32 samples between -1.0 and 1.0."""
    cmd = [
        "ffmpeg", "-nostdin",
        "-i", str(path),          # input file (.opus, .wav, .mp3, anything)
        "-f", "s16le",            # output raw 16-bit integers, no file header
        "-ac", "1",               # 1 channel (mono)
        "-ar", str(SAMPLE_RATE),  # resample to 16,000 samples per second
        "-",                      # write to stdout instead of a file
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    # 16-bit ints range from -32768 to 32767; dividing scales them to -1..1
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
