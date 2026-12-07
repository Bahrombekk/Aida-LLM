"""
title: Temir yo'l bilimi (Aida)
description: Temir yo'l bilim bazasi — qidiruv, kodlarni izohlash (bo'linma, ESR stansiya, vagon raqami) va tuzatishlarni saqlash.
version: 1.1
"""
import json
import os
import urllib.parse
import urllib.request

BILIM_URL = os.environ.get("AIDA_BILIM_URL", "http://127.0.0.1:8098")

ISHONCH = {
    "tasdiqlangan": "egasi tasdiqlagan javob — eng ishonchli", "rasmiy": "rasmiy hujjat (qonun, qaror, nizom)",
    "meyor": "standart yoki yo'riqnoma", "darslik": "darslik", "rasmiy-sayt": "rasmiy sayt", "ichki": "ichki ma'lumot",
    "ensiklopediya": "ensiklopediya (Vikipediya)", "yangilik": "yangilik", "xalqaro-tashkilot": "xalqaro tashkilot hujjati",
    "boshqa": "",
}


def _get(yol: str, **params) -> dict:
    return json.load(urllib.request.urlopen(f"{BILIM_URL}{yol}?" + urllib.parse.urlencode(params), timeout=60))


class Tools:
    def temir_yol_bilimi(self, savol: str, toifa: str = "") -> str:
        """
        Temir yo'l bilim bazasidan (lokal, 500+ hujjat) savolga mos parchalarni topadi. Temir yo'lga oid HAR QANDAY
        savolda, hatto oddiy ta'rif bo'lsa ham, avval shuni chaqir: O'zbekiston temir yo'llari tuzilmasi va bo'linmalari
        (PCh, ECh, ShCh, NOD...), qonun va qoidalar, PTE, atama va qisqartmalar, vagon va lokomotivlar, signalizatsiya,
        yuk tashish va tariflar, xavfsizlik, metro, xalqaro koridorlar, temir yo'l muzeyi. Parchalarni ko'chirma —
        o'qib, xulosa chiqar; asosiy manbani ko'rsat. Parchalarda javob bo'lmasa — shunday de, o'ylab topma.
        :param savol: Qidiriladigan savol — foydalanuvchi so'zlari bilan, to'liq gap shaklida (qisqartmalarni o'zgartirma).
        :param toifa: Ixtiyoriy. Qidiruvni bitta toifa bilan cheklash: qonunchilik, standartlar, atamalar,
            harakat-tarkibi, infratuzilma, tashkilot, yuk-logistika, xalqaro, xavfsizlik, metro, darsliklar, umumiy,
            yangiliklar, muzey. Aniq bilmasang bo'sh qoldir.
        """
        try:
            r = _get("/qidir", savol=savol, soni=6, toifa=toifa or "")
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
            "eslatma": "Faqat shu parchalarga tayan, lekin ko'chirma — xulosa chiqar. Ishonch tartibi: tasdiqlangan > "
                       "rasmiy hujjat > standart > darslik > ensiklopediya > yangilik. Zidlik bo'lsa, ochiq ayt.",
        }, ensure_ascii=False)

    def kod_izohla(self, matn: str) -> str:
        """
        Temir yo'l kodlari va raqamlarini rasmiy lug'at bo'yicha odam tiliga o'giradi. Matnda kod, raqam yoki rasmiy
        nom uchrasa chaqir — o'zing taxmin qilib izohlama: bo'linma kodi (ПЧ-7 / PCh-7, ЭЧ-1, ШЧ-5, МТУ-2), qisqartma
        (ДСП, ДНЦ, СЦБ, ПТЭ, МВПС, ГУ-45...), ESR stansiya kodi (6 xonali, masalan 727809), 8 xonali vagon raqami
        (nazorat raqami tekshiriladi), stansiya yoki bo'linma nomi (Samarqand, Andijon masofasi). Tizimlardan (API)
        kelgan ma'lumotdagi kodlarni ham shu bilan izohla. "topildi": false bo'lsa — bu kodni bilmasligingni ayt.
        :param matn: Kod, raqam, nom yoki ularni o'z ichiga olgan qisqa matn (500 belgigacha).
        """
        try:
            return json.dumps(_get("/kod", matn=matn), ensure_ascii=False)
        except Exception as e:
            return json.dumps({"xato": f"Lug'at xizmati javob bermadi: {type(e).__name__}"}, ensure_ascii=False)

    def tuzatish_taklif(self, savol: str, togri_javob: str, manba: str = "", izoh: str = "") -> str:
        """
        Foydalanuvchi javobingni tuzatsa yoki aniq ma'lumot bersa ("yo'q, to'g'risi ...", "aslida ...") — to'g'ri
        ma'lumotni keyingi safar uchun saqlaydi. Egasi tasdiqlagach bilim bazasiga eng ishonchli manba sifatida qo'shiladi.
        Faqat foydalanuvchi aniq aytgan ma'lumotni yoz; o'zingdan qo'shma. Saqlangach, buni foydalanuvchiga qisqa ayt.
        :param savol: Qaysi savolga tegishli (to'liq gap shaklida).
        :param togri_javob: Foydalanuvchi bergan to'g'ri javob — uning so'zlari asosida, to'liq.
        :param manba: Foydalanuvchi aytgan manba (hujjat, buyruq raqami), bo'lmasa bo'sh.
        :param izoh: Nima noto'g'ri bo'lgani haqida qisqa izoh (ixtiyoriy).
        """
        body = json.dumps({"savol": savol, "javob": togri_javob, "manba": manba, "izoh": izoh}).encode()
        try:
            req = urllib.request.Request(f"{BILIM_URL}/tuzatish", body, {"Content-Type": "application/json"})
            return json.dumps(json.load(urllib.request.urlopen(req, timeout=30)), ensure_ascii=False)
        except Exception as e:
            return json.dumps({"xato": f"Tuzatish saqlanmadi: {type(e).__name__}"}, ensure_ascii=False)
