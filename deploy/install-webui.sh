#!/bin/bash
# Open WebUI ichiga Aida asboblari, filtrlari va modellarini (qayta) o'rnatadi.
# Spark'da, repozitoriy ichidan ishga tushiriladi:  ./deploy/install-webui.sh
set -e
cd "$(dirname "$0")/.."
W=apps/webui
docker cp -q $W/tools/internet.py  open-webui:/tmp/tool_internet.py
docker cp -q $W/tools/baza.py      open-webui:/tmp/tool_baza.py
docker cp -q $W/tools/rasm.py      open-webui:/tmp/tool_rasm.py
docker cp -q $W/tools/bilim.py     open-webui:/tmp/tool_bilim.py
docker cp -q $W/tools/excel_korish.py open-webui:/tmp/tool_excel_korish.py
docker cp -q $W/filters/tezlik.py  open-webui:/tmp/filter_tezlik.py
docker cp -q $W/filters/yengil.py  open-webui:/tmp/filter_yengil.py
docker cp -q $W/prompts/aida.md   open-webui:/tmp/aida_prompt.md
for f in install_tool.py install_filter.py make_aida.py; do docker cp -q $W/install/$f open-webui:/tmp/$f; done
E="docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3"
$E /tmp/install_tool.py /tmp/tool_internet.py aida_internet "Internet (Aida)"
$E /tmp/install_tool.py /tmp/tool_baza.py aida_baza "Bazalar (Aida)"
$E /tmp/install_tool.py /tmp/tool_rasm.py aida_rasm "Rasmlardan Excel (Aida)"
$E /tmp/install_tool.py /tmp/tool_bilim.py aida_bilim "Temir yo'l bilimi (Aida)"
$E /tmp/install_tool.py /tmp/tool_excel_korish.py aida_excel_korish "Excel ko'rinishi (Aida)"
$E /tmp/install_filter.py /tmp/filter_tezlik.py aida_tezlik "Aida tezlik filtri"
$E /tmp/install_filter.py /tmp/filter_yengil.py aida_yengil "Yengil suhbat"
$E /tmp/make_aida.py /tmp/aida_prompt.md
echo "Open WebUI: asboblar, filtrlar va Aida modellari yangilandi."
