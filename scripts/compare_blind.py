"""Task 015: blind Level 2 scoring of the model comparison.

    python scripts/compare_blind.py make out/compare/small-? out/compare/large-?
        Copies every summary that was not withheld into out/compare/blind/<random id>.md with the
        lines that reveal the model removed, writes the key to out/compare/blind-key.json and an
        empty score sheet to out/compare/blind-scores.csv. Do not open the key until scoring is done.

    (score by hand: fill in blind-scores.csv against the answer keys from task 006)

    python scripts/compare_blind.py reveal
        Joins the scores with the key and prints, per model, mean and range over the runs of
        Level 2 (summaries with no unsupported statement), withheld summaries, articles needing
        2+ attempts and seconds per article, as a Markdown table for docs/model-comparison.md.

Reads run directories the way the harness writes them (<run>/state.json, <run>/summaries/).
Imports nothing from harness/ or eval/.
"""

import csv
import json
import random
import re
import shutil
import string
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean

COMPARE = Path("out/compare")
BLIND = COMPARE / "blind"
KEY = COMPARE / "blind-key.json"
SCORES = COMPARE / "blind-scores.csv"

# Header lines that tell the scorer which model or run wrote the summary.
REVEALING = re.compile(r"^- \*\*(Model|Summarised|Attempts|Check|Saved source|Extracted text):\*\*.*$\n?",
                       re.MULTILINE)
WITHHELD = "_No summary: the automatic summary did not pass the checks"
SCORE_FIELDS = ["blind_id", "article", "level2_pass", "unsupported_deadline_or_body",
                "unsupported_other", "notes"]
LOG_TIME = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ ", re.MULTILINE)


def arm_of(run: Path) -> str:
    """out/compare/small-2 -> small"""
    return run.name.rsplit("-", 1)[0]


def load_state(run: Path) -> dict:
    state = run / "state.json"
    if not state.exists():
        sys.exit(f"no {state}: is {run} a finished run?")
    return json.loads(state.read_text(encoding="utf-8")).get("articles", {})


def make(runs: list[Path]) -> None:
    if KEY.exists():
        sys.exit(f"{KEY} exists already; move it away first so no scores are mixed up")
    if BLIND.exists():
        shutil.rmtree(BLIND)
    BLIND.mkdir(parents=True)
    rng = random.SystemRandom()
    key, rows = {}, []
    for run in runs:
        if run.name.endswith("-perturbed"):
            continue
        for slug, rec in load_state(run).items():
            text = (run / "summaries" / rec["summary_file"]).read_text(encoding="utf-8")
            if WITHHELD in text:
                continue  # counted from state.json at reveal, not scored
            blind_id = "".join(rng.choices(string.ascii_lowercase + string.digits, k=8))
            (BLIND / f"{blind_id}.md").write_text(REVEALING.sub("", text), encoding="utf-8")
            key[blind_id] = {"run": run.name, "arm": arm_of(run), "model": rec.get("model"),
                             "article": slug}
            rows.append({"blind_id": blind_id, "article": slug})
    rng.shuffle(rows)  # sheet order must not follow run order
    KEY.write_text(json.dumps(key, indent=2), encoding="utf-8")
    with SCORES.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=SCORE_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} summaries in {BLIND}/, score sheet {SCORES}, key {KEY} (do not open yet)")


def seconds_per_article(run: Path, n: int) -> float | None:
    log = run / "run.log"
    if not log.exists() or not n:
        return None
    times = LOG_TIME.findall(log.read_text(encoding="utf-8"))
    if len(times) < 2:
        return None
    first, last = (datetime.strptime(t, "%Y-%m-%d %H:%M:%S") for t in (times[0], times[-1]))
    return (last - first).total_seconds() / n


def fmt(values: list[float], digits: int = 1) -> str:
    if not values:
        return "–"
    return f"{mean(values):.{digits}f} ({min(values):.{digits}f}–{max(values):.{digits}f})"


def reveal() -> None:
    key = json.loads(KEY.read_text(encoding="utf-8"))
    with SCORES.open(encoding="utf-8") as f:
        scores = {row["blind_id"]: row for row in csv.DictReader(f)}
    missing = [b for b, s in scores.items() if s["level2_pass"].strip() not in ("0", "1")]
    if missing:
        sys.exit(f"{len(missing)} rows have no level2_pass (0/1) yet, e.g. {missing[0]}")

    runs = sorted({v["run"] for v in key.values()})
    per_arm: dict[str, dict[str, list[float]]] = {}
    models = {}
    for run in runs:
        arm = run.rsplit("-", 1)[0]
        state = load_state(COMPARE / run)
        scored = [b for b, v in key.items() if v["run"] == run]
        models[arm] = next(v["model"] for v in key.values() if v["run"] == run)
        stats = per_arm.setdefault(arm, {k: [] for k in ("pass", "body", "withheld", "retries", "sec")})
        stats["pass"].append(sum(int(scores[b]["level2_pass"]) for b in scored))
        stats["body"].append(sum(int(scores[b]["unsupported_deadline_or_body"] or 0) for b in scored))
        stats["withheld"].append(sum(not r.get("passed_check", True) for r in state.values()))
        stats["retries"].append(sum(r.get("attempts", 1) >= 2 for r in state.values()))
        sec = seconds_per_article(COMPARE / run, len(state))
        if sec is not None:
            stats["sec"].append(sec)

    n = len(load_state(COMPARE / runs[0]))
    print(f"Mean (range) over {max(len(s['pass']) for s in per_arm.values())} runs, {n} articles per run.\n")
    print("| Model | Level 2 pass (of shown) | Unsupported deadline/body | Withheld | 2+ attempts | s/article | Cost |")
    print("|---|---|---|---|---|---|---|")
    for arm, s in per_arm.items():
        print(f"| `{models[arm]}` | {fmt(s['pass'])} | {fmt(s['body'])} | {fmt(s['withheld'])} "
              f"| {fmt(s['retries'])} | {fmt(s['sec'], 0)} | 0 (local) |")


def main(argv: list[str]) -> None:
    if len(argv) >= 2 and argv[0] == "make":
        make([Path(p) for p in argv[1:]])
    elif argv == ["reveal"]:
        reveal()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
