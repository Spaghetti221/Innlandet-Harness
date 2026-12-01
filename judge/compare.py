"""Compare the judge's scores with the hand scores (tasks/021).

    python -m judge.compare --hand <blind-scores.csv> --judge <judge-scores.csv>
                            [--ids <validation-ids.txt>] [--key <blind-key.json>]

Only rows with a hand level2_pass of 0 or 1 are compared (--ids: only those ids). Hand columns are
0/1; the judge's counts are read as "has an error" when above 0. Rows the judge marked uncertain are
counted on their own, not in the tables. Prints per column a confusion table, recall on hand-found
errors (the most important number), precision of judge-found errors, the errors the judge found that
the hand scores did not (for us to decide; they never change a hand score), and, with --key, the
same per model plus the judge's scores over all summaries per model.
Opening --key reveals the models: pass it only when the hand scores and the judge's scores are done.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

COLUMNS = {"error (level2_pass = 0)": "level2_pass",
           "unsupported_deadline_or_body": "unsupported_deadline_or_body",
           "unsupported_other": "unsupported_other"}


def read(path) -> dict[str, dict]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        return {r["blind_id"].strip(): r for r in csv.DictReader(f)}


def read_ids(path) -> list[str]:
    return [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def _scored(row: dict) -> bool:
    return (row.get("level2_pass") or "").strip() in ("0", "1")


def has_error(row: dict, col: str) -> bool:
    v = (row.get(col) or "").strip()
    if col == "level2_pass":
        return v == "0"
    return v not in ("", "0")


def _ratio(a: int, b: int):
    return round(a / b, 2) if b else None


def compare(hand: dict, judge: dict, ids: list[str] | None = None) -> dict:
    hand_rows = {k: v for k, v in hand.items() if _scored(v) and (ids is None or k in ids)}
    missing_judge = sorted(k for k in hand_rows if k not in judge)
    uncertain = sorted(k for k in hand_rows if k in judge and (judge[k].get("judge_uncertain") or "").strip() == "1")
    pairs = [k for k in sorted(hand_rows) if k in judge and k not in uncertain
             and (judge[k].get("notes") or "") != "withheld"]
    cols = {}
    for name, col in COLUMNS.items():
        c = {"tp": 0, "fn": 0, "fp": 0, "tn": 0, "fp_ids": [], "fn_ids": []}
        for k in pairs:
            h, j = has_error(hand_rows[k], col), has_error(judge[k], col)
            key = ("tp" if j else "fn") if h else ("fp" if j else "tn")
            c[key] += 1
            if key in ("fp", "fn"):
                c[key + "_ids"].append(k)
        c["recall"] = _ratio(c["tp"], c["tp"] + c["fn"])
        c["precision"] = _ratio(c["tp"], c["tp"] + c["fp"])
        cols[name] = c
    return {"n_hand": len(hand_rows), "n_compared": len(pairs), "n_uncertain": len(uncertain),
            "uncertain_ids": uncertain, "missing_judge": missing_judge,
            "not_hand_scored": [i for i in (ids or []) if i not in hand_rows], "columns": cols}


def _pct(x) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def print_report(m: dict, judge: dict, title: str = "All hand-scored summaries") -> None:
    print(f"\n## {title}\n")
    print(f"Hand-scored: {m['n_hand']}, compared: {m['n_compared']}, judge uncertain: {m['n_uncertain']}"
          + (f" ({', '.join(m['uncertain_ids'])})" if m["uncertain_ids"] else ""))
    if m["missing_judge"]:
        print(f"No judge score for: {', '.join(m['missing_judge'])}")
    if m["not_hand_scored"]:
        print(f"In --ids but not hand-scored: {', '.join(m['not_hand_scored'])}")
    for name, c in m["columns"].items():
        print(f"\n### {name}\n")
        print("| | judge: error | judge: no error |\n|---|---|---|")
        print(f"| hand: error | {c['tp']} | {c['fn']} |\n| hand: no error | {c['fp']} | {c['tn']} |")
        print(f"\nRecall on hand-found errors: {_pct(c['recall'])} ({c['tp']} of {c['tp'] + c['fn']})"
              f"; precision of judge-found errors: {_pct(c['precision'])} ({c['tp']} of {c['tp'] + c['fp']})")
        if c["fn_ids"]:
            print(f"Missed by the judge: {', '.join(c['fn_ids'])}")
    fp = m["columns"]["error (level2_pass = 0)"]["fp_ids"]
    if fp:
        print("\n### Errors the judge found that were not found by hand (for us to decide; hand scores unchanged)\n")
        for k in fp:
            print(f"- {k} ({judge[k].get('article', '')}): {judge[k].get('notes', '')}")


def judge_only_by_model(judge: dict, key: dict) -> None:
    print("\n## Judge scores over all summaries, per model\n")
    print("| Model | Summaries | Judge pass | Deadline/body error | Other error | Uncertain |\n|---|---|---|---|---|---|")
    models = sorted({v.get("model") or v.get("arm") for v in key.values()})
    for model in models:
        rows = [r for k, r in judge.items() if (key.get(k, {}).get("model") or key.get(k, {}).get("arm")) == model
                and (r.get("notes") or "") != "withheld"]
        print(f"| `{model}` | {len(rows)} | {sum(r['level2_pass'] == '1' for r in rows)} "
              f"| {sum(has_error(r, 'unsupported_deadline_or_body') for r in rows)} "
              f"| {sum(has_error(r, 'unsupported_other') for r in rows)} "
              f"| {sum((r.get('judge_uncertain') or '') == '1' for r in rows)} |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m judge.compare")
    ap.add_argument("--hand", required=True)
    ap.add_argument("--judge", required=True)
    ap.add_argument("--ids", help="only these blind ids (one per line), e.g. validation-ids.txt")
    ap.add_argument("--key", help="blind-key.json: adds per-model results (reveals the models)")
    a = ap.parse_args(argv)
    hand, judge = read(a.hand), read(a.judge)
    ids = read_ids(a.ids) if a.ids else None
    m = compare(hand, judge, ids)
    print_report(m, judge)
    if a.key:
        key = json.loads(Path(a.key).read_text(encoding="utf-8"))
        for model in sorted({v.get("model") or v.get("arm") for v in key.values()}):
            sub = [k for k, v in key.items() if (v.get("model") or v.get("arm")) == model]
            print_report(compare({k: v for k, v in hand.items() if k in sub}, judge, ids), judge,
                         f"Model `{model}`")
        judge_only_by_model(judge, key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
