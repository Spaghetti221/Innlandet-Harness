#!/usr/bin/env bash
# Task 001: MET Norway probe for Hamar, then its independent check.
#   scripts/check.sh            live API
#   scripts/check.sh --offline  reads fixtures/met_hamar.json
set -euo pipefail
cd "$(dirname "$0")/.."
OFFLINE=${1:-}

python3 harness/probe.py $OFFLINE
python3 eval/check_probe.py
