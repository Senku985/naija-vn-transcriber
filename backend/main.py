"""The transcription API.

Run from the repo root:
    python -m uvicorn backend.main:app

Then open http://127.0.0.1:8000/docs to try it in the browser.
"""
import os
import shutil
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from faster_whisper import WhisperModel
from pydantic import BaseModel

from backend.audio import MAX_SECONDS, SAMPLE_RATE, BadAudio, TooLong, decode

MODEL_SIZE = os.environ.get("WHISPER_MODEL", "small")
MAX_BYTES = 25 * 1024 * 1024


@asynccontextmanager
async def lifespan(app):
    # Everything before "yield" runs once, when the server starts. Loading the
    # model takes seconds, so doing it per request would make every request slow.
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found on PATH. Restart your terminal/PyCharm after installing it.")
    app.state.model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    yield


app = FastAPI(title="Naija Voice Note Transcriber", lifespan=lifespan)

# One transcription already uses several CPU cores, so extra requests wait their turn
one_at_a_time = threading.Lock()


class Transcript(BaseModel):
    text: str
    language: str
    audio_seconds: float
    processing_seconds: float
    model: str


@app.get("/health")
def health():
    """Lets the app check that the server is up and the model is loaded."""
    return {"status": "ok", "model": MODEL_SIZE}


# "def" and not "async def": transcribing keeps the CPU busy for seconds. FastAPI
# runs plain functions in a separate thread, so /health still answers meanwhile.
@app.post("/transcribe")
def transcribe(request: Request, file: UploadFile, language: str = Form("en")) -> Transcript:
    """Transcribe one voice note.

    language is a Whisper code such as en, yo or ha, or "auto" to let it guess.
    Pidgin has no code, and "en" works best for it.
    """
    model = request.app.state.model
    if language != "auto" and language not in model.supported_languages:
        raise HTTPException(422, f"Whisper doesn't support the language '{language}'")
    if file.size > MAX_BYTES:
        raise HTTPException(413, f"The file is bigger than {MAX_BYTES // 1024 // 1024} MB")

    # ffmpeg needs a real file, because some formats can't be read as a stream.
    # The folder and the audio in it are deleted as soon as this block ends.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "upload"
        with open(path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        try:
            audio = decode(path)
        except BadAudio:
            raise HTTPException(400, "This file couldn't be read as audio")
        except TooLong:
            raise HTTPException(413, f"The audio is longer than {MAX_SECONDS // 60} minutes")

    with one_at_a_time:
        start = time.perf_counter()
        # Same settings as benchmark/run.py, so the benchmark scores apply here too
        segments, info = model.transcribe(audio, language=None if language == "auto" else language)
        text = " ".join(segment.text.strip() for segment in segments)
        elapsed = time.perf_counter() - start

    return Transcript(
        text=text,
        language=info.language,
        audio_seconds=round(len(audio) / SAMPLE_RATE, 2),
        processing_seconds=round(elapsed, 2),
        model=MODEL_SIZE,
    )
