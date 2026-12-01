#!/usr/bin/env bash
# Task 012: run the real model N times on the saved and perturbed inputs, for any git ref.
#   scripts/stress.sh <git-ref | WORKTREE> [runs, default 5]
# A ref is checked out in a temporary git worktree, so the working tree is not touched. WORKTREE
# runs a snapshot of the files as they are now, uncommitted changes included (.env and out/ are
# not copied). Output: out/stress/<ref>/run-<i>/<input>/ and out/stress/<ref>/results.csv.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
. "$ROOT/scripts/_runs.sh"
REF=${1:?usage: scripts/stress.sh <git-ref|WORKTREE> [runs]}
RUNS=${2:-5}
PY=$(find_python)
OUT="$ROOT/out/stress/${REF//\//_}"
mkdir -p "$OUT"
[ -f "$OUT/results.csv" ] || echo "ref,run,input,check,exit_code,passed,total,finished" > "$OUT/results.csv"

TMP=$(mktemp -d)
CODE="$TMP/code"
cleanup() {
  [ "$REF" = WORKTREE ] || git -C "$ROOT" worktree remove --force "$CODE" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT
if [ "$REF" = WORKTREE ]; then
  mkdir -p "$CODE"
  (cd "$ROOT" && git ls-files -co --exclude-standard -z -- harness config.json | tar --null -T - -cf -) | tar -xf - -C "$CODE"
else
  git -C "$ROOT" worktree add --detach "$CODE" "$REF" > /dev/null
fi

for i in $(seq 1 "$RUNS"); do
  echo "$REF run $i/$RUNS"
  one_run "$CODE" "$CODE/config.json" "$OUT/run-$i" "$REF" "$i" "$OUT/results.csv"
done
