# Naija Voice Note Transcriber

Portfolio/learning project: an Android app that transcribes WhatsApp voice notes, built for Nigerian speech (Nigerian-accented English, Pidgin, Yoruba/Igbo/Hausa, code-switching, noisy audio).

## About the developer
200-level Computer Engineering student. Strongest in Python; somewhat familiar with PostgreSQL and React. New to: React Native, audio processing, ML evaluation.

## Stack
- Backend: Python, FastAPI, faster-whisper, ffmpeg
- Database: PostgreSQL
- App: React Native (Expo) + expo-share-intent, development build
- Evaluation: jiwer (WER), pandas

## Repo layout
```
benchmark/   scripts for running models and scoring (Phase 0)
tests/       pytest tests for the scoring code and the API
backend/     FastAPI service (Phase 1)
app/         React Native app (Phase 2)
results/     score tables (CSV) and charts: committed
data/        audio + reference transcripts: NEVER committed
```

## Hard rules
- NEVER commit anything in `data/`, any audio file (.opus, .ogg, .wav, .mp3, .m4a), or any transcript text. Only aggregate scores go in `results/`. Keep `.gitignore` enforcing this.
- Keep everything free / free-tier. No paid APIs.

## How to work with me
- I delegate the coding to you, including the core logic. Deliver it as a pull request that I review.
- Explain the *why* behind code and design choices, especially in areas new to me.
- This is still a learning project: keep the code simple enough for me to explain, and give me steps I can run and test.
- Tell me plainly when my approach is wrong or there's a better way.
- Write clear commit messages.

## Current phase
Phase 0: Benchmark Whisper tiny/base/small on ~20 self-recorded voice notes + a slice of OpenSLR SLR70 (Nigerian English, read aloud). SLR70 replaced AfriSpeech-200, whose access request was never answered. Still to do: score the self-recorded voice notes.

Phase 1 has started alongside it: `backend/` has a working `/transcribe` endpoint that uses `small` until those scores are in. It doesn't use PostgreSQL yet.
