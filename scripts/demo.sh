#!/usr/bin/env bash
# Live demo, week 47 (Group 13). Run from anywhere:  bash scripts/demo.sh
# Pauses between steps: press Enter to go on. Ctrl+C stops it.
# Backup if the live run fails: show out/run7 (all slide numbers come from it).

cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate || { echo "No .venv found"; exit 1; }

step() { echo; echo "=================================================="; echo "  $1"; echo "=================================================="; }
pause() { echo; read -r -p "Press Enter to continue... " _; }

if ! curl -s http://localhost:11434 >/dev/null; then
  echo "Ollama is not running. Start it in another window:  ollama serve"
  exit 1
fi

rm -rf out/demo out/bad

step "1/5  Ten real Hamar notices through the local model (about 2.5 min)"
python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/demo
pause

step "2/5  The checks decide what is shown"
python eval/check_summaries.py --out out/demo
python eval/check_numbers.py   --out out/demo
python eval/check_withheld.py  --out out/demo
pause

step "3/5  One summary: the budget plan (HOP)"
cat out/demo/summaries/*handlings-og-okonomiplan*.md
pause

step "4/5  A model built to be wrong: everything must be withheld"
python -m harness.hamar_news --replay fixtures/hamar_news/live-2026-11-05 --out out/bad --mock-bad
python eval/check_withheld.py --out out/bad --mock --mock-bad-run
pause

step "5/5  The human step: export the checked summaries to the app"
python -m harness.hamar_news.export --run out/demo
echo
echo "Now open the browser (localhost:8081), press Cmd+Shift+R and open the HOP notice."
