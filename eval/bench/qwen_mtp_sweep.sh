#!/bin/bash
# Qwen MTP taxminchi tokenlar soni (k) bo'yicha sinov. Natija: qwen_mtp_sweep.log
. "$(dirname "$(readlink -f "$0")")/../../scripts/env.sh"
mkdir -p "$SAROB_VAR/eval_out" && cd "$SAROB_VAR/eval_out"
w() { for i in $(seq 1 120); do [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:8001/health)" = 200 ] && return 0; sleep 5; done; return 1; }
for k in 1 2 3; do
  SPEC="{\"method\":\"mtp\",\"num_speculative_tokens\":$k}" "$SAROB_ROOT/deploy/models/qwen.sh" >/dev/null
  w || { echo "k=$k XATO: model ko'tarilmadi"; continue; }
  echo "== k=$k"; python3 "$SAROB_ROOT/eval/bench/qwen_mtp_bench.py" 2>&1
done
echo TUGADI
