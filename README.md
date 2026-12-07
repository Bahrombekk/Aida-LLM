# 🌅 Aida-LLM

**Aida** — NVIDIA DGX Spark'da to'liq lokal ishlaydigan shaxsiy o'zbekcha AI agent.
Internetdan qidiradi, Excel/Word/grafik yaratadi, rasmdagi jadvallarni o'qiydi, biznes bazalaridan
(faqat o'qish) hisobot tayyorlaydi, Telegram orqali ham ishlaydi. Hech qanday ma'lumot tashqi bulutga chiqmaydi.

## Arxitektura

```
 Foydalanuvchi ──► Open WebUI (:3000)  ──┐            Telegram ──► aida-bot
                    │ filtrlar:           │                          │ (o'z agent tsikli)
                    │  • tezlik (o'ylash  │                          │
                    │    chegarasi, halqa │                          │
                    │    himoyasi, tozal.)│                          │
                    │  • yengil suhbat ⚡ │                          │
                    ▼                     ▼                          ▼
   ┌─────────── Modellar (vLLM 0.31) ───────────┐      ┌──── Asboblar ────────────────────┐
   │ Aida / Aida Tez : Gemma 4 26B-A4B NVFP4  │      │ internet: SearXNG (:8095)        │
   │   (unsloth) + MTP k=2, :8000, ~45-69 tok/s    │      │ sahifa/brauzer: Playwright (:8097)│
   │ Aida Pro : Qwen3.8 27B NVFP4 + MTP, :8001 │      │ chuqur tadqiqot, valyuta (CBU)   │
   │ Embedding : bge-m3 (Ollama, :11435)        │      │ bazalar: SQLite/PostgreSQL (o'qish)│
   └────────────────────────────────────────────┘      │ rasmlardan Excel                 │
                                                        │ kod: Jupyter (:8888)             │
                                                        │ Linux kompyuter: Open Terminal (:8099)│
                                                        │ fayllar: http://…:8090           │
                                                        └──────────────────────────────────┘
```

## Tuzilma

```
Aida-LLM/
├── apps/                    Aidaning o'z kodi
│   ├── bilim/               temir yo'l bilim bazasi xizmati: gibrid qidiruv (qidiruv.py), kodlar (kod.py),
│   │                        server.py; lugat/atamalar.md — tekshirilgan kodlar lug'ati
│   ├── bot/                 Telegram bot (aida_bot.py, Dockerfile)
│   ├── browser/             brauzer xizmati (Playwright API)
│   ├── jupyter/             kod bajarish muhiti (Dockerfile)
│   ├── monitoring/          harorat kuzatuvi
│   └── webui/               Open WebUI ichiga o'rnatiladigan qismlar
│       ├── tools/           internet.py, baza.py, rasm.py, bilim.py
│       ├── filters/         tezlik.py (o'ylash chegarasi 32/512/1024), yengil.py ("Yengil suhbat")
│       ├── prompts/         aida.md — tizim prompti
│       ├── install/         install_tool.py, install_filter.py, make_aida.py
│       └── branding/        logotip generatori
├── deploy/                  ishga tushirish
│   ├── compose.yaml         yordamchi xizmatlar, Open WebUI va bot — bitta faylda
│   ├── models/              gemma.sh (:8000), qwen.sh (:8001), ocr.sh / embedding.sh (:8002),
│   │                        qwen36.sh (sinov), restart-all.sh (navbat bilan qayta ishga tushirish)
│   ├── install-webui.sh     asbob/filtr/modellarni Open WebUI'ga o'rnatish
│   ├── searxng/             qidiruv tizimi sozlamasi (namuna)
│   └── systemd/             aida-harorat.service
├── scripts/
│   ├── env.sh               yo'llar: AIDA_ROOT, AIDA_VAR, AIDA_MODELS
│   ├── compose.sh           docker compose + yo'llar + maxfiy kalitlar
│   ├── deploy.sh            kompyuterdan Spark'ga yetkazish
│   ├── set-telegram-token.sh
│   ├── db/                  sanitize_db.py, readonly_role.sql
│   └── kb/                  bilim bazasi: yukla.py, indeks.py, lugat.py, katalog.py, tasdiqla.py,
│                            sinov.py (qidiruv), agent_sinov.py (uslub va asboblar), run.sh
├── eval/
│   ├── suite/               aida_eval.py (31 savol), compare.py
│   ├── bench/               tezlik, kesh, MTP o'lchovlari
│   ├── experiments/         bir martalik A/B tajribalar
│   └── results/             saqlangan natijalar
├── training/drafter/        o'zbekcha MTP taxminchisini o'qitish
├── tools/quantize/          lm_head ni FP8 ga o'tkazish
├── docs/research/           tadqiqot natijalari va tajriba rejalari
├── Makefile                 kundalik buyruqlar (make help)
│
└── var/                     git'ga kirmaydi — faqat Spark'da
    ├── secrets/             jupyter_token, terminal_key, owui_secret, telegram_token, pg/*.dsn, searxng/
    ├── data/                owui/ (suhbatlar, sozlamalar), terminal-home/, bot/, bazalar/, workspace/, branding/,
    │                        bilim/ (temir yo'l bilim bazasi)
    ├── models/              modellar (~198 GB)
    ├── train/               o'qitish ishchi papkasi va ma'lumotlari
    ├── eval_out/  logs/  backups/  venv/  bin/
```

Qoida: **kod faqat repozitoriyda, `var/` da faqat ma'lumot.** Konteynerlar kod fayllarini to'g'ridan-to'g'ri
repozitoriydan ulaydi. `~/aida` va `~/models` — `var/` va `var/models/` ga qulaylik uchun havolalar.

## Ishlatish (Spark'da, repozitoriy ildizidan)

```bash
make help            # buyruqlar ro'yxati
make up              # yordamchi xizmatlar, Open WebUI va bot
make ps              # holat
make logs s=bot      # loglar
make restart-bot     # asbob yoki prompt o'zgargach
make install-webui   # asbob/filtr/modellarni Open WebUI'ga qayta o'rnatish
make models          # Qwen va Gemma'ni navbat bilan qayta ishga tushirish

deploy/models/gemma.sh                      # bitta modelni (qayta) ishga tushirish
MTP_K=3 deploy/models/gemma.sh              # sinov uchun parametr bilan
```

Model skriptlarida KV-kesh hajmi `--kv-cache-memory-bytes` bilan aniq beriladi (`KV_BYTES` bilan
o'zgartiriladi): foiz bilan berilganda modellar birga ishga tushsa, hisob adashadi. Shuning uchun modellarni
hech qachon birga emas, `make models` bilan navbatma-navbat ishga tushiring.

## Yangilash

```bash
# kompyuterdan: avval git push, keyin
bash scripts/deploy.sh          # Spark'da git pull + Open WebUI asbob/filtr/modellari
bash scripts/deploy.sh bot      # + Telegram botni qayta qurish
```

Bot va brauzer konteynerlariga kod fayllari bittalab ulangan: `git pull` dan keyin ular eski nusxani
ko'rib turadi, shuning uchun `make restart-bot` (yoki `scripts/compose.sh up -d --force-recreate browser`) kerak.

## Sozlama va maxfiy fayllar

- Yo'llar `scripts/env.sh` da aniqlanadi; boshqa joyga ko'chirish uchun `.env.example` ni `.env` qilib oling.
- Maxfiy fayllar faqat `var/secrets/` da turadi va repozitoriyga kirmaydi. `scripts/compose.sh` ularni
  o'qib, konteynerlarga uzatadi. Yangi o'rnatishda: `openssl rand -hex 24 > var/secrets/jupyter_token`
  (xuddi shunday `terminal_key`, `owui_secret`), bot tokeni uchun `scripts/set-telegram-token.sh`.
- O'qitish (`training/drafter/`) `var/train/` ichida, skriptlar nusxasi bilan ishlaydi (konteyner shu papkani
  ulaydi): qayta o'qitishdan oldin `cp training/drafter/*.{sh,py} var/train/`.

## Temir yo'l bilim bazasi

Aida temir yo'lga oid savollarga o'ylab topmasdan, hujjatga tayanib va manbasini ko'rsatib javob beradi.
Baza to'liq lokal: matn, vektorlar va qidiruv Spark'da, hech narsa tashqariga chiqmaydi.

| | |
|---|---|
| Hujjatlar | 520 ta, 14 toifada (qonunchilik, standartlar, atamalar, harakat tarkibi, infratuzilma, tashkilot, yuk-logistika, xalqaro, xavfsizlik, metro, darsliklar, umumiy, yangiliklar, muzey) |
| Bo'laklar | 73 508 (manbadagi 105 831 tadan: 26 086 tasi lex.uz sahifasidagi tugma yozuvlari yoki juda qisqa, 5 709 tasi takror, 528 tasi qolip satr) |
| Vektorlar | `Qwen3-Embedding-4B` (2560 o'lcham), `deploy/models/embedding.sh qwen4b` — :8002 |
| Saqlash | `var/data/bilim/bilim.db` (SQLite + FTS5, 102 MB) va `vektorlar.f16` (358 MB) |
| Xizmat | `aida-bilim`, :8098 (faqat lokal), qidiruv 0,2–0,3 s |
| Asboblar | `temir_yol_bilimi(savol, toifa)` — qidiruv; `kod_izohla(matn)` — kodlarni odam tiliga o'girish; `tuzatish_taklif(...)` — foydalanuvchi tuzatishini saqlash. Open WebUI'da Aida va Aida Pro'ga biriktirilgan |
| Sinov | 27 savol: qidiruv 26/27, Aida javobi bilan 26/27 (2026-12-07) |

Manbalar: AI Control Plane bilim bazasi (518 hujjat) va muzey avatari bazasi (savol-javoblar va manbalar).
Qidiruv usuli AI Control Plane'dan ko'chirilgan: ma'no yaqinligi + savoldagi so'zlar (lotin, o'zbek kirill va
ruscha atama jufti) + noyob atama + qisqartmaning aynan mosligi; bitta hujjatdan ko'pi bilan ikki bo'lak.

Har hujjatda toifa, **ishonch darajasi** (rasmiy, meyor, darslik, rasmiy-sayt, ensiklopediya, yangilik, ichki, boshqa)
va **hudud** (UZ, RU, xalqaro) bor — asbob ularni modelga uzatadi, model rasmiy hujjatni Vikipediyadan ustun qo'yadi.

```bash
make bilim-katalog          # var/data/bilim/katalog.csv — hujjatlar ro'yxati (Excel'da ochiladi)
make bilim-sinov            # 27 savol bilan qidiruvni sinash;  a=--javob — Aida javobi bilan
make bilim-qur              # manbalardan qayta yig'ish + indeks (o'zgarmagan bo'laklar qayta vektorlanmaydi)
```

### Temir yo'lchi kabi javob berish

Tizim promptidagi "Temir yo'l mutaxassisi" bo'limi Aida'ning uslubini belgilaydi: rasmiy, aniq; avval javob, keyin
tushuntirish (nima, kimga tegishli, nimaga javob beradi), oxirida "Asos:" — hujjat nomi va raqami. Parchalarni
ko'chirmaydi, xulosa chiqaradi; manbalar zid bo'lsa ishonch tartibi bo'yicha tanlaydi va zidlikni ochiq aytadi.

### Kodlarni tushunish (API'ga tayyorgarlik)

Temir yo'l dasturlari ma'lumotni kodlarda beradi. `kod_izohla` ularni `apps/bilim/lugat/atamalar.md` va ESR reyestri
bo'yicha izohlaydi — hech narsa taxmin qilinmaydi, topilmasa "topildi": false qaytadi:

| Kirish | Natija |
|---|---|
| `ПЧ-7`, `PCh-7`, `pch7`, `Andijon masofasi` | Andijon temir yo'l masofasi, «Temiryo'linfratuzilma» AJ filiali (44 ta filial: ПЧ, ЭЧ, ШЧ, МТУ) |
| `ДСП`, `СЦБ`, `МВПС`, `ГУ-45` … | qisqartma: o'zbekcha, ruscha, inglizcha nomi va izohi (39 ta) |
| `727809` (yoki 5 xonali `72780`), `Samarqand` | ESR stansiya kodi ↔ stansiya (437 ta; nomlar reyestrda ruscha) |
| `44499408` | 8 xonali vagon raqami: nazorat raqami tekshiriladi, birinchi raqam bo'yicha vagon turi |

Vagon turi birinchi raqamdan 1520 tarmog'ining umumiy raqamlash tizimi bo'yicha aniqlanadi; bazada faqat
"4 — platforma" tasdiqlangan, qolganlarini rasmiy hujjat bilan tekshirish kerak. Yangi kod yoki filial —
`atamalar.md` ga manbasi bilan qo'shiladi, so'ng `make bilim-lugat`.

### Rahbarlar uchun hisobot va diagrammalar

Statistika, dinamika, solishtirish yoki "hisobot" so'ralganda Aida shu tartibda javob beradi: **Xulosa** (eng muhim
raqam va yo'nalish) → **Asosiy ko'rsatkichlar** jadvali → **Diagramma** → **Tahlil** (2–3 band) → **Asos** (manba va yil).
Raqam ham, yil ham faqat manbadan; manbada yo'q raqamga diagramma chizilmaydi.

Diagrammalar bir xil rasmiy uslubda `apps/jupyter/aida_grafik.py` bilan chiziladi (Jupyter'da `/opt/aida`, PNG
`var/data/workspace/fayllar/` ga tushadi va chatda `http://192.168.8.165:8090/...` orqali ko'rinadi):

| Funksiya | Qachon |
|---|---|
| `kpi([(nom, qiymat, birlik, o'zgarish_%), ...], sarlavha)` | 2–4 ta asosiy raqam (kartochkalar, o'sish/kamayish belgisi bilan) |
| `chiziq(yillar, {"Nomi": qiymatlar}, sarlavha)` | vaqt bo'yicha o'zgarish; notekis yillar haqiqiy oraliqda, oxirida qiymat va o'zgarish % |
| `ustun(nomlar, qiymatlar, sarlavha, ajrat=...)` | solishtirish; ko'p yoki uzun nomlarda avtomatik gorizontal |
| `guruh_ustun(nomlar, {"2023": [...], "2024": [...]}, sarlavha)` | bir necha yil yoki ko'rsatkichni yonma-yon solishtirish |
| `doira(nomlar, qiymatlar, sarlavha)` | tarkib va ulush (6 tadan ortig'i "Boshqalar"ga) |

Tuzilma va jarayonlar (tashkiliy tuzilma, hujjat aylanishi) mermaid diagrammasi bilan ko'rsatiladi — Open WebUI uni
chatda chizadi. Fayl serveri faqat mahalliy tarmoqda (192.168.8.165) ochiladi; Tailscale orqali kirilganda diagramma
rasmlari ko'rinmasligi mumkin.

### Murakkab Excel'lar

`apps/jupyter/aida_excel.py` (Jupyter'da `from aida_excel import ...`) — Aida murakkab fayllarni avval tushunadi, keyin hisoblaydi:

| Funksiya | Nima qiladi |
|---|---|
| `tuzilma(fayl)` | faylning xaritasi: varaqlar (yashirinlari ham), jadvallar, ko'p qatorli birlashgan sarlavhalar, "Jami" qatorlari, matnli raqamlar, kod ustunlari (ESR, INN — yig'ilmaydi), formulalar va varaqlararo bog'lanish yo'nalishi, tanlov ro'yxatlari, nomli diapazonlar, blankadagi to'ldiriladigan joylar |
| `oqi(fayl, varaq, jadval)` | DataFrame: sarlavhalar birlashtirilgan ("2024-yil · Reja"), matnli raqamlar songa, "Jami" qatorlari ajratilgan |
| `hisobot(fayl, {"Varaq": df}, ...)` | rasmiy Excel: sarlavha, manba, jonli `SUBTOTAL` jami, son/foiz formatlari, filtr, muzlatilgan sarlavha, Excel diagrammasi |
| `shablon_toldir(shablon, yangi, kataklar, jadval)` | mavjud blankani bezagi va formulalari bilan saqlab to'ldiradi (asl fayl o'zgarmaydi) |
| `solishtir(a, b, kalit)` / `birlashtir(fayllar)` | ikki jadval farqi / ko'p faylni bitta jadvalga |

**Bitta faylda ishlash (odam Excel'da ishlagandek).** `ishchi(fayl)` yuklangan faylning tahrirlanadigan nusxasini
`var/data/workspace/fayllar/` da bir marta yaratadi; keyingi o'zgarishlar o'sha faylda: `tahrir`, `ustun_qosh`
(formula shabloni `=E{r}/D{r}`), `qator_qosh` ("Jami" dan oldin, formulalar va SUM diapazonlari kengayadi),
`qator_ochir` (diapazonlar qisqaradi), `varaq_yoz`, `orqaga` (har o'zgarishdan oldin `.versiyalar/` ga nusxa).
Har saqlashdan keyin `.korish/<nom>.html` yangilanadi va Open WebUI asbobi `excel_korish` uni chatning o'zida
Excel ko'rinishida ochadi (varaq tablari, ustun harflari, qator raqamlari, ranglar, birlashgan kataklar, formulalar
`pycel` bilan hisoblangan). Kod: `apps/jupyter/aida_tahrir.py`, `apps/webui/tools/excel_korish.py`.

Formatlar: `.xlsx .xlsm` to'liq (formulalar, birlashgan kataklar); `.xls .xlsb .ods` qiymatlar (`python-calamine`);
`.csv` kodlashi avtomatik (UTF-8 / Windows-1251). Sinov fayllari: `var/data/workspace/sinov_excel/`.

### O'rganish: tasdiqlangan javoblar

Foydalanuvchi Aida'ni tuzatsa ("yo'q, to'g'risi ..."), Aida `tuzatish_taklif` bilan uni
`var/data/bilim/tuzatish/takliflar.jsonl` ga yozadi. Tuzatish darhol bazaga kirmaydi — egasi tasdiqlaydi:

```bash
make bilim-tasdiqla               # kutilayotgan tuzatishlar
make bilim-tasdiqla a="3 5"       # tasdiqlash (a=--hammasi; rad etish: a="--rad 4")
make bilim-qur                    # tasdiqlanganlar bazaga qo'shiladi
```

Tasdiqlangan javob eng ishonchli manba hisoblanadi: qidiruvda ustunlik oladi va boshqa manbalardan ustun turadi.
Model qayta o'qitilmaydi — faktni qayta o'qitish xatoni ko'paytiradi, tasdiqlangan baza esa tekshirib bo'ladigan
va tuzatsa bo'ladigan o'rganish.

```bash
make bilim-sinov                  # qidiruv sinovi (27 savol)
scripts/kb/run.sh agent_sinov.py  # Aida'ning o'zi: asbob tanlash va javob uslubi (8 holat)
```

**Tuzatish.** `katalog.csv` dan kerakli qatorlarni `var/data/bilim/tuzatishlar.csv` ga ko'chirib (`kalit` ustuni
shart), `toifa`, `ishonch`, `hudud`, `sarlavha` yoki `faol` (0 — bazadan chiqarish) ni o'zgartiring, so'ng `make bilim-qur`.
**Yangi hujjat.** Matnni `var/data/bilim/hujjatlar/<toifa>/<nom>.txt` (yoki `.md`) qilib qo'ying, so'ng `make bilim-qur`.
Vektorlash GPU'ni to'liq yuklaydi va platani 90 °C dan oshiradi — `indeks.py` harorat 78 °C ga yetganda
to'xtab, sovishini kutadi (`AIDA_HARORAT_CHEGARA`).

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

**Yechim (`training/drafter/`):** taxminchi (Gemma 4 assistant, 4 qatlam) 16 400 ta Aida javobida (80% o'zbekcha)
Gemma taqsimotiga KL-distillatsiya bilan o'qitildi (~15 soat Spark'da). Natija:

| | Oldin | Keyin |
|---|---|---|
| O'zbekcha javob, Gemma bilan mos kelish (1-qadam) | 55.3% | **82.2%** |
| O'zbekcha, vLLM'da qabul qilingan taxminlar | 9.4% | **29.3%** |
| O'zbekcha javob tezligi | 43.8 tok/s | **70.5 tok/s** |
| Inglizcha / ruscha tezlik | 69.8 / 68.0 | 66.1 / 64.8 (−5%) |

O'qitilgan taxminchi Spark'da: `var/models/gemma4-26b-assistant-uz` (840 MB, repozitoriyga kirmaydi).
Eskisiga qaytish: `DRAFTER=/models/gemma4-26b-assistant deploy/models/gemma.sh`.

## Muhim saboqlar

- Model parametrlarida `thinking_token_budget` bo'lmasin — Open WebUI ularni filtrdan **keyin** qo'llaydi.
- SearXNG'ga `language` (en-US/ru-RU) berilmasa, natijalar yomon.
- Spark xotirasi umumiy (121 GiB): har bir model ishga tushganda kamida 15 GiB bo'sh qolishi kerak;
  FlashInfer autotune Qwen'da xotirani deyarli tugatgan — o'chirilgan.
- O'ylash inglizcha bo'lsa aniqroq (12/12 vs 11/12), yakuniy javob doim o'zbekcha.
