"""
title: Temir yo'l bilimi (Aida)
description: Temir yo'l bilim bazasidan qidiradi — qonunlar, qoidalar, atamalar, texnika, UTY tuzilmasi, muzey.
version: 1.0
"""
import json
import os
import urllib.parse
import urllib.request

BILIM_URL = os.environ.get("AIDA_BILIM_URL", "http://127.0.0.1:8098")

ISHONCH = {
    "rasmiy": "rasmiy hujjat (qonun, qaror, nizom)", "meyor": "standart yoki yo'riqnoma", "darslik": "darslik",
    "rasmiy-sayt": "rasmiy sayt", "ichki": "ichki ma'lumot", "ensiklopediya": "ensiklopediya (Vikipediya)",
    "yangilik": "yangilik", "xalqaro-tashkilot": "xalqaro tashkilot hujjati", "boshqa": "",
}


class Tools:
    def temir_yol_bilimi(self, savol: str, toifa: str = "") -> str:
        """
        Temir yo'l bilim bazasidan (lokal, 500+ hujjat) savolga mos parchalarni topadi. Temir yo'lga oid HAR QANDAY
        savolda ishlat: O'zbekiston temir yo'llari tuzilmasi va bo'linmalari (PCh, ECh, ShCh, NOD...), qonun va
        qoidalar, PTE, atama va qisqartmalar, vagon va lokomotivlar, signalizatsiya, yuk tashish va tariflar,
        xavfsizlik, metro, xalqaro koridorlar, temir yo'l muzeyi. Javobni FAQAT qaytgan parchalarga tayanib yoz,
        fakt yonida manba raqamini [1] ko'rinishida ko'rsat. Parchalarda javob bo'lmasa — shunday de, o'ylab topma.
        :param savol: Qidiriladigan savol — foydalanuvchi so'zlari bilan, to'liq gap shaklida (qisqartmalarni o'zgartirma).
        :param toifa: Ixtiyoriy. Qidiruvni bitta toifa bilan cheklash: qonunchilik, standartlar, atamalar,
            harakat-tarkibi, infratuzilma, tashkilot, yuk-logistika, xalqaro, xavfsizlik, metro, darsliklar, umumiy,
            yangiliklar, muzey. Aniq bilmasang bo'sh qoldir.
        """
        try:
            q = urllib.parse.urlencode({"savol": savol, "soni": 6, "toifa": toifa or ""})
            r = json.load(urllib.request.urlopen(f"{BILIM_URL}/qidir?{q}", timeout=60))
        except Exception as e:
            return json.dumps({"xato": f"Bilim bazasi xizmati javob bermadi: {type(e).__name__}"}, ensure_ascii=False)
        hits = r.get("natijalar") or []
        if not hits:
            return json.dumps({"natija": "Bilim bazasida bu savolga mos ma'lumot topilmadi.", "izoh": r.get("izoh", "")},
                              ensure_ascii=False)
        parchalar = []
        for n, h in enumerate(hits, 1):
            manba = h["manba"] + (f", {h['joy']}" if h.get("joy") else "")
            tur = ISHONCH.get(h.get("ishonch", ""), "")
            if h.get("hudud") == "RU":
                tur = (tur + "; Rossiya hujjati — O'zbekistonda qo'llanishi tasdiqlanmagan").strip("; ")
            parchalar.append({"n": n, "manba": manba, "manba_turi": tur, "matn": h["matn"]})
        return json.dumps({
            "parchalar": parchalar,
            "eslatma": "Faqat shu parchalarga tayan. Rasmiy hujjat boshqa manbaga zid bo'lsa, rasmiy hujjatga ishon. "
                       "Manba raqamini ko'rsat.",
        }, ensure_ascii=False)
