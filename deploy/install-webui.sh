#!/bin/bash
# Open WebUI ichiga Sarob asboblari, filtrlari va modellarini (qayta) o'rnatadi.
# Spark'da, repozitoriy ichidan ishga tushiriladi:  ./deploy/install-webui.sh
set -e
cd "$(dirname "$0")/.."
W=apps/webui
docker cp -q $W/tools/internet.py  open-webui:/tmp/tool_internet.py
docker cp -q $W/tools/baza.py      open-webui:/tmp/tool_baza.py
docker cp -q $W/tools/rasm.py      open-webui:/tmp/tool_rasm.py
docker cp -q $W/filters/tezlik.py  open-webui:/tmp/filter_tezlik.py
docker cp -q $W/filters/yengil.py  open-webui:/tmp/filter_yengil.py
docker cp -q $W/prompts/sarob.md   open-webui:/tmp/sarob_prompt.md
for f in install_tool.py install_filter.py make_sarob.py; do docker cp -q $W/install/$f open-webui:/tmp/$f; done
E="docker exec -w /app/backend -e PYTHONPATH=/app/backend open-webui python3"
$E /tmp/install_tool.py /tmp/tool_internet.py sarob_internet "Internet (Sarob)"
$E /tmp/install_tool.py /tmp/tool_baza.py sarob_baza "Bazalar (Sarob)"
$E /tmp/install_tool.py /tmp/tool_rasm.py sarob_rasm "Rasmlardan Excel (Sarob)"
$E /tmp/install_filter.py /tmp/filter_tezlik.py sarob_tezlik "Sarob tezlik filtri"
$E /tmp/install_filter.py /tmp/filter_yengil.py sarob_yengil "Yengil suhbat"
$E /tmp/make_sarob.py /tmp/sarob_prompt.md
echo "Open WebUI: asboblar, filtrlar va Sarob modellari yangilandi."
