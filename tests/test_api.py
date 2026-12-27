"""Test the API with a fake model, so the tests are fast and need no download."""
import subprocess
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend import audio, main


class FakeModel:
    supported_languages = ["en", "yo"]

    def transcribe(self, samples, language):
        self.language = language
        segments = [SimpleNamespace(text=" hello"), SimpleNamespace(text=" world")]
        return iter(segments), SimpleNamespace(language=language or "yo")


@pytest.fixture
def client():
    main.app.state.model = FakeModel()
    return TestClient(main.app)  # without "with", so lifespan doesn't load the real model


@pytest.fixture
def voice_note(tmp_path):
    """A 2-second beep in the same format as a WhatsApp voice note."""
    path = tmp_path / "note.opus"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=duration=2",
                    "-c:a", "libopus", str(path)], check=True)
    return path.read_bytes()


def send(client, content, **data):
    return client.post("/transcribe", files={"file": ("note.opus", content)}, data=data)


def test_transcribes_opus_as_english_by_default(client, voice_note):
    r = send(client, voice_note)
    assert r.status_code == 200
    body = r.json()
    assert body["text"] == "hello world"
    assert body["language"] == "en"
    assert body["audio_seconds"] == pytest.approx(2, abs=0.1)


def test_auto_lets_whisper_guess(client, voice_note):
    assert send(client, voice_note, language="auto").json()["language"] == "yo"
    assert main.app.state.model.language is None


def test_unknown_language(client, voice_note):
    assert send(client, voice_note, language="pidgin").status_code == 422


@pytest.mark.parametrize("content", [b"", b"this is not audio"])
def test_not_audio(client, content):
    assert send(client, content).status_code == 400


def test_playlist_cannot_open_other_files(client, voice_note, tmp_path):
    (tmp_path / "private.opus").write_bytes(voice_note)
    playlist = f"ffconcat version 1.0\nfile '{tmp_path / 'private.opus'}'\n"
    assert send(client, playlist.encode()).status_code == 400


def test_too_big(client, voice_note, monkeypatch):
    monkeypatch.setattr(main, "MAX_BYTES", 10)
    assert send(client, voice_note).status_code == 413


def test_too_long(client, voice_note, monkeypatch):
    monkeypatch.setattr(audio, "MAX_SECONDS", 1)
    assert send(client, voice_note).status_code == 413
