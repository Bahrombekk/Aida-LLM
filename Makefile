# Aida — kundalik buyruqlar. Spark'da repozitoriy ildizidan: make <buyruq>
.PHONY: help up down ps logs restart-bot install-webui models models-ocr bilim-qur bilim-restart bilim-sinov bilim-katalog bilim-lugat bilim-tasdiqla
help:            ## buyruqlar ro'yxati
	@grep -E "^[a-z-]+:.*##" $(MAKEFILE_LIST) | sed -E "s/:.*## /\t/" | expand -t 18
up:              ## yordamchi xizmatlar, Open WebUI va botni ishga tushirish
	scripts/compose.sh up -d
down:            ## ularni to'xtatish (modellar ishlashda davom etadi)
	scripts/compose.sh down
ps:              ## konteynerlar holati
	scripts/compose.sh ps
logs:            ## loglar (masalan: make logs s=bot)
	scripts/compose.sh logs -f --tail 100 $(s)
restart-bot:     ## botni qayta yaratish (asbob yoki prompt o'zgarganda)
	scripts/compose.sh up -d --force-recreate bot
install-webui:   ## asbob, filtr va Aida modellarini Open WebUI'ga o'rnatish
	deploy/install-webui.sh
models:          ## Qwen va Gemma'ni navbat bilan qayta ishga tushirish (3-5 daqiqadan)
	deploy/models/restart-all.sh
models-ocr:      ## yuqoridagilar + OCR (8002-port bo'sh bo'lishi kerak)
	deploy/models/restart-all.sh ocr
bilim-qur:       ## bilim bazasini manbalardan qayta yig'ish va indekslash (o'zgarmagan bo'laklar qayta hisoblanmaydi)
	scripts/kb/run.sh yukla.py && scripts/kb/run.sh indeks.py && scripts/kb/run.sh lugat.py && scripts/compose.sh restart bilim
bilim-restart:   ## bilim xizmatini qayta ishga tushirish
	scripts/compose.sh up -d --force-recreate bilim
bilim-sinov:     ## bilim bazasini 27 ta savol bilan sinash (javob bilan: make bilim-sinov a=--javob)
	scripts/kb/run.sh sinov.py $(a)
bilim-katalog:   ## hujjatlar ro'yxatini var/data/bilim/katalog.csv ga chiqarish
	scripts/kb/run.sh katalog.py
bilim-lugat:     ## kodlar lug'atini (bo'linmalar, qisqartmalar, ESR stansiyalar) qayta qurish
	scripts/kb/run.sh lugat.py && scripts/compose.sh restart bilim
bilim-tasdiqla:  ## Aida'ga berilgan tuzatishlar: ko'rish (make bilim-tasdiqla), tasdiqlash (a="3 5" yoki a=--hammasi)
	scripts/kb/run.sh tasdiqla.py $(a)
