"""Run the harness and then every Level 1 check, with one command.

    python scripts/run_all.py                    # live fetch from hamar.kommune.no
    python scripts/run_all.py --replay fixtures/hamar_news/live-2026-11-05
    python scripts/run_all.py --out out/run8     # choose the output folder

The checks in eval/ stay separate code: this script only calls them after the run.
The export to the app is still a human step and is not run here.
"""
import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default="out/live", help="output folder (emptied first)")
    p.add_argument("--replay", help="replay saved inputs from this folder instead of fetching live")
    args = p.parse_args()

    try:
        urllib.request.urlopen("http://localhost:11434", timeout=3)
    except OSError:
        sys.exit("Ollama is not running. Start it in another window:  ollama serve")

    shutil.rmtree(ROOT / args.out, ignore_errors=True)

    harness = [PY, "-m", "harness.hamar_news", "--out", args.out]
    if args.replay:
        harness += ["--replay", args.replay]
    print("==> " + " ".join(harness[1:]), flush=True)
    if subprocess.run(harness, cwd=ROOT).returncode != 0:
        sys.exit("The harness run failed; checks not run.")

    results = {}
    for check in ("check_summaries", "check_numbers", "check_withheld"):
        print(f"\n==> eval/{check}.py --out {args.out}", flush=True)
        results[check] = subprocess.run([PY, f"eval/{check}.py", "--out", args.out], cwd=ROOT).returncode

    print("\n=== Summary ===")
    for check, code in results.items():
        print(f"{'PASS' if code == 0 else 'FAIL'}  {check}")
    print(f"\nTo put the checked summaries in the app (human step):\n"
          f"  python -m harness.hamar_news.export --run {args.out}")
    sys.exit(0 if all(c == 0 for c in results.values()) else 1)


if __name__ == "__main__":
    main()
