# Sarob yo'llari. Boshqa skriptlar shu faylni `.` (source) qiladi; o'zi ishga tushirilmaydi.
#   SAROB_ROOT    repozitoriy ildizi (shu faylning joyidan aniqlanadi)
#   SAROB_VAR     ma'lumotlar va maxfiy fayllar (standart: $SAROB_ROOT/var)
#   SAROB_MODELS  modellar (standart: $SAROB_VAR/models)
# Boshqa joyga ko'chirish uchun repozitoriy ildizida .env yarating (.env.example ga qarang).
SAROB_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
if [ -f "$SAROB_ROOT/.env" ]; then set -a; . "$SAROB_ROOT/.env"; set +a; fi
SAROB_VAR="${SAROB_VAR:-$SAROB_ROOT/var}"
SAROB_MODELS="${SAROB_MODELS:-$SAROB_VAR/models}"
export SAROB_ROOT SAROB_VAR SAROB_MODELS
