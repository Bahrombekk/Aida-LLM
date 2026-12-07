#!/bin/bash
# docker compose'ni Sarob yo'llari va maxfiy kalitlari bilan ishga tushiradi.
#   scripts/compose.sh up -d            barcha yordamchi xizmatlar, Open WebUI va bot
#   scripts/compose.sh ps | logs -f bot | restart webui | up -d --force-recreate bot
set -e
. "$(dirname "$(readlink -f "$0")")/env.sh"
S="$SAROB_VAR/secrets"
for f in jupyter_token terminal_key owui_secret; do [ -r "$S/$f" ] || { echo "Maxfiy fayl yo'q: $S/$f" >&2; exit 1; }; done
export JUPYTER_TOKEN="$(cat "$S/jupyter_token")"
export OPEN_TERMINAL_API_KEY="$(cat "$S/terminal_key")"
export WEBUI_SECRET_KEY="$(cat "$S/owui_secret")"
exec docker compose -f "$SAROB_ROOT/deploy/compose.yaml" "$@"
