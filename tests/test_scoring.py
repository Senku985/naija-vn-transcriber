"""Run with: python -m pytest

All sentences here are made up for the tests. Never paste real transcripts in.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmark"))

from fetch_slr70 import pick, speaker_of  # noqa: E402
from score import score_clip, summarize  # noqa: E402
from scoring import normalize  # noqa: E402


@pytest.mark.parametrize("raw, expected", [
    ("Hello,  WORLD!", "hello world"),
    ("well-known", "well known"),
    ("wait \u2014 what?", "wait what"),
    ("don\u2019t", "dont"),  # a curly apostrophe must match a straight one
    ("don't", "dont"),
    ("\u1eb8 k\u00e1\u00e0b\u1ecd\u0300", "\u1eb9 k\u00e1\u00e0b\u1ecd\u0300"),  # Yoruba marks survive
    ("e\u0301", "\u00e9"),  # two ways of typing the same letter
])
def test_normalize(raw, expected):
    assert normalize(raw) == expected


def test_score_clip_counts_each_kind_of_error():
    # "abeg" -> "a beg" is 1 substitution + 1 insertion, and "here" is 1 deletion
    s = score_clip("abeg come here now", "a beg come now")
    assert (s["word_errors"], s["words"]) == (3, 4)


def test_empty_output_counts_every_word_as_wrong():
    s = score_clip("one two three", "")
    assert s["word_errors"] == s["words"] == 3


def test_summary_pools_errors_instead_of_averaging_clips():
    base = {"dataset": "d", "category": "c", "setting": "s", "language": "en", "model": "tiny",
            "char_errors": 0, "chars": 10, "audio_s": 10.0, "proc_s": 5.0}
    clips = pd.DataFrame([
        {**base, "speaker": "s01", "word_errors": 2, "words": 2},   # 100% wrong, but short
        {**base, "speaker": "s02", "word_errors": 0, "words": 18},  # perfect and long
    ])
    row = summarize(clips).iloc[0]
    assert row["wer"] == 0.1  # averaging the clips would say 0.5
    assert row["proc_s_per_audio_s"] == 0.5
    assert (row["clips"], row["speakers"]) == (2, 2)


def test_pick_spreads_clips_across_speakers():
    import random
    rows = [(f"ngf_{spk}_{i}", "text") for spk, count in (("1", 50), ("2", 3), ("3", 3)) for i in range(count)]
    picked = pick(rows, 6, random.Random(0))
    speakers = [speaker_of(clip_id) for clip_id, _ in picked]
    assert sorted(speakers) == ["ngf_1"] * 2 + ["ngf_2"] * 2 + ["ngf_3"] * 2
