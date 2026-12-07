#!/bin/bash
# Modellarni navbat bilan qayta ishga tushiradi: avval Qwen, keyin Gemma (har biri tayyor bo'lishini kutadi).
# Birga ishga tushirilsa, KV-kesh hisobi adashadi va xotira tugaydi (2026-11-10).
#   deploy/models/restart-all.sh        Qwen + Gemma
#   deploy/models/restart-all.sh ocr    + PaddleOCR (8002-port; embedding xizmati ham shu portda — ikkalasi birga ishlamaydi)
D="$(dirname "$(readlink -f "$0")")"
step() { # skript, port
  echo "$(date +%T) $1 boshlandi"
  bash "$D/$1" >/dev/null || { echo "$(date +%T) $1 XATO: ishga tushmadi"; exit 1; }
  for i in $(seq 1 120); do
    sleep 5
    [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$2/health)" = 200 ] && { echo "$(date +%T) $1 tayyor"; return; }
  done
  echo "$(date +%T) $1 XATO: 10 daqiqada tayyor bo'lmadi"; exit 1
}
step qwen.sh 8001
step gemma.sh 8000
[ "$1" = ocr ] && step ocr.sh 8002
echo "$(date +%T) HAMMASI TAYYOR"
