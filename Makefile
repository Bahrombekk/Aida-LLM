# Sarob — kundalik buyruqlar. Spark'da repozitoriy ildizidan: make <buyruq>
.PHONY: help up down ps logs restart-bot install-webui models models-ocr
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
install-webui:   ## asbob, filtr va Sarob modellarini Open WebUI'ga o'rnatish
	deploy/install-webui.sh
models:          ## Qwen va Gemma'ni navbat bilan qayta ishga tushirish (3-5 daqiqadan)
	deploy/models/restart-all.sh
models-ocr:      ## yuqoridagilar + OCR (8002-port bo'sh bo'lishi kerak)
	deploy/models/restart-all.sh ocr
