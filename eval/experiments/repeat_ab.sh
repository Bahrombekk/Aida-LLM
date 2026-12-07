#!/bin/bash
# A/B takroriy sinov: shubhali savollarni ikkala checkpoint'da N martadan ishlatadi.
# Ishlatish: ./repeat_ab.sh "15 23 24 27 29" 4
. "$(dirname "$(readlink -f "$0")")/../../scripts/env.sh"
mkdir -p "$SAROB_VAR/eval_out" && cd "$SAROB_VAR/eval_out"
Q=${1:-"15 23 24 27 29"}; N=${2:-4}
w() { for i in $(seq 1 90); do curl -sf localhost:8000/v1/models >/dev/null && return; sleep 10; done; }
for variant in D A; do
  if [ $variant = D ]; then MODEL=/models/gemma4-26b-nvfp4-lmfp8 "$SAROB_ROOT/deploy/models/gemma.sh" >/dev/null; else "$SAROB_ROOT/deploy/models/gemma.sh" >/dev/null; fi
  w
  for i in $(seq 1 $N); do
    SAROB_BUDGET=1024 "$SAROB_VAR/venv/bin/python" "$SAROB_ROOT/eval/suite/sarob_eval.py" rep_${variant}_$i.md 1 $Q > /dev/null 2>&1
    echo "$(date +%H:%M) $variant $i tayyor"
  done
done
echo TUGADI
