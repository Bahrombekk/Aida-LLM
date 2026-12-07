# Aida yo'llari. Boshqa skriptlar shu faylni `.` (source) qiladi; o'zi ishga tushirilmaydi.
#   AIDA_ROOT    repozitoriy ildizi (shu faylning joyidan aniqlanadi)
#   AIDA_VAR     ma'lumotlar va maxfiy fayllar (standart: $AIDA_ROOT/var)
#   AIDA_MODELS  modellar (standart: $AIDA_VAR/models)
# Boshqa joyga ko'chirish uchun repozitoriy ildizida .env yarating (.env.example ga qarang).
AIDA_ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/.." && pwd)"
if [ -f "$AIDA_ROOT/.env" ]; then set -a; . "$AIDA_ROOT/.env"; set +a; fi
AIDA_VAR="${AIDA_VAR:-$AIDA_ROOT/var}"
AIDA_MODELS="${AIDA_MODELS:-$AIDA_VAR/models}"
export AIDA_ROOT AIDA_VAR AIDA_MODELS
