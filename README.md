# Naija Voice Note Transcriber

An Android app that turns WhatsApp voice notes into text, built for how Nigerians actually talk: Nigerian-accented English, Pidgin, Yoruba, Igbo, Hausa, switching between them, and noisy places. WhatsApp's own transcripts support only a few languages, and that gap is why this project exists.

It's a learning project, built in the open and using only free tools.

## Status

| Phase | What | State |
|---|---|---|
| 0. Benchmark | Measure how well Whisper tiny, base and small handle Nigerian speech | **In progress.** Read-aloud English is done; real voice notes are next |
| 1. Pipeline | FastAPI service: audio in, transcript out | **First version works**, using `small` until the voice notes are scored |
| 2. Android app | Share a voice note to the app, then read or copy the transcript | Not started |
| 3. Stretch | On-device transcription, summaries, or translation to English | Not started |

## Results so far

![Word error rate by Whisper model](results/wer_by_model.png)

120 clips of Nigerian English from 31 speakers (12.8 minutes, 1,517 words), taken from [OpenSLR SLR70](https://openslr.org/70/):

| Model | Word error rate | Character error rate | Seconds to process 1 s of audio |
|---|---|---|---|
| tiny | 19.5% | 9.9% | 0.07 |
| base | 14.9% | 7.1% | 0.10 |
| small | **8.6%** | **4.2%** | 0.21 |

**What this shows**

1. **`small` is the most accurate.** It makes fewer than half of `tiny`'s mistakes, and takes about three times as long.
2. **Nigerian names are the hard part.** In the clips each model did worst on, many of the errors are Nigerian names of people and places. All three models tend to swap them for English words that sound similar.
3. **Some errors are only formatting.** Whisper often writes numbers as digits where the reference uses words, and each one counts as wrong. Leaving out the 24 clips that contain numbers, `small` drops from 8.6% to 6.9%.

**What this doesn't show**

- **Nothing about Pidgin, mixed languages or noise.** SLR70 is clean English read from a script. Real voice notes will almost certainly score worse, and they are what the app is for.
- **Speed on other computers.** These times are from a 4-core cloud server with no GPU. Compare the models with each other, but time them again on the machine you'll use.

So the Phase 1 API uses `small` for now. That isn't final until the voice notes are scored, and changing it is one setting.

## How the benchmark works

```mermaid
flowchart LR
    A["Audio + manifest.csv<br/>(private, in data/)"] --> B["run.py<br/>each clip through each model"]
    B --> C["Raw transcripts<br/>(private, in data/outputs/)"]
    C --> D["score.py<br/>compare with what was said"]
    D --> E["wer_summary.csv<br/>(public, in results/)"]
    E --> F["chart.py"]
```

**Word error rate (WER)** is the number of words the model got wrong, missed or added, divided by the number of words actually said. If someone says "abeg come here now" and the model writes "a beg come now", that's 3 errors in 4 words, or 75%.

- **Clean-up first.** Capital letters and punctuation are removed from both texts, because they aren't listening mistakes.
- **Errors are pooled.** All errors are divided by all words. Averaging the clips' scores would let one bad three-word clip count as much as a good sixty-word one.
- **Character error rate (CER)** is reported too. When it's much lower than WER, the model heard roughly the right sounds but wrote the wrong words.
- **The language is set to English.** Whisper has no Pidgin option, and in an early test its language detection mistook Pidgin for Yoruba and produced nonsense.

## Run it yourself

You need Python 3.12 and [ffmpeg](https://ffmpeg.org/download.html) (check with `ffmpeg -version`). On Windows:

```bash
git clone https://github.com/Senku985/naija-vn-transcriber.git
cd naija-vn-transcriber
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

On Mac or Linux, activate with `source .venv/bin/activate` instead.

To repeat the results above:

```bash
python benchmark/fetch_slr70.py     # downloads the same 120 clips (about 70 MB)
python benchmark/run.py slr70       # downloads the models the first time (about 700 MB)
python benchmark/score.py slr70     # updates results/wer_summary.csv
python benchmark/chart.py           # redraws the chart
```

For a quick look at a single file: `python benchmark/try_one.py path/to/audio.opus small en`

### Add your own voice notes

1. Put the audio files in `data/self/`.
2. Create `data/self/manifest.csv` with one row per clip. Put quotes around any text that contains a comma:

   ```csv
   file,speaker,category,setting,reference
   pidgin_quiet_01.opus,me,pidgin,quiet,"exactly what was said, word for word"
   ```

   Whisper is told every clip is English unless you add a `language` column. Use `yo` for Yoruba and `ha` for Hausa. Whisper has no Igbo option.
3. Run `python benchmark/run.py self`, then `python benchmark/score.py self --worst 5` to also see each model's five worst clips.

You can add recordings whenever you like. `run.py` only processes the new ones.

### Start the API

```bash
python -m uvicorn backend.main:app
```

Wait for "Application startup complete", then open <http://127.0.0.1:8000/docs>. Choose **POST /transcribe**, click **Try it out**, pick a voice note and click **Execute**. You get back something like:

```json
{
  "text": "what was said",
  "language": "en",
  "audio_seconds": 4.35,
  "processing_seconds": 1.23,
  "model": "small"
}
```

- **Language:** `en` unless you send another code in `language`. Send `auto` to let Whisper guess.
- **Limits:** 25 MB and 15 minutes per file. Requests are transcribed one at a time, because one already uses several CPU cores.
- **Another model:** set the `WHISPER_MODEL` environment variable to `tiny` or `base` before starting. In PowerShell, that's `$env:WHISPER_MODEL = "tiny"`.
- **Privacy:** the audio is deleted once it has been decoded, and transcripts aren't saved.
- **Only your computer can reach it.** There's no login yet, so don't put it on the internet.
- **Known problem:** Whisper can invent a word or two when a recording is silent.

## Layout

```
benchmark/   fetch_slr70.py, run.py, score.py, chart.py and their helpers
backend/     the FastAPI service
tests/       tests for the scoring and the API (run with: python -m pytest)
results/     score tables and charts
data/        audio and transcripts, kept out of git
```

`app/` will arrive with Phase 2.

## Privacy

Voice notes are personal. Audio and transcripts stay in `data/`, which git ignores, and only total scores are published. Friends' and family's recordings are used only with their written agreement, and speakers are labelled `s01`, `s02` and so on, never by name.

## Credits

- Speech data: [OpenSLR SLR70](https://openslr.org/70/), Crowdsourced high-quality Nigerian English speech, © 2018, 2019 Google, Inc., licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No audio or transcripts from it are in this repo.
- Models: [OpenAI Whisper](https://github.com/openai/whisper), run with [faster-whisper](https://github.com/SYSTRAN/faster-whisper). Scoring: [jiwer](https://github.com/jitsi/jiwer).
