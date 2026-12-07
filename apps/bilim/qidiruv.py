"""Temir yo'l bilim bazasida gibrid qidiruv (lokal: SQLite FTS5 + numpy).

Usul AI Control Plane'dagi (server) qidiruvdan ko'chirilgan — u yerda 105 ming bo'lakda
o'lchab sozlangan. To'rt tarmoqdan nomzod yig'iladi, keyin birgalikda saralanadi:

  1. Ma'no yaqinligi — savol vektori bilan kosinus (asosiy o'lchov).
  2. Savoldagi so'zlar — to'liq matn indeksi, prefiks bilan. Har so'z uch shaklda izlanadi:
     lotin, o'zbek kirill (mexanik o'girish) va ruscha atama jufti (rels -> рельс).
  3. Noyob atama — korpusda kam uchraydigan so'z mos kelsa, to'g'ridan-to'g'ri ustunlik.
  4. Qisqartma — GU-45, МВПС, PCh-7 kabi atamalar matndan aynan izlanadi.

Bitta hujjatdan ko'pi bilan ikkita bo'lak olinadi, topilgan bo'lakka qo'shni bo'laklar ulanadi.
"""
import json
import os
import re
import sqlite3
import threading
import urllib.request

import numpy as np

# ------------------------------------------------------------------ sozlamalar (serverdagi qiymatlar)
NOMZOD = 200            # har tarmoqdan nechta nomzod
SOZ_ULUSH = 0.18        # so'z bo'yicha moslik qancha qo'shadi (eng kattasiga nisbatan)
HUJJATDAN = 2           # bitta hujjatdan ko'pi bilan nechta bo'lak
NOYOB_CHEGARA = 2000    # atama shundan kam bo'lakda uchrasa — noyob
NOYOB_NECHTA = 6        # har noyob atamadan nechta nomzod
NOYOB_ATAMA = 8         # nechta atama tekshiriladi
NOYOB_BALL = 0.18       # noyob atama mos kelgandagi ustunlik
QISQARTMA_CHEGARA = 1000  # shundan ko'p uchrasa — qisqartma emas, oddiy so'z
ENG_KAM_BALL = 0.25
TASDIQ_BALL = 0.10      # egasi tasdiqlagan javob mos kelganda qo'shimcha ustunlik

# Qwen3-Embedding savolni ko'rsatma bilan, hujjatni qo'shimchasiz vektorlaydi
KORSATMA = "Instruct: Berilgan savolga javob beradigan hujjat parchasini top\nQuery: "

ABBR_IN_QUERY = re.compile(r"\b([A-Za-zА-Яа-яЁё]{2,8}(?:[\-‑–][0-9]{1,4})?)\b")
NOT_ABBR = {
    "NIMA", "QANDAY", "KIM", "SHU", "BU", "VA", "UCHUN", "DEGANI", "QAYSI",
    "QAYERDA", "QANCHA", "NECHTA", "ЧТО", "КАК", "ГДЕ", "ЭТО", "WHAT", "HOW",
}
# Temir yo'l bo'linmalarining lotin/kirill juftliklari (umumiy transliteratsiya emas)
SCRIPT_PAIRS = {
    "PCH": "ПЧ", "ECH": "ЭЧ", "TCH": "ТЧ", "SHCH": "ШЧ", "VCHD": "ВЧД",
    "NOD": "НОД", "MTU": "МТУ", "PMS": "ПМС", "DSP": "ДСП", "DNC": "ДНЦ",
    "EDS": "ЕДС", "TSMD": "ЦМД", "VCHN": "ВЧН", "OPMS": "ОПМС",
    "MVPS": "МВПС", "SCB": "СЦБ", "PTE": "ПТЭ", "PTOL": "ПТОЛ",
}
SCRIPT_PAIRS.update({cyr: lat for lat, cyr in list(SCRIPT_PAIRS.items())})

TOXTAM = {
    "nima", "qanday", "qancha", "nechta", "qaysi", "qayerda", "uchun",
    "kerak", "boladi", "degani", "haqida", "bilan", "ishlaydi",
    "temir", "qilinadi", "yoki", "farq", "что", "как", "где", "это",
    "сколько", "какой", "нужно", "what", "how", "many", "does", "the",
}
# Korpusdagi har hujjatda "temir yo'l" bor — u hech narsani ajratmaydi
TOXTAM_OZAK = ("temiryo", "yol", "железнодорож", "железнодоро", "железн", "дорог")

# O'zbekcha o'zak -> ruscha o'zak (faqat temir yo'l atamalari)
ATAMA_JUFTI = {
    "rels": "рельс", "shpala": "шпал", "ballast": "балласт", "kengli": "ширин", "kolei": "колеи",
    "iz": "колеи", "strelka": "стрелочн", "peregon": "перегон", "kesishma": "переезд",
    "pereezd": "переезд", "shlagbaum": "шлагбаум", "svetofor": "светофор", "signal": "сигнал",
    "aloqa": "связ", "markazlash": "централизац", "blokirovka": "блокировк", "kontakt": "контактн",
    "tarmo": "сет", "kuchlanish": "напряжен", "podstansiya": "подстанц", "elektr": "электр",
    "lokomotiv": "локомотив", "elektrovoz": "электровоз", "teplovoz": "тепловоз", "parovoz": "паровоз",
    "elektropoyezd": "электропоезд", "poyezd": "поезд", "vagon": "вагон", "tom": "крыш", "yarim": "полу",
    "sisterna": "цистерн", "xopper": "хоппер", "platforma": "платформ", "refrijerator": "рефрижератор",
    "dumpkar": "думпкар", "telejka": "тележк", "gildira": "колёсн", "ulagich": "сцепк",
    "avtostsepka": "автосцепк", "tormoz": "тормоз", "depo": "депо", "stansiya": "станци",
    "vokzal": "вокзал", "tepalik": "горк", "saralash": "сортировочн", "masofa": "дистанц",
    "tunnel": "тоннел", "koprik": "мост", "gabarit": "габарит", "tezlik": "скорост", "yuk": "груз",
    "yolovchi": "пассажир", "tashish": "перевозк", "hujjat": "документ", "nakladnoy": "накладн",
    "tarif": "тариф", "xavfsizli": "безопасност", "xavfli": "опасн", "qoida": "правил",
    "talab": "требован", "tamirlash": "ремонт", "qurilish": "строительств",
    "infratuzilma": "инфраструктур", "metro": "метрополитен", "dispetcher": "диспетчер",
    "navbatchi": "дежурн", "mashinist": "машинист", "quvvat": "мощност", "dvigatel": "двигател",
    "farq": "отлич", "tarkib": "состав", "uzunli": "длин", "ogirli": "вес",
}

# O'zbekcha lotin -> kirill (uzun birikmalar oldin)
UZ_KIRILL = [
    ("sh", "ш"), ("ch", "ч"), ("ya", "я"), ("yu", "ю"), ("yo", "ё"),
    ("o'", "ў"), ("o‘", "ў"), ("oʻ", "ў"), ("g'", "ғ"), ("g‘", "ғ"), ("gʻ", "ғ"), ("ts", "ц"),
    ("a", "а"), ("b", "б"), ("d", "д"), ("e", "е"), ("f", "ф"), ("g", "г"),
    ("h", "ҳ"), ("i", "и"), ("j", "ж"), ("k", "к"), ("l", "л"), ("m", "м"),
    ("n", "н"), ("o", "о"), ("p", "п"), ("q", "қ"), ("r", "р"), ("s", "с"),
    ("t", "т"), ("u", "у"), ("v", "в"), ("x", "х"), ("y", "й"), ("z", "з"),
]
UZ_QOSHIMCHA = (
    "larida", "laridan", "larini", "lardan", "larga", "lariga", "larning",
    "lari", "lar", "sida", "sidan", "siga", "sining", "ning", "dagi",
    "dan", "da", "ga", "ni", "nng", "si", "i",
)

APOSTROF = re.compile(r"[’ʻ‘ʼ`']")


def fts_matn(matn: str) -> str:
    """Matnni so'z indeksi uchun tayyorlaydi: apostroflar olib tashlanadi (yo'l -> yol),
    shunda savoldagi apostrofsiz shakl ("yol", "tarmogi") matndagi so'zga mos keladi."""
    return APOSTROF.sub("", matn or "")


def sof(soz: str) -> str:
    return re.sub(r"[^\w]", "", soz)


def transliterate(term: str) -> str:
    """Qisqartmaning boshqa yozuvdagi shakli: PCh-7 -> ПЧ-7."""
    parts = re.split(r"([\-‑–])", term, maxsplit=1)
    twin = SCRIPT_PAIRS.get(parts[0].upper())
    return twin + "".join(parts[1:]) if twin else ""


def abbreviations(text: str) -> list:
    """Savoldagi qisqartmalar: GU-45, МВПС, PCh, shuningdek kichik harfda yozilgan tanishlari (nod, pch-7)."""
    found = []
    for match in ABBR_IN_QUERY.finditer(text):
        term = match.group(1)
        bolaklar = re.split(r"[\-‑–]", term)
        letters = bolaklar[0]
        if letters.upper() in NOT_ABBR or len(letters) < 2:
            continue
        uppers = sum(1 for ch in letters if ch.isupper())
        tanish = letters.upper() in SCRIPT_PAIRS
        raqamli = len(bolaklar) > 1 and bolaklar[-1].isdigit()
        if uppers < 2 and not (tanish or raqamli):
            continue
        if term not in found:
            found.append(term)
    for term in list(found):
        twin = transliterate(term)
        if twin and twin not in found:
            found.append(twin)
    return found[:6]


def uz_ozak(soz: str) -> str:
    for qoshimcha in UZ_QOSHIMCHA:
        if soz.endswith(qoshimcha) and len(soz) - len(qoshimcha) >= 4:
            return soz[: -len(qoshimcha)]
    return soz


def uz_kirill(soz: str) -> str:
    """Lotin yozuvidagi o'zbekcha so'zni kirillga o'giradi (kirill so'zga tegilmaydi)."""
    if not soz or any("Ѐ" <= ch <= "ӿ" for ch in soz):
        return ""
    natija = soz
    for lotin, kiril in UZ_KIRILL:
        natija = natija.replace(lotin, kiril)
    return natija if natija != soz else ""


def ruscha_juftlar(words: list) -> list:
    found = []
    for soz in words:
        tekis = sof(soz)
        for ozak, ruscha in ATAMA_JUFTI.items():
            if tekis.startswith(ozak) and ruscha not in found:
                found.append(ruscha)
                break
    return found


def query_words(query_text: str) -> list:
    """Savoldan qidiruv so'zlarini (o'zaklarini) ajratadi; umumiy va juda qisqa so'zlar tashlanadi."""
    found = []
    for soz in re.findall(r"[\w’'ʻ‘-]{3,}", (query_text or "").casefold()):
        soz = re.sub(r"[’ʻ‘]", "'", soz).strip("-'")
        tekis = sof(soz)
        if len(tekis) < 4 and not any(tekis.startswith(o) for o in ATAMA_JUFTI):
            continue
        if tekis in TOXTAM or any(tekis.startswith(o) for o in TOXTAM_OZAK):
            continue
        ozak = uz_ozak(soz)
        if ozak not in found:
            found.append(ozak)
    return found[:8]


def fts_soz(soz: str, prefiks: bool = True) -> str:
    """FTS5 so'rovi uchun bitta atama ("rels"*). Indeksdagi kabi apostrofsiz shaklga keltiriladi."""
    tokenlar = re.findall(r"\w+", fts_matn(soz).casefold())
    if not tokenlar:
        return ""
    if len(tokenlar) == 1:
        return f'"{tokenlar[0]}"' + ("*" if prefiks else "")
    return '"' + " ".join(tokenlar) + '"'      # ibora: "pch 7"


class Baza:
    """Bilim bazasi: bilim.db (hujjatlar, bo'laklar, so'z indeksi) + vektorlar.f16 (float16, normallangan)."""

    def __init__(self, papka: str, embed_url: str = "", embed_model: str = ""):
        self.papka = papka
        self.db = sqlite3.connect(f"file:{papka}/bilim.db?mode=ro", uri=True, check_same_thread=False)
        self.qulf = threading.Lock()
        meta = dict(self.db.execute("select kalit, qiymat from meta").fetchall())
        self.meta = meta
        self.n, self.d = int(meta["vektor_soni"]), int(meta["olcham"])
        self.embed_url = embed_url or os.environ.get("AIDA_EMBED_URL", "http://127.0.0.1:8002/v1/embeddings")
        self.embed_model = embed_model or os.environ.get("AIDA_EMBED_MODEL", meta["model"])
        self.vek = np.memmap(f"{papka}/vektorlar.f16", dtype=np.float16, mode="r", shape=(self.n, self.d))
        self.hujjat = {}
        for r in self.db.execute("select id, sarlavha, toifa, ishonch, hudud, til, faol, manba from hujjatlar"):
            self.hujjat[r[0]] = {"sarlavha": r[1], "toifa": r[2], "ishonch": r[3], "hudud": r[4], "til": r[5],
                                 "faol": bool(r[6]), "manba": r[7]}
        self.row_id = np.zeros(self.n, dtype=np.int64)
        self.row_doc = np.zeros(self.n, dtype=np.int64)
        self.id_row = {}
        for vrow, bid, hid in self.db.execute("select vrow, id, hujjat_id from bolaklar where vrow is not null"):
            self.row_id[vrow], self.row_doc[vrow] = bid, hid
            self.id_row[bid] = vrow
        self.row_faol = np.array([self.hujjat[int(h)]["faol"] for h in self.row_doc], dtype=bool)
        self.toifalar = sorted({h["toifa"] for h in self.hujjat.values() if h["faol"]})
        self.row_toifa = np.array([self.hujjat[int(h)]["toifa"] for h in self.row_doc])
        # egasi tasdiqlagan javoblar: har qanday toifa filtrida ham qatnashadi va ustunlik oladi
        self.row_tasdiq = np.array([self.hujjat[int(h)]["ishonch"] == "tasdiqlangan" for h in self.row_doc], dtype=bool)

    # ---------------------------------------------------------------- yordamchilar
    def _sql(self, sorov: str, params=()):
        with self.qulf:
            return self.db.execute(sorov, params).fetchall()

    def vektorla(self, matn: str) -> np.ndarray:
        body = json.dumps({"model": self.embed_model, "input": [KORSATMA + matn]}).encode()
        req = urllib.request.Request(self.embed_url, body, {"Content-Type": "application/json"})
        v = np.asarray(json.load(urllib.request.urlopen(req, timeout=30))["data"][0]["embedding"], dtype=np.float32)
        norm = float(np.linalg.norm(v))
        return v / norm if norm else v

    def yaqinlik(self, qv: np.ndarray) -> np.ndarray:
        """Barcha bo'laklar bilan kosinus (aniq hisob, taxminiy indekssiz)."""
        out = np.empty(self.n, dtype=np.float32)
        B = 16384
        for s in range(0, self.n, B):
            out[s:s + B] = self.vek[s:s + B].astype(np.float32) @ qv
        return out

    def _df(self, ifoda: str, chegara: int) -> int:
        return self._sql("select count(*) from (select 1 from fts where fts match ? limit ?)", (ifoda, chegara + 1))[0][0]

    def _fts_rows(self, ifoda: str, ruxsat: np.ndarray, limit: int = 0, bm25: bool = False):
        """FTS natijalarini vektor qatorlariga o'giradi (faqat ruxsat etilgan qatorlar)."""
        if bm25:
            q = "select rowid, -bm25(fts) from fts where fts match ? order by bm25(fts) limit ?"
            rows = self._sql(q, (ifoda, limit * 3))
        else:
            rows = [(r[0], 0.0) for r in self._sql("select rowid from fts where fts match ? limit 20000", (ifoda,))]
        out = []
        for bid, ball in rows:
            vrow = self.id_row.get(bid)
            if vrow is not None and ruxsat[vrow]:
                out.append((vrow, float(ball)))
        return out[:limit] if (bm25 and limit) else out

    # ---------------------------------------------------------------- qidiruv
    def qidir(self, savol: str, soni: int = 5, toifa: str = "", qoshni: int = 1,
              eng_kam: float = ENG_KAM_BALL, ishonch: str = "") -> dict:
        ruxsat = self.row_faol
        if toifa:
            ruxsat = ruxsat & ((self.row_toifa == toifa) | self.row_tasdiq)
        if ishonch:
            keraklilar = set(ishonch.split(","))
            ruxsat = ruxsat & np.array([self.hujjat[int(h)]["ishonch"] in keraklilar for h in self.row_doc])
        if not ruxsat.any():
            return {"natijalar": [], "izoh": "bu toifada hujjat yo'q"}

        izoh = ""
        try:
            sims = self.yaqinlik(self.vektorla(savol))
            vektor_bor = True
        except Exception as e:  # embedding xizmati ishlamasa — faqat so'z bo'yicha
            sims = np.zeros(self.n, dtype=np.float32)
            vektor_bor = False
            eng_kam = 0.0
            izoh = f"embedding xizmati javob bermadi ({type(e).__name__}) — faqat so'z bo'yicha qidirildi"

        nomzod = {}      # vrow -> so'z balli (eng kattasi)
        noyob_rows = set()

        if vektor_bor:   # 1) ma'no yaqinligi
            s = np.where(ruxsat, sims, -1.0)
            k = min(NOMZOD, int(ruxsat.sum()))
            for vrow in np.argpartition(-s, k - 1)[:k]:
                nomzod[int(vrow)] = 0.0

        # 2) savoldagi so'zlar: lotin, ruscha juft, o'zbek kirill
        xom = query_words(savol)
        sozlar = [sof(s) for s in xom if len(sof(s)) >= 4 or any(sof(s).startswith(o) for o in ATAMA_JUFTI)]
        for qoshimcha in (ruscha_juftlar(xom), [uz_kirill(s) for s in xom]):
            sozlar += [s for s in qoshimcha if s and s not in sozlar]
        sozlar = [s for s in sozlar if fts_soz(s)]
        if sozlar:
            ifoda = " OR ".join(fts_soz(s) for s in sozlar)
            for vrow, ball in self._fts_rows(ifoda, ruxsat, NOMZOD, bm25=True):
                nomzod[vrow] = max(nomzod.get(vrow, 0.0), ball)
            # 3) noyob atama: kam uchraydigan so'z mos kelgan bo'laklardan ma'no bo'yicha eng yaqinlari
            for soz in sozlar[:NOYOB_ATAMA]:
                if self._df(fts_soz(soz), NOYOB_CHEGARA) <= NOYOB_CHEGARA:
                    rows = [r for r, _ in self._fts_rows(fts_soz(soz), ruxsat)]
                    rows.sort(key=lambda r: -sims[r])
                    for vrow in rows[:NOYOB_NECHTA]:
                        nomzod.setdefault(vrow, 0.0)
                        noyob_rows.add(vrow)

        # 4) qisqartmalar: butun so'z sifatida, registrga befarq
        terms = abbreviations(savol)
        terms = [t for t in terms
                 if not (t.isalpha() and self._df(fts_soz(t, prefiks=False), QISQARTMA_CHEGARA) > QISQARTMA_CHEGARA)]
        if terms:
            naqsh = re.compile("|".join(r"(?<!\w)" + re.escape(t) + r"(?!\w)" for t in terms), re.IGNORECASE)
            rows = []
            for t in terms:
                rows += [r for r, _ in self._fts_rows(fts_soz(t, prefiks=False), ruxsat)]
            rows = sorted(set(rows), key=lambda r: -sims[r])[:NOMZOD * 2]
            matnlar = self._matnlar([int(self.row_id[r]) for r in rows])
            for vrow in rows:
                if naqsh.search(matnlar.get(int(self.row_id[vrow]), "")):
                    nomzod.setdefault(vrow, 0.0)

        if not nomzod:
            return {"natijalar": [], "izoh": izoh or "mos bo'lak topilmadi"}

        matnlar = self._matnlar([int(self.row_id[r]) for r in nomzod]) if terms else {}
        eng_katta_soz = max(nomzod.values(), default=0.0)
        ballar = []
        for vrow, soz_balli in nomzod.items():
            ball = float(sims[vrow])
            if eng_katta_soz > 0:
                ball += SOZ_ULUSH * (soz_balli / eng_katta_soz)
            if vrow in noyob_rows:
                ball += NOYOB_BALL
            if self.row_tasdiq[vrow]:
                ball += TASDIQ_BALL
            if terms:
                body = matnlar.get(int(self.row_id[vrow]), "")
                mos = sum(1 for t in terms if t in body)
                if mos:
                    ball += 0.30 * mos
                    if any(f"`{t}`" in body or f"{t} —" in body for t in terms):
                        ball += 0.15
            if ball >= eng_kam:
                ballar.append((ball, vrow))
        ballar.sort(reverse=True)

        # bitta hujjat butun javobni egallab olmasin
        sanoq, tanlangan, zaxira = {}, [], []
        for ball, vrow in ballar:
            hid = int(self.row_doc[vrow])
            if sanoq.get(hid, 0) < HUJJATDAN:
                sanoq[hid] = sanoq.get(hid, 0) + 1
                tanlangan.append((ball, vrow))
            else:
                zaxira.append((ball, vrow))
            if len(tanlangan) == soni:
                break
        if len(tanlangan) < soni:
            tanlangan += zaxira[: soni - len(tanlangan)]

        return {"natijalar": self._natija(tanlangan[:soni], qoshni), "izoh": izoh}

    def _matnlar(self, idlar: list) -> dict:
        out = {}
        for i in range(0, len(idlar), 500):
            qism = idlar[i:i + 500]
            for bid, matn in self._sql(f"select id, matn from bolaklar where id in ({','.join('?' * len(qism))})", qism):
                out[bid] = matn
        return out

    def _natija(self, tanlangan: list, qoshni: int) -> list:
        out = []
        for ball, vrow in tanlangan:
            bid, hid = int(self.row_id[vrow]), int(self.row_doc[vrow])
            idx, matn, joy = self._sql("select idx, matn, joy from bolaklar where id=?", (bid,))[0]
            if qoshni:   # javob ko'pincha qo'shni jumlada turadi — bo'laklar qisqa (o'rtacha 260 belgi)
                qatorlar = self._sql("select idx, matn from bolaklar where hujjat_id=? and idx between ? and ? "
                                     "and takror in (0, 1) order by idx", (hid, idx - qoshni, idx + qoshni))
                matn = " ".join(m.strip() for _, m in qatorlar if m.strip()) or matn
            h = self.hujjat[hid]
            out.append({"bolak_id": bid, "hujjat_id": hid, "manba": h["sarlavha"], "joy": joy or "",
                        "toifa": h["toifa"], "ishonch": h["ishonch"], "hudud": h["hudud"],
                        "ball": round(float(ball), 4), "matn": matn})
        return out
