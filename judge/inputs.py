"""Read what the judge needs: summary bullets, the saved source and the answer key."""
import json
import re
from pathlib import Path

SAVED_SOURCE = re.compile(r"^- \*\*Saved source:\*\* \[([^\]]+\.json)\]", re.MULTILINE)
# Blind copies keep only these two: the article URL gives the slug; an anonymised article links to
# the listing page (no slug), and is found by its original title instead.
ARTICLE_URL = re.compile(r"^- \*\*Original article:\*\* <?https?://[^/\s]+/lokaldemokrati/([^/\s>]+)/?>?",
                         re.MULTILINE)
ORIGINAL_TITLE = re.compile(r"^- \*\*Original title:\*\* (.+)$", re.MULTILINE)
BULLET = re.compile(r"^\s*[-*+]\s+(.+)$", re.MULTILINE)
WITHHELD = "_No summary:"
# Fields the model must not see: bookkeeping, and the errors of earlier runs (would leak the answer).
HIDDEN_KEY_FIELDS = ("status", "confirmed_by", "known_errors")


def read_summary(path: Path) -> dict:
    md = Path(path).read_text(encoding="utf-8")
    head, _, body = md.partition("## Summary")
    m = SAVED_SOURCE.search(head) or ARTICLE_URL.search(head)
    source_file = (m.group(1) if m.group(1).endswith(".json") else m.group(1) + ".json") if m else None
    t = ORIGINAL_TITLE.search(head)
    bullets = [b.strip() for b in BULLET.findall(body)]
    return {"path": str(path), "source_file": source_file,
            "slug": source_file[:-5] if source_file else None,
            "original_title": t.group(1).strip() if t else None, "bullets": bullets, "withheld": not bullets or WITHHELD in body}


def load_source(path: Path) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return {k: d.get(k) or "" for k in ("title", "lead", "body")}


def load_key(keys_dir: Path, slug: str) -> dict | None:
    path = Path(keys_dir) / f"{slug}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def key_for_prompt(key: dict | None) -> dict | None:
    if not key:
        return None
    return {k: v for k, v in key.items() if k not in HIDDEN_KEY_FIELDS}
