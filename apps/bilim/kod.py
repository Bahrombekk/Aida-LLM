"""Temir yo'l kodlarini odam tiliga o'giradi: bo'linma kodlari, qisqartmalar, ESR stansiya kodlari, vagon raqamlari.

Ma'lumot lug'at faylidan (lugat.json, scripts/kb/lugat.py quradi) olinadi; bu yerda hech narsa o'ylab topilmaydi.
Topilmagan kod "topilmadi" bo'lib qaytadi — model uni o'zi izohlamasligi kerak.

Tizimlardan (API) keladigan ma'lumot kodlarda bo'ladi, shuning uchun bu qatlam Aida'ning "tushunish" qismi.
"""
import difflib
import json
import os
import re

# kirill -> lotin (solishtirish uchun skelet; o'zbek va rus yozuvlari bir shaklga keladi)
KIR_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i", "й": "y",
    "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
    "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    "ў": "o", "қ": "k", "ғ": "g", "ҳ": "x",
}
# bo'linma kodlarining lotin shakli
BOLINMA_LAT = {"ПЧ": "PCH", "ЭЧ": "ECH", "ШЧ": "SHCH", "МТУ": "MTU", "ТЧ": "TCH", "ВЧД": "VCHD", "ПМС": "PMS"}
BOLINMA_RE = re.compile(r"(?<![\w])(ПЧ|ЭЧ|ШЧ|МТУ|ТЧ|ВЧД|ПМС|PCh|ECh|ShCh|MTU|TCh|VChD|PMS|PCH|ECH|SHCH|TCH|VCHD)"
                        r"[\s\-‑–]?(\d{1,2})(?!\d)", re.IGNORECASE)

# 1520 mm tarmog'idagi 8 xonali yuk vagoni raqamining birinchi raqami — vagon turi.
# Bilim bazasida faqat "4 — platforma" tasdiqlangan (muzey maketi 44499408), qolganlari umumiy tizimdan.
VAGON_TURI = {
    "2": "yopiq vagon (крытый)", "4": "platforma", "5": "xususiy (korxonaga tegishli) vagon",
    "6": "yarim vagon (полувагон)", "7": "sisterna (цистерна)", "8": "izotermik / refrijerator vagon",
    "9": "boshqa turdagi vagon (xopper, transportyor va h.k.)",
}


def skelet(s: str) -> str:
    """Nomni yozuvdan qat'i nazar bir shaklga keltiradi: Самарканд / Samarqand -> samarkand."""
    s = (s or "").casefold()
    s = re.sub(r"[ʻ‘’'`ʼ]", "", s)                       # o' -> o, g' -> g
    s = "".join(KIR_LAT.get(ch, ch) for ch in s)
    s = s.replace("q", "k").replace("kh", "x").replace("dj", "j").replace("dzh", "j").replace("h", "x")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"(.)\1+", r"\1", s)                       # takror harflar: Jizzax -> jizax
    return re.sub(r"\s+", " ", s).strip()


def bolinma_kaliti(harf: str, raqam: str) -> str:
    harf = harf.upper()
    return BOLINMA_LAT.get(harf, harf) + str(int(raqam))


def vagon_nazorat(raqam: str) -> int:
    """8 xonali vagon raqamining nazorat raqami: og'irliklar 2,1,2,1,2,1,2; ko'paytmalar raqamlari yig'indisi;
    natija yig'indini o'nga to'ldiradi. Bazadagi namuna bilan tekshirilgan: 44499408 -> 8."""
    jami = 0
    for i, ch in enumerate(raqam[:7]):
        k = int(ch) * (2 if i % 2 == 0 else 1)
        jami += k // 10 + k % 10
    return (10 - jami % 10) % 10


class Lugat:
    def __init__(self, yol: str):
        self.bor = os.path.exists(yol)
        d = json.load(open(yol, encoding="utf-8")) if self.bor else {}
        self.manba = d.get("manbalar", {})
        self.bolinma = {}                 # PCH7 -> {...}
        for b in d.get("bolinmalar", []):
            self.bolinma[b["kalit"]] = b
        self.qisqartma = {}               # ДСП / DSP -> {...}
        for q in d.get("qisqartmalar", []):
            for k in (q["kirill"], q["lotin"]):
                if k:
                    self.qisqartma[k.upper()] = q
        self.stansiya = d.get("stansiyalar", [])
        self.esr = {s["esr"]: s for s in self.stansiya}
        self.esr5 = {s["esr"][:5]: s for s in self.stansiya}
        self.st_skelet = [(skelet(s["nomi"]), s) for s in self.stansiya]
        self.bolinma_skelet = [(skelet(b["nomi"]), b) for b in self.bolinma.values()]

    # ------------------------------------------------------------------ alohida turlar
    def _bolinma(self, harf, raqam, kirish):
        b = self.bolinma.get(bolinma_kaliti(harf, raqam))
        if not b:
            tur = self.bolinma_turi(harf)
            return {"tur": "bo'linma kodi", "kirish": kirish, "topildi": False,
                    "izoh": (f"{tur} turidagi bo'linma, lekin bu raqamli filial ro'yxatda yo'q" if tur else "noma'lum kod"),
                    "manba": self.manba.get("bolinmalar", "")}
        return {"tur": "bo'linma kodi", "kirish": kirish, "topildi": True, "kod": f"{b['kirill']} / {b['lotin']}",
                "nomi": b["nomi"], "bolinma_turi": b["turi"], "vazifasi": b.get("vazifasi", ""),
                "tashkilot": b.get("tashkilot", ""), "manba": self.manba.get("bolinmalar", "")}

    def bolinma_turi(self, harf: str) -> str:
        q = self.qisqartma.get(harf.upper()) or self.qisqartma.get(BOLINMA_LAT.get(harf.upper(), harf.upper()))
        return q["nomi"] if q else ""

    def _vagon(self, raqam):
        togri = vagon_nazorat(raqam) == int(raqam[7])
        tur = VAGON_TURI.get(raqam[0], "")
        return {"tur": "vagon raqami (8 xonali)", "kirish": raqam, "topildi": togri,
                "nazorat_raqami": "to'g'ri" if togri else f"noto'g'ri (kutilgan {vagon_nazorat(raqam)}) — raqam xato yozilgan bo'lishi mumkin",
                "vagon_turi": tur or "birinchi raqam bo'yicha aniqlanmadi",
                "ishonch": "nazorat raqami — aniq hisob; tur — 1520 tarmog'i umumiy raqamlash tizimi bo'yicha "
                           "(bazada faqat 4 = platforma tasdiqlangan)"}

    def _esr(self, kod):
        s = self.esr.get(kod) or (self.esr5.get(kod) if len(kod) == 5 else None)
        if not s:
            return None
        return {"tur": "ESR stansiya kodi", "kirish": kod, "topildi": True, "esr": s["esr"], "nomi": s["nomi"],
                "punkt_turi": s.get("turi", ""), "bolim": (s["bolim"] + " temir yo'l bo'limi (отделение дороги)") if s.get("bolim") else "",
                "ESR_nima": "ЕСР / ESR — yagona tarmoq razmetkasi (единая сетевая разметка): har stansiyaning olti xonali kodi",
                "izoh": "nom ESR reyestrida ruscha yozilgan" + ("; 5 xonali kod — nazorat raqamisiz shakli" if len(kod) == 5 else ""),
                "manba": self.manba.get("stansiyalar", "")}

    def stansiya_qidir(self, nom: str, soni: int = 3):
        sk = skelet(nom)
        if len(sk) < 3:
            return []
        natija = []
        for s_sk, s in self.st_skelet:
            ball = difflib.SequenceMatcher(None, sk, s_sk).ratio()
            if s_sk.startswith(sk) or sk.startswith(s_sk.split(" ")[0]):
                ball = max(ball, 0.86)
            if ball >= 0.74:
                natija.append((ball, s))
        natija.sort(key=lambda x: -x[0])
        return [{"tur": "stansiya nomi", "kirish": nom, "topildi": True, "esr": s["esr"], "nomi": s["nomi"],
                 "punkt_turi": s.get("turi", ""),
                 "bolim": (s["bolim"] + " temir yo'l bo'limi (отделение дороги)") if s.get("bolim") else "", "moslik": round(b, 2),
                 "manba": self.manba.get("stansiyalar", "")} for b, s in natija[:soni]]

    def bolinma_nomdan(self, nom: str):
        sk = skelet(nom)
        out = []
        for b_sk, b in self.bolinma_skelet:
            shahar = b_sk.split(" ")[0]
            if len(shahar) >= 4 and shahar in sk.split(" "):
                out.append(self._bolinma(b["lotin"].split("-")[0], b["lotin"].split("-")[1], nom))
        return out

    # ------------------------------------------------------------------ umumiy kirish
    def izohla(self, matn: str) -> list:
        matn = (matn or "").strip()
        if not self.bor:
            return [{"xato": "lug'at qurilmagan (make bilim-lugat)"}]
        topilgan, band = [], []
        for m in BOLINMA_RE.finditer(matn):
            topilgan.append(self._bolinma(m.group(1), m.group(2), m.group(0)))
            band.append(m.span())
        for m in re.finditer(r"(?<!\d)(\d{8})(?!\d)", matn):
            topilgan.append(self._vagon(m.group(1)))
            band.append(m.span())
        for m in re.finditer(r"(?<!\d)(\d{5,6})(?!\d)", matn):
            r = self._esr(m.group(1))
            if r:
                topilgan.append(r)
                band.append(m.span())
        qolgan = matn
        for a, b in sorted(band, reverse=True):
            qolgan = qolgan[:a] + " " + qolgan[b:]
        for soz in re.findall(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ]{2,8}(?:-\d{1,4})?", qolgan):
            q = self.qisqartma.get(soz.upper())
            if q and (soz.isupper() or soz.upper() in (q["kirill"], q["lotin"].upper()) and any(c.isupper() for c in soz)) \
                    and not any(t.get("kod", "").startswith(q["kirill"]) for t in topilgan):
                topilgan.append({"tur": "qisqartma", "kirish": soz, "topildi": True, "kod": f"{q['kirill']} / {q['lotin']}",
                                 "nomi": q["nomi"], "ruscha": q.get("ruscha", ""), "inglizcha": q.get("inglizcha", ""),
                                 "izoh": q.get("izoh", ""), "manba": self.manba.get("qisqartmalar", "")})
        sozlar = re.sub(r"[\d\W_]+", " ", qolgan).strip()
        if not topilgan and len(sozlar) >= 3:
            topilgan += self.stansiya_qidir(sozlar)
            topilgan += self.bolinma_nomdan(sozlar)
            if not topilgan:
                for soz in sozlar.split():
                    if len(soz) >= 4:
                        topilgan += self.stansiya_qidir(soz, 2)
        return topilgan or [{"tur": "noma'lum", "kirish": matn, "topildi": False,
                             "izoh": "lug'atda topilmadi — taxmin qilma, bilim bazasidan qidir yoki aniqlashtir"}]
