"""Score saved model outputs and update results/wer_summary.csv.

Usage:
    python benchmark/score.py self
    python benchmark/score.py slr70 --worst 5

WER (word error rate) = wrong words / words in the reference
CER (character error rate) = the same, counted in letters

Each group's WER is pooled: all its errors divided by all its reference words.
Averaging the per-clip WERs instead would let one bad 3-word clip count as much
as a good 60-word clip.

Only totals are written to results/. --worst prints transcript text on your
screen and never saves it.
"""
import argparse
import sys

import jiwer
import pandas as pd

from datasets_io import OUTPUTS, RESULTS, read_csv, read_manifest
from scoring import normalize

GROUP = ["dataset", "category", "setting", "language", "model"]
SUMMARY = RESULTS / "wer_summary.csv"


def score_clip(reference, hypothesis):
    """Count the errors in one clip. Counts can be added up across clips; rates can't."""
    ref, hyp = normalize(reference), normalize(hypothesis)
    if not ref:
        raise ValueError("the reference is empty after normalizing")
    words, chars = jiwer.process_words(ref, hyp), jiwer.process_characters(ref, hyp)
    return {
        "word_errors": words.substitutions + words.deletions + words.insertions,
        "words": len(ref.split()),
        "char_errors": chars.substitutions + chars.deletions + chars.insertions,
        "chars": len(ref),
    }


def summarize(clips):
    """Add up the counts in each group, then turn them into rates."""
    counts = ["word_errors", "words", "char_errors", "chars", "audio_s", "proc_s"]
    groups = clips.groupby(GROUP, sort=False)
    total = groups[counts].sum()
    return pd.DataFrame({
        "clips": groups.size(),
        "speakers": groups["speaker"].nunique(),
        "words": total["words"],
        "wer": (total["word_errors"] / total["words"]).round(3),
        "cer": (total["char_errors"] / total["chars"]).round(3),
        # below 1.0 means faster than the audio plays
        "proc_s_per_audio_s": (total["proc_s"] / total["audio_s"]).round(3),
    }).reset_index()


def load_scored(dataset):
    """Join the outputs to the manifest and score every clip."""
    path = OUTPUTS / f"{dataset}.csv"
    if not path.exists():
        sys.exit(f"{path} not found. Run this first: python benchmark/run.py {dataset}")
    manifest = {clip["file"]: clip for clip in read_manifest(dataset)}

    rows = []
    for out in read_csv(path):
        clip = manifest.get(out["file"])
        if clip is None:  # removed from the manifest, e.g. someone withdrew consent
            continue
        rows.append({
            "dataset": dataset, **out, **{k: clip[k] for k in ("speaker", "category", "setting", "reference")},
            "audio_s": float(out["audio_s"]), "proc_s": float(out["proc_s"]),
            **score_clip(clip["reference"], out["hypothesis"]),
        })
    if not rows:
        sys.exit(f"None of the clips in {path} are in the manifest any more.")
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("dataset", help="folder name inside data/, e.g. self or slr70")
    p.add_argument("--worst", type=int, default=0, metavar="N", help="also print each model's N worst clips")
    args = p.parse_args()

    clips = load_scored(args.dataset)
    per_model = clips.groupby(["language", "model"])["file"].nunique()
    if per_model.nunique() > 1:
        print("Warning: the models haven't all run on the same clips, so don't compare them yet:")
        print(per_model.to_string(), "\n")

    summary = summarize(clips)
    print(summary.to_string(index=False))

    # Replace this dataset's rows and keep the others, whose audio may be on another machine
    combined = summary
    if SUMMARY.exists():
        old = pd.read_csv(SUMMARY)
        combined = pd.concat([old[old["dataset"] != args.dataset], summary])
    RESULTS.mkdir(exist_ok=True)
    combined.to_csv(SUMMARY, index=False, lineterminator="\n")
    print(f"\nSaved to {SUMMARY}")

    if args.worst:
        clips["wer"] = clips["word_errors"] / clips["words"]
        for (language, model), group in clips.groupby(["language", "model"], sort=False):
            print(f"\n--- {model} ({language}): worst clips ---")
            for _, c in group.nlargest(args.worst, "wer").iterrows():
                print(f"{c['file']}  WER {c['wer']:.2f}\n  said:  {c['reference']}\n  heard: {c['hypothesis']}")


if __name__ == "__main__":
    main()
