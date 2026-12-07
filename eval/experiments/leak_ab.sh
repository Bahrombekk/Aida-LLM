#!/bin/bash
# O'ylash chegarasida oqish: eski yopish (faqat <channel|>) va o'tish iborasi bilan yopish.
. "$(dirname "$(readlink -f "$0")")/../../scripts/env.sh"
mkdir -p "$AIDA_VAR/eval_out" && cd "$AIDA_VAR/eval_out"
w() { for i in $(seq 1 90); do curl -sf localhost:8000/v1/models >/dev/null && return; sleep 10; done; }
NEW='\n\nTime is up. I must stop thinking now and write the final answer directly, in Uzbek.<channel|>'
echo "== ESKI (faqat <channel|>)"
"$AIDA_ROOT/deploy/models/gemma.sh" >/dev/null; w
python3 "$AIDA_ROOT/eval/experiments/leak_budget.py" 128 6 | tail -1
echo "== YANGI (o'tish iborasi)"
REASON_END="$NEW" "$AIDA_ROOT/deploy/models/gemma.sh" >/dev/null; w
docker inspect aida-vllm --format '{{.Args}}' | grep -o 'Time is up[^"]*' | head -1
python3 "$AIDA_ROOT/eval/experiments/leak_budget.py" 128 6
echo TUGADI
