"""Task 015: score the blind summaries by hand, one at a time, in the terminal.

    python scripts/score_blind.py              # score the rows not scored yet
    python scripts/score_blind.py --scorer "Member B"
    python scripts/score_blind.py --rescore ab12cd34

For each unscored row in out/compare/blind-scores.csv it shows the blind summary and the answer
key for its article (eval/keys/<slug>.json), then asks for the scores. Each answer is saved at
once, so you can stop with q and go on later. It never reads out/compare/blind-key.json, so the
model stays hidden until `python scripts/compare_blind.py reveal`.

At the prompts:  s = show the source text   k = show the key again   q = save and quit
"""

import argparse
import csv
import json
import textwrap
from pathlib import Path

COMPARE = Path("out/compare")
BLIND = COMPARE / "blind"
SCORES = COMPARE / "blind-scores.csv"
KEYS = Path("eval/keys")
FIXTURES = Path("fixtures/hamar_news/live-2026-11-05")


class Quit(Exception):
    pass


def wrap(text: str, indent: str = "  ") -> str:
    return textwrap.fill(text, width=100, initial_indent=indent, subsequent_indent=indent + "  ")


def show_key(slug: str) -> None:
    path = KEYS / f"{slug}.json"
    if not path.exists():
        print(f"\n  (no key in {path})")
        return
    key = json.loads(path.read_text(encoding="utf-8"))
    print("\n----- ANSWER KEY -----")
    for field in ("responsible", "what", "where", "residents_can_do", "deadline", "case_number"):
        if key.get(field):
            print(wrap(f"{field}: {key[field]}"))
    for fact in key.get("key_facts", []):
        print(wrap(f"- {fact}"))
    for err in key.get("known_errors", []):
        print(wrap(f"! earlier error: {err}"))


def show_source(slug: str) -> None:
    path = FIXTURES / f"{slug}.json"
    if not path.exists():
        print(f"\n  (no source in {path})")
        return
    src = json.loads(path.read_text(encoding="utf-8"))
    print("\n----- SOURCE -----")
    print(src.get("title", ""))
    print(src.get("lead", ""))
    print(src.get("body", ""))


def ask(prompt: str, slug: str, allowed=None, default=None) -> str:
    while True:
        answer = input(prompt).strip()
        if answer == "q":
            raise Quit
        if answer == "s":
            show_source(slug)
            continue
        if answer == "k":
            show_key(slug)
            continue
        if not answer and default is not None:
            return default
        if allowed is None or answer in allowed:
            return answer
        print(f"  answer one of {', '.join(sorted(allowed))} (or s, k, q)")


def ask_count(prompt: str, slug: str) -> str:
    while True:
        answer = ask(prompt, slug, default="0")
        if answer.isdigit():
            return answer
        print("  a whole number, e.g. 0 or 2")


def save(rows: list[dict], fields: list[str]) -> None:
    tmp = SCORES.with_suffix(".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(SCORES)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scorer", help="written into the notes, e.g. 'Member A'")
    ap.add_argument("--rescore", metavar="BLIND_ID", help="score this row again")
    args = ap.parse_args()

    with SCORES.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)

    todo = [r for r in rows if (r["blind_id"] == args.rescore if args.rescore
                                else r["level2_pass"].strip() not in ("0", "1"))]
    done = len(rows) - len([r for r in rows if r["level2_pass"].strip() not in ("0", "1")])
    print(f"{done}/{len(rows)} scored, {len(todo)} to go.  s = source, k = key, q = save and quit")

    try:
        for n, row in enumerate(todo, 1):
            slug = row["article"]
            print("\n" + "=" * 100)
            print(f"[{n}/{len(todo)}]  {row['blind_id']}   article: {slug}")
            print("=" * 100)
            print((BLIND / f"{row['blind_id']}.md").read_text(encoding="utf-8"))
            show_key(slug)
            print()
            body = ask_count("Wrong statements about the DEADLINE or the RESPONSIBLE body? [0] ", slug)
            other = ask_count("Other statements not supported by the source? [0] ", slug)
            suggested = "1" if body == "0" and other == "0" else "0"
            passed = ask(f"Level 2 pass, every statement supported (1/0)? [{suggested}] ", slug,
                         allowed={"0", "1"}, default=suggested)
            note = ask("Note (what is wrong, for the report; Enter to skip): ", slug, default="")
            if args.scorer:
                note = f"{args.scorer}: {note}" if note else args.scorer
            row.update(level2_pass=passed, unsupported_deadline_or_body=body,
                       unsupported_other=other, notes=note)
            save(rows, fields)
    except (Quit, KeyboardInterrupt, EOFError):
        print("\nSaved. Run the same command again to go on.")
        return
    left = len([r for r in rows if r["level2_pass"].strip() not in ("0", "1")])
    print(f"\nDone. {left} rows left." + ("" if left else "  Next: python scripts/compare_blind.py reveal"))


if __name__ == "__main__":
    main()
