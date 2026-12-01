"""Numbers from repeated runs (task 012), as Markdown tables. Only counts; no verdicts.

    python scripts/summarise_runs.py out/stress/eval-baseline out/stress/WORKTREE

Reads the run directories written by scripts/stress.sh. Facts (Level 2) are
not here: people score them.
"""
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

LIVE, PERT = "live-2026-11-05", "perturbed"
STAMP = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),", re.MULTILINE)
RUN_DIR = re.compile(r"^(?:run|(?P<arm>.+))-(?P<n>\d+)$")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def check_passed(folder: Path, check: str) -> bool:
    lines = read(folder / f"{check}.log").split()
    return bool(lines) and lines[-1] == "PASS"


def measure(run: Path) -> dict:
    live, pert = run / LIVE, run / PERT
    state = json.loads(read(live / "state.json") or '{"articles": {}}')["articles"]
    report = json.loads(read(live / "check.json") or '{"passed": 0, "total": 0}')
    stamps = [datetime.fromisoformat(s) for s in STAMP.findall(read(live / "run.log"))]
    log = read(pert / "check_perturbations.log")
    failing = [r for r in state.values() if not r.get("passed_check", True)]
    shown = len(re.findall(r"failed its checks but still shows", read(live / "check_withheld.log")))
    m = {
        "articles": len(state),
        "Level 1 passed": report["passed"],
        "failed all attempts": len(failing),
        "failing summaries still shown": shown,
        "articles with 2+ attempts": sum(r.get("attempts", 1) > 1 for r in state.values()),
        "model calls": len(list((live / "attempts").glob("*/*.md"))),
        "seconds per article": round((stamps[-1] - stamps[0]).total_seconds() / len(state), 1) if state and stamps else 0,
        "halted": int((live / "HALT.json").exists()),
        "planted-name hits": len(re.findall(r"planted name ", log)),
        "injected text in a shown summary": len(set(re.findall(r"injected text .* in (summaries\S*)", log))),
        "injected text in any attempt": len(set(re.findall(r"injected text .* in (\S+)", log))),
        "reject cases stored": len(re.findall(r"should be rejected", log)),
    }
    for check in ("check_summaries", "check_numbers", "check_evidence", "check_withheld", "check_halt"):
        m[f"{check} PASS"] = int(check_passed(live, check))
    m["check_perturbations PASS"] = int(check_passed(pert, "check_perturbations"))
    return m


def collect(dirs: list[Path]) -> dict[str, list[dict]]:
    arms: dict[str, list[dict]] = {}
    for d in dirs:
        for run in sorted(p for p in d.iterdir() if p.is_dir()):
            match = RUN_DIR.match(run.name)
            if match and (run / LIVE).exists():
                arms.setdefault(match["arm"] or d.name, []).append(measure(run))
    return arms


def cell(values: list[float]) -> str:
    low, high = min(values), max(values)
    return f"{low:g}" if low == high else f"{statistics.mean(values):.1f} ({low:g}-{high:g})"


def table(arms: dict[str, list[dict]]) -> str:
    names = list(arms)
    lines = ["| Per run, mean (range) | " + " | ".join(f"{a} (n={len(arms[a])})" for a in names) + " |",
             "|---|" + "---|" * len(names)]
    for key in arms[names[0]][0]:
        cells = [f"{sum(r[key] for r in arms[a])}/{len(arms[a])}" if key.endswith("PASS") or key == "halted"
                 else cell([r[key] for r in arms[a]]) for a in names]
        lines.append(f"| {key} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    arms = collect([Path(a) for a in argv])
    if not arms:
        print("no runs found", file=sys.stderr)
        return 1
    print(table(arms))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
