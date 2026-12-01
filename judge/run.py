"""Score summaries with the Level 2 judge and write judge-scores.csv (tasks/021).

    python -m judge.run --blind <dir> --out <file>          every <id>.md in a blind folder
    python -m judge.run --run out/run7 --out <file>         every summary of a harness run

Options: --mode one|two, --votes 1|3 (3 needs --mode two), --think on|off, --only <slug or id>...,
--sources <dir>... (where to find <slug>.json; default: <run>/source, the sibling runs of a blind
folder, then fixtures/hamar_news/*), --keys eval/keys, --details <file.jsonl>.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

from .core import aggregate, judge_summary
from .inputs import load_key, load_source, read_summary
from .model import DEFAULT_MODEL, OllamaModel
from .quotes import norm

REPO = Path(__file__).resolve().parent.parent
COLUMNS = ["blind_id", "article", "level2_pass", "unsupported_deadline_or_body", "unsupported_other",
           "judge_uncertain", "notes"]


def summary_files(args) -> list[Path]:
    if args.blind:
        return sorted(Path(args.blind).glob("*.md"))
    return sorted(p for p in (Path(args.run) / "summaries").glob("*.md") if p.name != "INDEX.md")


def source_dirs(args) -> list[Path]:
    dirs = [Path(d) for d in args.sources or []]
    if args.run:
        dirs.append(Path(args.run) / "source")
    if args.blind:
        dirs += sorted(d / "source" for d in Path(args.blind).parent.iterdir() if (d / "source").is_dir())
    dirs += sorted(d for d in (REPO / "fixtures" / "hamar_news").iterdir() if d.is_dir())
    return dirs


def find_source(summary: dict, dirs: list[Path]) -> Path | None:
    """By file name; for an anonymised article (no slug in its URL) by its original title."""
    name = summary.get("source_file")
    if name:
        return next((d / name for d in dirs if (d / name).exists()), None)
    title = norm(summary.get("original_title") or "")
    if not title:
        return None
    for d in dirs:
        for f in sorted(d.glob("*.json")):
            try:
                if norm(json.loads(f.read_text(encoding="utf-8")).get("title", "")) == title:
                    return f
            except (json.JSONDecodeError, AttributeError):
                continue
    return None


def score(paths, model, args, details=None) -> list[dict]:
    dirs = source_dirs(args)
    rows = []
    for path in paths:
        s = read_summary(path)
        row = {"blind_id": path.stem, "article": s["slug"] or ""}
        if s["withheld"]:
            row.update(level2_pass="", unsupported_deadline_or_body="", unsupported_other="",
                       judge_uncertain="", notes="withheld")
            rows.append(row)
            continue
        src_path = find_source(s, dirs)
        if src_path is None:
            raise SystemExit(f"{path}: source {s['source_file'] or s['original_title']} not found")
        row["article"] = s["slug"] or src_path.stem
        n_stats = len(getattr(model, "stats", []))
        t0 = time.monotonic()
        res = judge_summary(model, s["bullets"], load_source(src_path), load_key(args.keys, src_path.stem),
                            mode=args.mode, votes=args.votes)
        seconds = round(time.monotonic() - t0, 1)
        row.update(aggregate(res))
        rows.append(row)
        print(f"{path.stem}: pass={row['level2_pass']} body={row['unsupported_deadline_or_body']} "
              f"other={row['unsupported_other']} uncertain={row['judge_uncertain']} "
              f"calls={res['calls']} {seconds}s", flush=True)
        if details is not None:
            details.write(json.dumps({"id": path.stem, "article": s["slug"], "source": str(src_path),
                                      "bullets": s["bullets"], "seconds": seconds, **res,
                                      "think": args.think, "model": args.model,
                                      "call_stats": getattr(model, "stats", [])[n_stats:]},
                                     ensure_ascii=False) + "\n")
            details.flush()
    return rows


def write_csv(rows: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)


def parse_args(argv=None):
    ap = argparse.ArgumentParser(prog="python -m judge.run")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--blind", help="folder of <id>.md blind copies")
    src.add_argument("--run", help="a harness run folder (summaries/, source/)")
    ap.add_argument("--out", required=True, help="judge-scores.csv to write")
    ap.add_argument("--only", nargs="*", help="only these summary ids or article slugs")
    ap.add_argument("--sources", nargs="*")
    ap.add_argument("--keys", default=str(REPO / "eval" / "keys"))
    ap.add_argument("--mode", choices=["one", "two"], default="one")
    ap.add_argument("--votes", type=int, choices=[1, 3], default=1)
    ap.add_argument("--think", choices=["on", "off"], default="on")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--details", help="write every claim, verdict, quote and timing as JSON lines")
    return ap.parse_args(argv)


def main(argv=None, model=None) -> int:
    args = parse_args(argv)
    if args.votes != 1 and args.mode != "two":
        raise SystemExit("--votes 3 needs --mode two")
    paths = summary_files(args)
    if args.only:
        paths = [p for p in paths if p.stem in args.only or any(p.stem.endswith(o) for o in args.only)]
    if not paths:
        raise SystemExit("no summaries found")
    model = model or OllamaModel(args.model, think=args.think == "on")
    details = open(args.details, "w", encoding="utf-8") if args.details else None
    try:
        rows = score(paths, model, args, details)
    finally:
        if details:
            details.close()
    write_csv(rows, Path(args.out))
    print(f"wrote {args.out}: {len(rows)} summaries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
