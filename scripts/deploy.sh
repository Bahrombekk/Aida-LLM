#!/bin/bash
# O'zgarishlarni Spark'ga yetkazadi. Kompyuterdan ishga tushiriladi:  bash scripts/deploy.sh
# Avval o'zgarishlarni GitHub'ga push qiling — Spark kodni o'sha yerdan oladi (git pull).
# Spark'da kod bitta joyda turadi (~/Desktop/Sarob-LLM); ~/sarob ichidagi skriptlar shu fayllarga havola,
# shuning uchun fayl nusxalash kerak emas.
#   bash scripts/deploy.sh          kod + Open WebUI asboblari/filtrlari/modellari
#   bash scripts/deploy.sh bot      yuqoridagilar + Telegram botni qayta qurish
# Modellar yoki xizmatlar skripti o'zgargan bo'lsa, ularni Spark'da qo'lda qayta ishga tushiring (README).
set -e
HOST=${HOST:-dasuty@spark-b37f.local}
ROOT='~/Desktop/Sarob-LLM'

echo "1) Kodni yangilash (git pull)..."
ssh "$HOST" "cd $ROOT && git pull --ff-only"

echo "2) Open WebUI: asboblar, filtrlar va Sarob modellari..."
ssh "$HOST" "cd $ROOT && ./deploy/install-webui.sh"

if [ "$1" = bot ]; then
  echo "3) Telegram botni yangilash..."
  ssh "$HOST" "cd $ROOT && cp apps/bot/sarob_bot.py apps/bot/Dockerfile runtime/bot/ && ./deploy/bot.sh >/dev/null"
fi
echo "Tayyor."
