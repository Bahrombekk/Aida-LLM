#!/bin/bash
# Open WebUI foydalanuvchisining parolini almashtiradi. Parol ekranda ko'rinmaydi va hech qayerga yozilmaydi —
# bazaga faqat uning bcrypt xeshi tushadi. Interaktiv: terminalda o'zingiz ishga tushirasiz.
#   scripts/webui-parol.sh [email]        (standart: yagona admin)
set -e
C=open-webui
DB=/app/backend/data/webui.db
EMAIL="${1:-$(docker exec $C python3 -c "import sqlite3; print(sqlite3.connect('$DB').execute(\"select email from user where role='admin' limit 1\").fetchone()[0])")}"
echo "Hisob: $EMAIL"
read -r -s -p "Yangi parol: " P1; echo
read -r -s -p "Yana bir marta: " P2; echo
[ "$P1" = "$P2" ] || { echo "Parollar mos kelmadi — hech narsa o'zgarmadi."; exit 1; }
[ ${#P1} -ge 8 ] || { echo "Parol kamida 8 belgi bo'lsin — hech narsa o'zgarmadi."; exit 1; }
docker exec $C sh -c "cp $DB $DB.bak-parol"
printf '%s' "$P1" | docker exec -i -e EMAIL="$EMAIL" $C python3 -c '
import bcrypt, os, sqlite3, sys
p = sys.stdin.buffer.read()
h = bcrypt.hashpw(p, bcrypt.gensalt(12)).decode()
c = sqlite3.connect("/app/backend/data/webui.db")
n = c.execute("update auth set password=? where email=?", (h, os.environ["EMAIL"])).rowcount
c.commit()
print("Parol almashtirildi." if n == 1 else "XATO: hisob topilmadi, hech narsa o'\''zgarmadi.")
'
unset P1 P2
