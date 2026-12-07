# 🌅 Sarob-LLM

**Sarob** — NVIDIA DGX Spark'da to'liq lokal ishlaydigan shaxsiy o'zbekcha AI agent.
Internetdan qidiradi, Excel/Word/grafik yaratadi, rasmdagi jadvallarni o'qiydi, biznes bazalaridan
(faqat o'qish) hisobot tayyorlaydi, Telegram orqali ham ishlaydi. Hech qanday ma'lumot tashqi bulutga chiqmaydi.

## Arxitektura

```
 Foydalanuvchi ──► Open WebUI (:3000)  ──┐            Telegram ──► sarob-bot
                    │ filtrlar:           │                          │ (o'z agent tsikli)
                    │  • tezlik (o'ylash  │                          │
                    │    chegarasi, halqa │                          │
                    │    himoyasi, tozal.)│                          │
                    │  • yengil suhbat ⚡ │                          │
                    ▼                     ▼                          ▼
   ┌─────────── Modellar (vLLM 0.31) ───────────┐      ┌──── Asboblar ────────────────────┐
   │ Sarob / Sarob Tez : Gemma 4 26B-A4B NVFP4  │      │ internet: SearXNG (:8095)        │
   │   (unsloth) + MTP k=2, :8000, ~45-69 tok/s    │      │ sahifa/brauzer: Playwright (:8097)│
   │ Sarob Pro : Qwen3.8 27B NVFP4 + MTP, :8001 │      │ chuqur tadqiqot, valyuta (CBU)   │
   │ Embedding : bge-m3 (Ollama, :11435)        │      │ bazalar: SQLite/PostgreSQL (o'qish)│
   └────────────────────────────────────────────┘      │ rasmlardan Excel                 │
                                                        │ kod: Jupyter (:8888)             │
                                                        │ Linux kompyuter: Open Terminal (:8099)│
                                                        │ fayllar: http://…:8090           │
                                                        └──────────────────────────────────┘
```

## Tuzilma

```
Sarob-LLM/
├── apps/                    Sarobning o'z kodi
│   ├── bot/                 Telegram bot (sarob_bot.py, Dockerfile)
│   ├── browser/             brauzer xizmati (Playwright API)
│   ├── jupyter/             kod bajarish muhiti (Dockerfile)
│   ├── monitoring/          harorat kuzatuvi
│   └── webui/               Open WebUI ichiga o'rnatiladigan qismlar
│       ├── tools/           internet.py, baza.py, rasm.py
│       ├── filters/         tezlik.py (o'ylash chegarasi 32/512/1024), yengil.py ("Yengil suhbat")
│       ├── prompts/         sarob.md — tizim prompti
│       ├── install/         install_tool.py, install_filter.py, make_sarob.py
│       └── branding/        logotip generatori
├── deploy/                  ishga tushirish
│   ├── models/              gemma.sh (:8000), qwen.sh (:8001), ocr.sh (:8002), embedding.sh (:8002),
│   │                        qwen36.sh (sinov), restart-all.sh (navbat bilan qayta ishga tushirish)
│   ├── services.sh          yordamchi xizmatlar: Ollama, Jupyter, fayllar, SearXNG, brauzer, terminal
│   ├── webui.sh             Open WebUI konteyneri (:3000)
│   ├── bot.sh               Telegram bot konteyneri
│   ├── install-webui.sh     asbob/filtr/modellarni Open WebUI'ga o'rnatish
│   ├── searxng/             qidiruv tizimi sozlamasi
│   └── systemd/             sarob-harorat.service
├── scripts/                 deploy.sh, set-telegram-token.sh, db/ (sanitize_db.py, sarob_ro.sql)
├── eval/
│   ├── suite/               sarob_eval.py (31 savol), compare.py
│   ├── bench/               tezlik, kesh, MTP o'lchovlari
│   ├── experiments/         bir martalik A/B tajribalar
│   └── results/             saqlangan natijalar
├── training/drafter/        o'zbekcha MTP taxminchisini o'qitish
├── tools/quantize/          lm_head ni FP8 ga o'tkazish
├── docs/research/           tadqiqot natijalari va tajriba rejalari
│
├── runtime/                 git'ga kirmaydi: ma'lumotlar va maxfiy fayllar (faqat Spark'da)
└── models/                  git'ga kirmaydi: modellar (~/models shu yerga havola)
```

Model skriptlarida KV-kesh hajmi `--kv-cache-memory-bytes` bilan aniq beriladi (`KV_BYTES` bilan
o'zgartiriladi): foiz bilan berilganda modellar birga ishga tushsa, hisob adashadi.

## O'rnatish / yangilash

```bash
# kompyuterdan: avval git push, keyin
bash scripts/deploy.sh          # Spark'da git pull + Open WebUI asbob/filtr/modellari
bash scripts/deploy.sh bot      # + Telegram botni qayta qurish

# Spark'da modellar va xizmatlarni (qayta) ishga tushirish
cd ~/sarob && ./start_services.sh && ./sarob_vllm.sh && ./sarob_vllm_pro.sh && ./sarob_webui.sh
```

### Spark'dagi ishchi papka

`~/sarob` — `~/Desktop/Sarob-LLM/runtime` ga havola. Ichida:

- **ma'lumotlar**: `owui-data/` (Open WebUI: suhbatlar, sozlamalar), `terminal-home/`, `bot/data/`,
  `bazalar/`, `workspace/`, `train/`, `logs/`, `eval_out/`, `backups/`;
- **maxfiy fayllar** (`.gitignore`): `.jupyter_token`, `.terminal_key`, `.owui_secret`,
  `bot/.telegram_token`, `pg/*.dsn`;
- **eski nomdagi havolalar**: `sarob_vllm.sh`, `tool_internet.py` va h.k. — repozitoriydagi fayllarga
  ishora qiladi (kod nusxasi emas), shuning uchun eski buyruqlar va yo'llar ishlashda davom etadi.
  Bu fayllarni `runtime/` da emas, repozitoriyda tahrirlang.

Hali `runtime/` ichida nusxa bo'lib turgan kod: `bot/`, `browser/`, `jupyter/` (Docker qurish papkalari).

## O'lchangan natijalar (2026-10-13/14)

| Ko'rsatkich | Avval | Hozir |
|---|---|---|
| Gemma tezligi | 46–53 tok/s | **59–70 tok/s** (unsloth nusxasi, Marlin'siz) |
| O'zbekcha javob tezligi (MTP k=4 → k=2) | 34.5 tok/s | 44.6 tok/s (+29%) |
| O'zbekcha javob tezligi (taxminchi o'zbekchaga o'qitildi) | 44.6 tok/s | 70.5 tok/s (+58%) |
| O'zbekcha javob tezligi (`lm_head` FP8) | 69.1 tok/s | 77.6 tok/s (+12%) |
| O'zbekcha javob tezligi (taxminchi `lm_head` ham FP8) | 77.6 tok/s | **85.2 tok/s (+10%; kun boshidan 2.5×)** |
| Takroriy internet so'rovi / valyuta kursi | 1–2 s | **0 s** (kesh) |
| Mavjud bo'lmagan sahifa (404) | 30 s gacha | **0.1 s** |
| 26 ta vazifa umumiy vaqti | 1549 s | **855 s (−45%)** |
| Salom / tarjima | 3–8 s | **0.4–2 s** |
| Chuqur tadqiqot asbobi | 17–23 s | **5 s** |
| Uzun suhbat ("Yengil suhbat" yoqilganda) | 22 178 token, 6.8 s | **4 169 token, 2.3 s** |

**Topilgan asosiy muammo:** MTP taxminchisi o'zbekchada atigi 10% to'g'ri taxmin qilardi (inglizcha 43%),
o'zbekcha matn 2× ko'p tokenga bo'linadi → o'zbekcha javob inglizchadan ancha sekin edi.

**Yechim (`training/drafter/`):** taxminchi (Gemma 4 assistant, 4 qatlam) 16 400 ta Sarob javobida (80% o'zbekcha)
Gemma taqsimotiga KL-distillatsiya bilan o'qitildi (~15 soat Spark'da). Natija:

| | Oldin | Keyin |
|---|---|---|
| O'zbekcha javob, Gemma bilan mos kelish (1-qadam) | 55.3% | **82.2%** |
| O'zbekcha, vLLM'da qabul qilingan taxminlar | 9.4% | **29.3%** |
| O'zbekcha javob tezligi | 43.8 tok/s | **70.5 tok/s** |
| Inglizcha / ruscha tezlik | 69.8 / 68.0 | 66.1 / 64.8 (−5%) |

O'qitilgan taxminchi Spark'da: `~/models/gemma4-26b-assistant-uz` (840 MB, repozitoriyga kirmaydi).
Eskisiga qaytish: `DRAFTER=/models/gemma4-26b-assistant ./sarob_vllm.sh`.

## Muhim saboqlar

- Model parametrlarida `thinking_token_budget` bo'lmasin — Open WebUI ularni filtrdan **keyin** qo'llaydi.
- SearXNG'ga `language` (en-US/ru-RU) berilmasa, natijalar yomon.
- Spark xotirasi umumiy (121 GiB): har bir model ishga tushganda kamida 15 GiB bo'sh qolishi kerak;
  FlashInfer autotune Qwen'da xotirani deyarli tugatgan — o'chirilgan.
- O'ylash inglizcha bo'lsa aniqroq (12/12 vs 11/12), yakuniy javob doim o'zbekcha.
