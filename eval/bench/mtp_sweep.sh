#!/bin/bash
. "$(dirname "$(readlink -f "$0")")/../../scripts/env.sh"
mkdir -p "$SAROB_VAR/eval_out" && cd "$SAROB_VAR/eval_out"
w() { for i in $(seq 1 90); do curl -sf localhost:8000/v1/models >/dev/null && return; sleep 10; done; }
run() { DRAFTER=$1 MTP_K=$2 "$SAROB_ROOT/deploy/models/gemma.sh" >/dev/null; w; echo "== $3 (k=$2)"; python3 "$SAROB_ROOT/eval/bench/mtp_lang.py"; }
run /models/gemma4-26b-assistant 2 "ESKI"
run /models/gemma4-26b-assistant-uz 2 "YANGI"
run /models/gemma4-26b-assistant-uz 3 "YANGI"
run /models/gemma4-26b-assistant-uz 4 "YANGI"
echo TUGADI
