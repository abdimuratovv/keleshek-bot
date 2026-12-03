"""Name normalisation and validation (pure)."""
import re
import unicodedata

_APOSTROPHES = "ʻ’‘ʼ`"
_APOSTROPHE_TABLE = {ord(c): "'" for c in _APOSTROPHES}
_SPLIT = re.compile(r"([ \-])")


def normalize_name(raw: str) -> str | None:
    text = unicodedata.normalize("NFC", raw)
    text = " ".join(text.split())
    text = text.translate(_APOSTROPHE_TABLE)
    if not 2 <= len(text) <= 40:
        return None
    if any(not (ch.isalpha() or ch in " -'") for ch in text):
        return None
    if sum(ch.isalpha() for ch in text) < 2:
        return None
    if text[0] in "-'" or text[-1] in "-'":
        return None
    parts = _SPLIT.split(text)
    return "".join(p if p in (" ", "-") or not p else p[0].upper() + p[1:].lower() for p in parts)
