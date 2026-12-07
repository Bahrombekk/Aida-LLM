"""Bilim bazasini savollar to'plami bilan sinaydi (AI Control Plane'dagi rag_sinov.py savollari).

  scripts/kb/run.sh sinov.py                 faqat qidiruv: kutilgan so'z topilgan parchalarda bormi
  scripts/kb/run.sh sinov.py --javob         + Aida (Gemma, :8000) shu parchalarga tayanib javob beradi

Kalit so'z bo'yicha tekshiriladi: javob matni har safar boshqacha, raqam va nom esa o'zgarmaydi.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BILIM = os.environ.get("AIDA_BILIM_URL", "http://127.0.0.1:8098")
LLM = os.environ.get("AIDA_URL", "http://127.0.0.1:8000/v1/chat/completions")
MODEL = os.environ.get("AIDA_MODEL", "gemma-4-26b")

SAVOLLAR = [
    ("PCh-7 qaysi shaharda joylashgan?", [["Andijon", "Андижон", "Андижан", "Andijan"]]),
    ("ECh-1 nima degani?", [["elektr", "электро", "ta'minot", "снабжен"]]),
    ("ShCh nima bilan shug'ullanadi?", [["signal", "сигнал", "aloqa", "связ", "СЦБ", "SCB"]]),
    ("Temiryo'linfratuzilma AJ da nechta yo'l masofasi (PCh) bor?", [["26", "йигирма олти"]]),
    ("Afrosiyob poyezdi qanday tezlikda yuradi?", [["250", "230", "km/soat", "км/ч"]]),
    ("Qamchiq tunnelining uzunligi qancha?", [["19", "19,2", "19.2"]]),
    ("Angren-Pop temir yo'li qachon ishga tushirilgan?", [["2016"]]),
    ("O'zbekiston temir yo'llari qachon tashkil etilgan?", [["1994"]]),
    ("MVPS nima degani?", [["motor", "мотор", "vagon", "вагон"]]),
    ("Avtostsepka SA-3 nima uchun kerak?", [["ulash", "сцеп", "biriktir", "vagon", "вагон"]]),
    ("Yarim vagon (полувагон) nima bilan farq qiladi?", [["tom", "крыш", "ustki", "ochiq", "без крыши"]]),
    ("Sement tashish uchun qanday vagon ishlatiladi?", [["xopper", "хоппер", "hopper", "cement", "цемент"]]),
    ("Relsning kengligi O'zbekistonda qancha?", [["1520", "1 520"]]),
    ("Avtoblokirovka qanday ishlaydi?", [["blok-uchastok", "блок-участок", "svetofor", "светофор", "rels zanjiri", "рельсов"]]),
    ("Kontakt tarmog'i qanday kuchlanishda ishlaydi?", [["25 kV", "25 кВ", "25 kv", "27,5", "27.5"]]),
    ("Temir yo'l kesishmasida (pereezd) qanday qoidalar bor?",
     [["shlagbaum", "шлагбаум", "svetofor", "светофор", "signalizatsiya", "сигнализация", "ктқ", "ktq", "to'xta", "тўхта", "останов"]]),
    ("Yuk tashishda qanday hujjat rasmiylashtiriladi?", [["nakladnoy", "накладн", "buyurtmanoma", "заявк", "hujjat"]]),
    ("Xavfli yuklarni tashishda nima talab qilinadi?", [["xavfli", "опасн", "ruxsat", "разреш", "qoida", "правил"]]),
    ("Toshkent metrosida nechta liniya bor?", [["4", "to'rt", "четыре", "3"]]),
    ("Xitoy-Qirg'iziston-O'zbekiston temir yo'li haqida nima ma'lum?", [["Xitoy", "Кыргыз", "Qirg'iz", "China", "Kyrgyz"]]),
    ("Toshkent yo'lovchi vagonlari zavodi nima ishlab chiqaradi?", [["vagon", "вагон", "ta'mir", "ремонт", "telejka", "тележк"]]),
    ("Elektrovoz bilan teplovozning farqi nima?", [["kontakt", "контакт", "dizel", "дизел", "elektr", "электр"]]),
    ("nod kim?", [["bo'lim", "бўлим", "отделение"]]),
    ("pch-7 qayerda joylashgan?", [["Andijon", "Андижон", "Андижан"]]),
    ("shch nima bilan shug'ullanadi?", [["signal", "сигнал", "aloqa", "связ"]]),
    ("Qaysi vagonda tom bo'lmaydi?", [["yarim vagon", "полувагон", "poluvagon", "tomi yo'q", "tomsiz", "без крыши"]]),
    # muzey manbalaridan
    ("Muzeyda qanday vagon maketlari bor?", [["xopper", "yarimvagon", "sisterna", "platforma"]]),
]

TIZIM = ("Sen Aidasan. Quyidagi parchalar temir yo'l bilim bazasidan olingan. FAQAT shu parchalarga tayanib, savol "
         "tilida qisqa va aniq javob ber; har bir fakt yonida manba raqamini [1] ko'rinishida ko'rsat. Parchalarda javob "
         "bo'lmasa, \"bilim bazasida topa olmadim\" de — o'ylab topma.")


def sodda(matn: str) -> str:
    for belgi in ("‘", "’", "ʻ", "ʼ", "`"):
        matn = matn.replace(belgi, "'")
    return matn.casefold()


def bormi(javob: str, variantlar: list) -> bool:
    past = sodda(javob)
    return any(sodda(v) in past for v in variantlar)


def qidir(savol: str) -> dict:
    return json.load(urllib.request.urlopen(f"{BILIM}/qidir?" + urllib.parse.urlencode({"savol": savol, "soni": 5}), timeout=60))


def javob_ber(savol: str, hits: list) -> str:
    ctx = "\n\n".join(f"[{i}] Manba: {h['manba']}\n{h['matn']}" for i, h in enumerate(hits, 1))
    body = {"model": MODEL, "temperature": 0.2, "max_tokens": 700,
            "messages": [{"role": "system", "content": TIZIM}, {"role": "user", "content": f"{ctx}\n\nSavol: {savol}"}]}
    req = urllib.request.Request(LLM, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return (json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]["content"] or "").strip()


def main():
    javob_rejimi = "--javob" in sys.argv
    otdi = 0
    vaqtlar = []
    yiqilgan = []
    for savol, kutilgan in SAVOLLAR:
        boshi = time.monotonic()
        r = qidir(savol)
        hits = r["natijalar"]
        vaqtlar.append(r.get("vaqt_s", 0))
        matn = javob_ber(savol, hits) if javob_rejimi else " ".join(h["matn"] for h in hits)
        yaxshi = all(bormi(matn, g) for g in kutilgan)
        otdi += yaxshi
        print(f"{'OK  ' if yaxshi else 'YOQ '} {savol[:58]:58} ({time.monotonic() - boshi:.1f}s)")
        print("     manba: " + " | ".join(f"{h['manba'][:30]} [{h['toifa']}]" for h in hits[:3]))
        if javob_rejimi or not yaxshi:
            print("     javob: " + " ".join(matn.split())[:230])
        if not yaxshi:
            yiqilgan.append(savol)
    print("=" * 78)
    print(f"Natija ({'javob' if javob_rejimi else 'qidiruv'}): {len(SAVOLLAR)} ta savoldan {otdi} tasi to'g'ri | "
          f"qidiruv vaqti: o'rtacha {sum(vaqtlar) / len(vaqtlar):.2f} s, eng uzoq {max(vaqtlar):.2f} s")
    for s in yiqilgan:
        print("  o'tmadi:", s)
    return 0 if otdi == len(SAVOLLAR) else 1


if __name__ == "__main__":
    sys.exit(main())
