"""Turn an uploaded file into the samples Whisper expects.

Like benchmark/audio.py, but stricter: those files are ours, these come from
whoever calls the API.
"""
import subprocess

import numpy as np

SAMPLE_RATE = 16000
MAX_SECONDS = 15 * 60

# The formats voice notes come in. Without this list, ffmpeg would also open
# playlist files, which can point it at other files or web addresses.
FORMATS = "ogg,wav,mp3,mov,aac,amr,flac,matroska"


class BadAudio(Exception):
    """The file can't be read as audio."""


class TooLong(Exception):
    """The audio is longer than MAX_SECONDS."""


def decode(path):
    """Return mono, 16 kHz, float32 samples between -1.0 and 1.0."""
    cmd = [
        "ffmpeg", "-nostdin", "-loglevel", "error",
        "-protocol_whitelist", "file", "-format_whitelist", FORMATS,
        "-i", str(path),
        "-t", str(MAX_SECONDS + 1),  # stop early instead of decoding hours of audio
        "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0 or not result.stdout:
        raise BadAudio
    samples = np.frombuffer(result.stdout, np.int16).astype(np.float32) / 32768.0
    if len(samples) > MAX_SECONDS * SAMPLE_RATE:
        raise TooLong
    return samples
