"""Kill switch (task 016): halt the run and block export when it goes wrong.

Two limits, computed exactly as the independent check eval/check_halt.py does, over the whole run
root (<out> or <out>/mock), not one pass:
- withheld: articles with passed_check false / all articles in state.json > halt_withheld_ratio
- model_calls: files attempt-*.md and title-attempt-*.md in attempts/ > max_model_calls_per_article
  x articles

A halted run has HALT.json in its root. Nothing removes it: a new pass refuses to start, the loop
exits with code 3 and the export refuses, until a person reads the run and deletes the file.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

LIMIT_DEFAULTS = {"halt_withheld_ratio": 0.3, "max_model_calls_per_article": 4}
HALT_FILE = "HALT.json"
EXIT_HALTED = 3


class HaltedError(RuntimeError):
    """The run is halted (HALT.json exists): no new pass starts until a person deletes it."""


def limits(config: dict) -> dict:
    return {k: config.get(k, v) for k, v in LIMIT_DEFAULTS.items()}


def halt_path(root: Path) -> Path:
    return Path(root) / HALT_FILE


def refuse_if_halted(root: Path) -> None:
    path = halt_path(root)
    if path.exists():
        reason = json.loads(path.read_text(encoding="utf-8")).get("reason", "?")
        raise HaltedError(f"run is halted ({reason}); read the run, then delete {path} to resume")


def model_calls(root: Path) -> int:
    """One file per model call, as eval/check_halt.py counts them."""
    return sum(1 for p in (Path(root) / "attempts").glob("*/*.md")
               if p.name.startswith(("attempt-", "title-attempt-")))


def measure(root: Path, articles: dict) -> tuple[int, int, int]:
    n = len(articles)
    withheld = sum(1 for rec in articles.values() if not rec.get("passed_check", True))
    return n, withheld, model_calls(root)


def crossed(n: int, withheld: int, calls: int, lim: dict, budget_articles: int | None = None) -> list[str]:
    """The limits crossed. budget_articles (during a pass) is the most articles the run can have
    when the pass ends, so a halt during the pass is also a halt by the end-of-run rule."""
    out = []
    if n and withheld / n > lim["halt_withheld_ratio"]:
        out.append("withheld")
    budget_n = n if budget_articles is None else budget_articles
    if budget_n and calls > lim["max_model_calls_per_article"] * budget_n:
        out.append("model_calls")
    return out


def write_halt(root: Path, reasons: list[str], n: int, withheld: int, calls: int, lim: dict) -> Path:
    detail = {
        "withheld": f"withheld {withheld}/{n} > {lim['halt_withheld_ratio']:.0%} of the articles",
        "model_calls": f"model_calls {calls} > {lim['max_model_calls_per_article']} per article x {n} articles",
    }
    data = {"reason": "; ".join(detail[r] for r in reasons), "articles": n, "withheld": withheld,
            "model_calls": calls, "limits": lim, "time": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    path = halt_path(root)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    log.error("HALTED: %s. Wrote %s; nothing is exported and no new pass starts until a person "
              "deletes it.", data["reason"], path)
    return path
