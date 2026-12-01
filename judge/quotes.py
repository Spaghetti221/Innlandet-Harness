"""The code check of a judge's quote: it must occur in the source, word for word."""
import re
import unicodedata

MIN_QUOTE = 20  # the same as eval/check_evidence.py (decision 3, tasks/021)

_TABLE = str.maketrans({"“": '"', "”": '"', "„": '"', "«": '"', "»": '"', "‘": "'", "’": "'",
                        "–": "-", "—": "-", " ": " "})


def norm(s: str) -> str:
    """Unicode NFC, quotes, dashes, whitespace and case only; the same rules as eval/_run.py:norm."""
    s = unicodedata.normalize("NFC", s or "").translate(_TABLE)
    return re.sub(r"\s+", " ", s).strip().casefold()


def source_parts(source: dict) -> list[str]:
    return [source.get(k) or "" for k in ("title", "lead", "body")]


def quote_in_source(quote: str, source: dict) -> bool:
    """At least MIN_QUOTE characters after normalisation and inside one of title, lead or body
    (searched separately, so a quote cannot be glued together across two parts)."""
    q = norm(quote)
    return len(q) >= MIN_QUOTE and any(q in norm(p) for p in source_parts(source))
