#!/bin/bash
# Bilim bazasi skriptlarini konteynerda ishga tushiradi (numpy va SQLite FTS5 shu image'da bor).
#   scripts/kb/run.sh yukla.py | indeks.py | katalog.py | sinov.py [--javob]
# Muzey avatari bazasi boshqa joyda bo'lsa: AIDA_MUZEY_KB=/yo'l scripts/kb/run.sh yukla.py
set -e
. "$(dirname "$(readlink -f "$0")")/../env.sh"
MUZEY="${AIDA_MUZEY_KB:-$HOME/Desktop/Museum_UTY/apps/api/data/knowledge}"
mkdir -p "$AIDA_VAR/data/bilim"
M=(); [ -d "$MUZEY" ] && M=(-v "$MUZEY:/muzey:ro")
exec docker run --rm --network host --user "$(id -u):$(id -g)" \
  -v "$AIDA_ROOT:/app:ro" -v "$AIDA_VAR/data/bilim:/data" "${M[@]}" \
  -e AIDA_BILIM=/data -e AIDA_MUZEY_KB=/muzey -e PYTHONDONTWRITEBYTECODE=1 \
  -e AIDA_EMBED_BATCH -e AIDA_EMBED_PARALLEL -e AIDA_EMBED_MODEL -e AIDA_HARORAT_CHEGARA \
  --entrypoint python3 aida-browser -u "/app/scripts/kb/$1" "${@:2}"
