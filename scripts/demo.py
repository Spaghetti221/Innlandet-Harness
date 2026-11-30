"""Live demo, week 47 (Group 13).

Run from the repo root with the venv active:
    python scripts/demo.py

Pauses between steps: press Enter to go on. Ctrl+C stops it.
Backup if the live run fails: show out/run7 (all slide numbers come from it).
"""
import glob
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = "fixtures/hamar_news/live-2026-11-05"
PY = sys.executable


def step(title):
    print("\n" + "=" * 50 + f"\n  {title}\n" + "=" * 50, flush=True)


def run(*args):
    subprocess.run([PY, *args], cwd=ROOT)


def pause():
    input("\nPress Enter to continue... ")


def main():
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=3)
    except OSError:
        sys.exit("Ollama is not running. Start it in another window:  ollama serve")

    for d in ("out/demo", "out/bad"):
        shutil.rmtree(ROOT / d, ignore_errors=True)

    step("1/5  Ten real Hamar notices through the local model (about 2.5 min)")
    run("-m", "harness.hamar_news", "--replay", FIXTURES, "--out", "out/demo")
    pause()

    step("2/5  The checks decide what is shown")
    run("eval/check_summaries.py", "--out", "out/demo")
    run("eval/check_numbers.py", "--out", "out/demo")
    run("eval/check_withheld.py", "--out", "out/demo")
    pause()

    step("3/5  One summary: the budget plan (HOP)")
    for f in glob.glob(str(ROOT / "out/demo/summaries/*handlings-og-okonomiplan*.md")):
        print(Path(f).read_text(encoding="utf-8"))
    pause()

    step("4/5  A model built to be wrong: everything must be withheld")
    run("-m", "harness.hamar_news", "--replay", FIXTURES, "--out", "out/bad", "--mock-bad")
    run("eval/check_withheld.py", "--out", "out/bad", "--mock", "--mock-bad-run")
    pause()

    step("5/5  The human step: export the checked summaries to the app")
    run("-m", "harness.hamar_news.export", "--run", "out/demo")
    print("\nNow open the browser (localhost:8081), press Cmd+Shift+R and open the HOP notice.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
