"""Run every clip in a dataset through every model and save the raw outputs.

Usage:
    python benchmark/run.py self
    python benchmark/run.py slr70 --models tiny base
    python benchmark/run.py self --language auto

Reads   data/<dataset>/manifest.csv (columns: file,speaker,category,setting,reference)
Writes  data/outputs/<dataset>.csv  (transcript text, so it stays out of git)

It saves after every clip and skips clips that are already done, so you can stop
it with Ctrl+C, or add new recordings to the manifest, and just run it again.
If you replace a clip's audio but keep its name, use --redo.
"""
import argparse
import csv
import time

from faster_whisper import WhisperModel

from audio import SAMPLE_RATE, load_audio, require_ffmpeg
from datasets_io import DATA, OUTPUTS, read_csv, read_manifest

FIELDS = ["file", "model", "language", "detected", "hypothesis", "audio_s", "proc_s"]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset", help="folder name inside data/, e.g. self or slr70")
    p.add_argument("--models", nargs="+", default=["tiny", "base", "small"])
    p.add_argument("--language", default="en",
                   help="Whisper language code, or 'auto' to let it guess (default: en). "
                        "A 'language' column in the manifest overrides this per clip.")
    p.add_argument("--redo", action="store_true", help="ignore saved outputs and start over")
    return p.parse_args()


def main():
    args = parse_args()
    require_ffmpeg()
    clips = read_manifest(args.dataset)

    OUTPUTS.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUTS / f"{args.dataset}.csv"
    if args.redo:
        out_path.unlink(missing_ok=True)
    done = set()
    if out_path.exists():
        done = {(r["file"], r["model"], r["language"]) for r in read_csv(out_path)}
    is_new = not out_path.exists()

    with open(out_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        if is_new:
            writer.writeheader()

        for size in args.models:
            todo = []
            for clip in clips:
                language = clip.get("language") or args.language
                if (clip["file"], size, language) not in done:
                    todo.append((clip, language))
            if not todo:
                print(f"{size}: nothing new to run")
                continue

            # Loading is slow, so do it once per model, not once per clip
            model = WhisperModel(size, device="cpu", compute_type="int8")
            for i, (clip, language) in enumerate(todo, 1):
                audio = load_audio(DATA / args.dataset / clip["file"])
                start = time.perf_counter()
                segments, info = model.transcribe(audio, language=None if language == "auto" else language)
                # segments is a generator: the transcribing happens in this loop
                text = " ".join(seg.text.strip() for seg in segments)
                proc_s = time.perf_counter() - start

                writer.writerow({
                    "file": clip["file"], "model": size, "language": language,
                    "detected": info.language, "hypothesis": text,
                    "audio_s": round(len(audio) / SAMPLE_RATE, 2), "proc_s": round(proc_s, 2),
                })
                f.flush()
                print(f"{size} {i}/{len(todo)}  {clip['file']}  {proc_s:.1f}s", flush=True)

    print(f"Saved to {out_path}. Next: python benchmark/score.py {args.dataset}")


if __name__ == "__main__":
    main()
