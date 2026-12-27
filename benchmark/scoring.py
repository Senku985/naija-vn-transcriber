"""Text clean-up shared by the scoring scripts."""
import unicodedata


def normalize(txt: str) -> str:
    """Remove differences that aren't listening mistakes: case, punctuation, spacing.

    Works on Unicode categories instead of string.punctuation, because Whisper
    sometimes writes curly quotes and long dashes, which string.punctuation
    doesn't contain. Tone marks and dotted letters (Yoruba, Igbo) are kept.
    """
    # NFC gives "e + accent" and the single character "é" the same bytes
    txt = unicodedata.normalize("NFC", txt).lower()
    out = []
    for ch in txt:
        category = unicodedata.category(ch)
        if category == "Pd":  # any dash: "well-known" -> "well known"
            out.append(" ")
        elif category[0] in "PS":  # other punctuation and symbols
            continue
        else:
            out.append(ch)
    return " ".join("".join(out).split())
