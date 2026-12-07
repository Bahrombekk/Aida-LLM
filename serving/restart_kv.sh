#!/bin/bash
# Modellarni navbat bilan qayta ishga tushiradi; har biri sog'lom bo'lgach keyingisiga o'tadi.
cd ~/sarob
step() { # skript, port
  echo "$(date +%T) $1 boshlandi"
  bash "$1" >/dev/null || { echo "$(date +%T) $1 XATO: ishga tushmadi"; exit 1; }
  for i in $(seq 1 120); do
    sleep 5
    [ "$(curl -s -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:$2/health)" = 200 ] && { echo "$(date +%T) $1 tayyor"; return; }
  done
  echo "$(date +%T) $1 XATO: 10 daqiqada tayyor bo'lmadi"; exit 1
}
step sarob_vllm_pro.sh 8001
step sarob_vllm.sh 8000
step sarob_vllm_ocr.sh 8002
echo "$(date +%T) HAMMASI TAYYOR"
