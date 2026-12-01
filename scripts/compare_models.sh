#!/usr/bin/env bash
# Task 015: run the same test set through the same harness with two models, then run the eval checks.
#
#   scripts/compare_models.sh            # 3 runs per model (default)
#   RUNS=2 scripts/compare_models.sh     # fewer runs if time is short (say so in the report)
#
# Only the config file changes between the arms: config.model-small.json (llama3.2:3b) and
# config.model-large.json (qwen3.5:9b-q4_K_M, the default in config.json since 01.12, task 015).
# Check the large model's tag with `ollama list` first, and that nothing else uses the Mac's memory.
set -uo pipefail
cd "$(dirname "$0")/.."

RUNS=${RUNS:-3}
LIVE=fixtures/hamar_news/live-2026-11-05
PERTURBED=fixtures/hamar_news/perturbed
OUT=out/compare
mkdir -p "$OUT"

run_arm() {  # $1 = small | large, $2 = config file
  local arm=$1 config=$2
  for i in $(seq 1 "$RUNS"); do
    echo "== $arm run $i (live)"
    python -m harness.hamar_news --replay "$LIVE" --config "$config" --out "$OUT/$arm-$i"
    for check in check_summaries check_numbers check_withheld; do
      python "eval/$check.py" --out "$OUT/$arm-$i" > "$OUT/$arm-$i/$check.txt" 2>&1
      echo "   $check: exit $?"
    done
    echo "== $arm run $i (perturbed)"
    python -m harness.hamar_news --replay "$PERTURBED" --config "$config" --out "$OUT/$arm-$i-perturbed"
    python eval/check_perturbations.py --out "$OUT/$arm-$i-perturbed" > "$OUT/$arm-$i-perturbed/check_perturbations.txt" 2>&1
    echo "   check_perturbations: exit $?"
  done
}

# The checks may exit 1 (FAIL); that is a result to report, not a reason to stop the comparison.
run_arm small config.model-small.json
run_arm large config.model-large.json

echo "Done. Next: python scripts/compare_blind.py make $OUT/small-? $OUT/large-?  (live runs only)"
