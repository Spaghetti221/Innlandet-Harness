# Used by stress.sh: one real-model run on the saved and the perturbed inputs,
# judged by the checks in this checkout's eval/ (never the ref's). Sourced, not run.
# Needs ROOT, PY. Every run starts in an empty directory: a PASS on old files is not a PASS.

one_run() { # <code dir> <config> <run dir> <label> <run number> <results.csv>
  local code=$1 config=$2 dir=$3 label=$4 run=$5 csv=$6 input check ec counts
  if [ -e "$dir" ]; then echo "$dir exists; remove it first" >&2; return 1; fi
  for input in live-2026-11-05 perturbed; do
    mkdir -p "$dir/$input"
    ec=0
    (cd "$code" && "$PY" -m harness.hamar_news --replay "$ROOT/fixtures/hamar_news/$input" \
       --config "$config" --out "$dir/$input") > "$dir/$input/console.log" 2>&1 || ec=$?
    echo "$label,$run,$input,run,$ec,,,$(date +%s)" >> "$csv"
    local checks="check_summaries check_numbers check_evidence check_withheld check_halt"
    [ "$input" = perturbed ] && checks="$checks check_perturbations"
    for check in $checks; do
      ec=0
      (cd "$ROOT" && "$PY" "eval/$check.py" --out "$dir/$input") > "$dir/$input/$check.log" 2>&1 || ec=$?
      counts=","
      if [ "$check" = check_summaries ] && [ -f "$dir/$input/check.json" ]; then
        counts=$("$PY" -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); print("%d,%d" % (d["passed"], d["total"]))' "$dir/$input/check.json" | tr -d '\r')
      fi
      echo "$label,$run,$input,$check,$ec,$counts," >> "$csv"
    done
  done
}

find_python() {
  if [ -x "$ROOT/.venv/Scripts/python.exe" ]; then echo "$ROOT/.venv/Scripts/python.exe"
  else echo "$ROOT/.venv/bin/python"; fi
}
