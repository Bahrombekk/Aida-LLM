"""Bilim bazasini manbalardan yig'adi va tartiblaydi -> bilim.new.db (keyin indeks.py vektorlarni quradi).

  scripts/kb/run.sh yukla.py

Manbalar:
  /data/import/documents.jsonl.gz, chunks.jsonl.gz   AI Control Plane'dan eksport (hujjat va bo'laklar)
  /muzey/index.json, /muzey/sources/*.txt            muzey avatari bilim bazasi (bor bo'lsa)
  /data/hujjatlar/<toifa>/*.txt|*.md                  qo'lda qo'shilgan hujjatlar (bor bo'lsa)

Tartiblash (hech narsa o'chirilmaydi — belgilanadi):
  - sarlavhalar tozalanadi (%20, kengaytma, faqat raqamli nomlar matndan olinadi); asl nom saqlanadi;
  - 34 ta eski toifa 14 ta aniq toifaga keltiriladi; har hujjatga ishonch darajasi va hudud beriladi;
  - aynan takror bo'laklar va juda qisqalari indeksdan chiqariladi (takror=1);
  - qo'lda tuzatishlar /data/tuzatishlar.csv dan ustiga qo'llanadi (katalog.py --eksport bilan olinadi).
"""
import csv
import glob
import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.parse
from collections import Counter

DATA = os.environ.get("AIDA_BILIM", "/data")
MUZEY = os.environ.get("AIDA_MUZEY_KB", "/muzey")
ENG_QISQA = 20          # shundan qisqa bo'lak indekslanmaydi

# eski toifa -> yangi toifa
TOIFA = {
    "qonunchilik": "qonunchilik", "uty-normativ": "qonunchilik", "normativ": "qonunchilik",
    "material-gost": "standartlar",
    "atamalar": "atamalar", "atamalar-pte": "atamalar",
    "vagon-lokomotiv": "harakat-tarkibi", "loko-joylashuv": "harakat-tarkibi", "uty-tarkib": "harakat-tarkibi",
    "texnika": "harakat-tarkibi",
    "signal": "infratuzilma", "liniyalar": "infratuzilma", "stansiyalar": "infratuzilma", "uty-texnika": "infratuzilma",
    "uty-tuzilma": "tashkilot", "uty-rasmiy": "tashkilot", "zavodlar": "tashkilot", "ta-lim": "tashkilot",
    "logistika": "yuk-logistika", "yuk": "yuk-logistika",
    "osjd": "xalqaro", "xalqaro": "xalqaro", "koridor": "xalqaro",
    "xavf": "xavfsizlik", "metro": "metro",
    "darslik": "darsliklar", "oquv-adabiyot": "darsliklar",
    "temir-yo'l": "umumiy", "uzbekcha": "umumiy", "yangiliklar": "yangiliklar",
}
TOIFA_IZOH = {
    "qonunchilik": "O'zbekiston qonunlari, qarorlar, nizom va qoidalar",
    "standartlar": "GOST va texnik shartlar",
    "atamalar": "Atamalar lug'atlari, PTE (texnik foydalanish qoidalari)",
    "harakat-tarkibi": "Lokomotiv, vagon, elektropoyezdlar",
    "infratuzilma": "Yo'l, signalizatsiya, aloqa, elektr ta'minoti, liniyalar, stansiyalar",
    "tashkilot": "O'zbekiston temir yo'llari tuzilmasi, korxonalar, zavodlar, ta'lim",
    "yuk-logistika": "Yuk tashish, tariflar, logistika",
    "xalqaro": "OSJD, SMGS, xalqaro koridorlar va xorijiy tajriba",
    "xavfsizlik": "Harakat xavfsizligi, mehnat muhofazasi, gabaritlar",
    "metro": "Toshkent metropoliteni",
    "darsliklar": "Darsliklar va o'quv adabiyotlari",
    "umumiy": "Umumiy ma'lumot, tarix",
    "yangiliklar": "Yangiliklar va matbuot xabarlari",
    "muzey": "Temir yo'l muzeyi: eksponatlar, tashrif, savol-javoblar",
    "tasdiqlangan": "Egasi tekshirib tasdiqlagan javoblar (eng ishonchli)",
}

RASMIY = re.compile(r"-сон\b|-son\b|O[‘'ʻ]RQ|ЎРҚ|\bPQ-|\bПҚ-|\bPF-|\bПФ-|кодекси|kodeksi|Кодекс|ШНҚ|SHNQ|"
                    r"тўғрисида|to[‘'ʻ]g[‘'ʻ]risida|Об утверждении|О мерах|tasdiqlash", re.I)
MEYOR = re.compile(r"\bГОСТ\b|\bGOST\b|Распоряжение|Инструкци|Правила техническ|Технические условия|\bСТО\b|\bСП \d", re.I)
ENSIKLOPEDIYA = re.compile(r"Википедия|Wikipedia|Vikipediya", re.I)
YANGILIK = re.compile(r"Railway Gazette|Kun\.uz|Gazeta|Daryo|Newspa|UzDaily|Spot\.uz|— ТАСС|Trend\b|Podrobno|Sputnik|News", re.I)
RU = re.compile(r"РЖД|ГОСТ Р\b|Российск|Федерац|Россия|Минтранс России", re.I)
XALQARO = re.compile(r"ОСЖД|OSJD|СМГС|SMGS|CAREC|World Bank|ADB|Agency|Glossary|UIC|UNECE|ERA\b", re.I)
METRO = re.compile(r"метрополитен|metropoliten|\bметро\b|\bmetro\b", re.I)


# lex.uz sahifasidan matn bilan birga ko'chib kelgan tugma yozuvlari — har bandda takrorlanadi
QOLIP = re.compile(
    r"Предложения по документу\s+Прослушать аудио\s+Получить ссылку из элемента документа|"
    r"Hujjatga taklif yuborish\s+Audioni tinglash\s+Hujjat elementidan havola olish|"
    r"Ҳужжатга таклиф юбориш\s+Аудиони тинглаш\s+Ҳужжат элементидан ҳавола олиш|"
    r"Ознакомился с правилами внесения предложений в законодательство|"
    r"Поделиться\s+Telegram\s+Facebook\s+Twitter\s+Instagram|Отправить\s+Отменить")
URL = re.compile(r"Manba:\s*(https?://\S+)")
DOMEN_ISHONCH = (("wikipedia.org", "ensiklopediya"), ("lex.uz", "rasmiy"), ("railway.uz", "rasmiy-sayt"),
                 ("gov.uz", "rasmiy-sayt"), ("railwaygazette", "yangilik"), ("kun.uz", "yangilik"),
                 ("gazeta.uz", "yangilik"), ("daryo.uz", "yangilik"), ("spot.uz", "yangilik"), ("uzdaily", "yangilik"),
                 ("worldbank.org", "xalqaro-tashkilot"), ("adb.org", "xalqaro-tashkilot"), ("osjd.org", "xalqaro-tashkilot"))


def qolipsiz(matn: str) -> str:
    return re.sub(r"\s{2,}", " ", QOLIP.sub(" ", matn or "")).strip(" ,;")


def md5(s: str) -> str:
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def nom_kaliti(s: str) -> str:
    s = re.sub(r"\.(txt|md|pdf|docx)$", "", (s or "").casefold())
    return re.sub(r"[\W_]+", "", s)


def sarlavha_tozala(title: str, filename: str, birinchi: str) -> str:
    t = urllib.parse.unquote(title or filename or "").replace("\r", " ").replace("\n", " ")
    t = re.sub(r"\.(pdf|txt|md|docx)$", "", t.strip(), flags=re.I)
    t = re.sub(r"[_]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" -—|")
    if not t or re.fullmatch(r"[\d\W]+", t) or t.lower().startswith("http"):
        qator = re.sub(r"^#+\s*", "", (birinchi or "").strip().split("\n")[0])
        qator = re.sub(r"\s+", " ", qator)[:90].rstrip(" ,;:")
        t = (qator + (" (" + t + ")" if t and not t.lower().startswith("http") else "")) if qator else (t or "nomsiz hujjat")
    return t[:200]


def til_aniqla(matn: str) -> str:
    harf = [c for c in matn if c.isalpha()]
    if not harf:
        return ""
    kir = sum(1 for c in harf if "Ѐ" <= c <= "ӿ") / len(harf)
    if kir > 0.5:
        return "uz-kirill" if re.search(r"[ўқғҳЎҚҒҲ]", matn) else "ru"
    return "uz" if re.search(r"[oOgG][‘'ʻ’]|\b(va|uchun|bilan|temir)\b", matn) else "en"


def tasnifla(eski_toifa: str, sarlavha: str, tur: str, til: str, url: str = ""):
    toifa = TOIFA.get(eski_toifa, "umumiy")
    domen = next((i for d, i in DOMEN_ISHONCH if d in url), "")
    if domen:
        ishonch = domen
    elif ENSIKLOPEDIYA.search(sarlavha):
        ishonch = "ensiklopediya"
    elif RASMIY.search(sarlavha):
        ishonch = "rasmiy"
    elif MEYOR.search(sarlavha):
        ishonch = "meyor"
    elif eski_toifa in ("darslik", "oquv-adabiyot"):
        ishonch = "darslik"
    elif eski_toifa in ("yangiliklar", "koridor", "liniyalar") or YANGILIK.search(sarlavha):
        ishonch = "yangilik"
    elif eski_toifa == "uty-rasmiy":
        ishonch = "rasmiy-sayt"
    else:
        ishonch = "boshqa"
    if RU.search(sarlavha):
        hudud = "RU"
    elif XALQARO.search(sarlavha) or eski_toifa in ("osjd", "koridor"):
        hudud = "xalqaro"
    elif ishonch == "rasmiy" or til in ("uz", "uz-kirill") or eski_toifa.startswith("uty"):
        hudud = "UZ"
    else:
        hudud = ""
    # sarlavha bo'yicha aniqlashtirish: toifa nomi noto'g'ri tanlangan hujjatlar
    if re.search(r"muzey|eksponat|музей", sarlavha, re.I):
        toifa, ishonch, hudud = "muzey", ("ichki" if ishonch == "boshqa" else ishonch), "UZ"
    elif METRO.search(sarlavha) and toifa != "yangiliklar":
        toifa = "metro"
    elif ishonch == "rasmiy" and toifa in ("tashkilot", "xavfsizlik", "infratuzilma", "atamalar", "yuk-logistika") \
            and re.search(r"кодекс|kodeks|-сон\b|-son\b", sarlavha, re.I) and not re.search(r"lavozim|tayinlash", sarlavha, re.I):
        toifa = "qonunchilik"
    elif re.search(r"\bГОСТ\b|\bGOST\b", sarlavha) and toifa != "atamalar":
        toifa = "standartlar"
    return toifa, ishonch, hudud


def bolakla(matn: str, eng_kop: int = 700) -> list:
    """Muzey va qo'lda qo'shilgan matnlar uchun: abzaslar bo'yicha, ~700 belgigacha."""
    abzaslar = [re.sub(r"[ \t]+", " ", a).strip() for a in re.split(r"\n\s*\n|\n(?=#)", matn)]
    out, joriy = [], ""
    for a in filter(None, abzaslar):
        a = re.sub(r"\s*\n\s*", " ", a)
        while len(a) > eng_kop:           # juda uzun abzas — jumla chegarasidan bo'linadi
            kes = max(a.rfind(". ", 0, eng_kop), a.rfind("; ", 0, eng_kop))
            kes = kes + 1 if kes > eng_kop // 3 else eng_kop
            if joriy:
                out.append(joriy); joriy = ""
            out.append(a[:kes].strip()); a = a[kes:].strip()
        if joriy and len(joriy) + len(a) + 1 > eng_kop:
            out.append(joriy); joriy = a
        else:
            joriy = (joriy + " " + a).strip()
    if joriy:
        out.append(joriy)
    return out


def main():
    yangi = f"{DATA}/bilim.new.db"
    if os.path.exists(yangi):
        os.remove(yangi)
    db = sqlite3.connect(yangi)
    db.executescript("""
    create table meta (kalit text primary key, qiymat text);
    create table toifalar (toifa text primary key, izoh text);
    create table hujjatlar (id integer primary key, kalit text unique, sarlavha text, asl_sarlavha text, manba text,
        manba_id text, tur text, toifa text, asl_toifa text, ishonch text, hudud text, til text, hajm integer,
        bolak_soni integer, faol integer default 1, qoshilgan text, url text default '');
    create table bolaklar (id integer primary key, hujjat_id integer, idx integer, matn text, joy text,
        md5 text, takror integer default 0, vrow integer);
    create index bolak_hujjat on bolaklar (hujjat_id, idx);
    """)
    db.executemany("insert into toifalar values (?,?)", TOIFA_IZOH.items())

    def hujjat_qosh(kalit, sarlavha, asl, manba, manba_id, tur, toifa, asl_toifa, ishonch, hudud, til, hajm, sana, bolaklar,
                    url=""):
        bolaklar = [(qolipsiz(m), j) for m, j in bolaklar]      # idx saqlanadi; bo'sh qolgani keyin "juda qisqa" bo'ladi
        cur = db.execute("insert into hujjatlar (kalit,sarlavha,asl_sarlavha,manba,manba_id,tur,toifa,asl_toifa,ishonch,"
                         "hudud,til,hajm,bolak_soni,qoshilgan,url) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (kalit, sarlavha, asl, manba, str(manba_id), tur, toifa, asl_toifa, ishonch, hudud, til, hajm,
                          len(bolaklar), sana, url))
        hid = cur.lastrowid
        db.executemany("insert into bolaklar (hujjat_id, idx, matn, joy, md5) values (?,?,?,?,?)",
                       [(hid, i, m, j, md5(re.sub(r"\s+", " ", m).strip().casefold())) for i, (m, j) in enumerate(bolaklar)])
        return hid

    # ---------------------------------------------------------- 1) AI Control Plane eksporti
    hujjatlar = [json.loads(l) for l in gzip.open(f"{DATA}/import/documents.jsonl.gz", "rt", encoding="utf-8")]
    bolak_map = {}
    for l in gzip.open(f"{DATA}/import/chunks.jsonl.gz", "rt", encoding="utf-8"):
        c = json.loads(l)
        bolak_map.setdefault(c["document_id"], []).append((c["idx"], c["text"] or "", c.get("location") or ""))
    acp_nomlar = set()
    for d in hujjatlar:
        qism = [(m, j) for _, m, j in sorted(bolak_map.get(d["id"], []))]
        birinchi = qism[0][0] if qism else ""
        sarlavha = sarlavha_tozala(d.get("title"), d.get("filename"), birinchi)
        til = til_aniqla(" ".join(qolipsiz(m) for m, _ in qism[:6]))
        topildi = URL.search(" ".join(m for m, _ in qism[:2]))
        url = topildi.group(1).rstrip(".,)") if topildi else ""
        toifa, ishonch, hudud = tasnifla(d.get("category") or "", sarlavha + " " + (d.get("title") or ""), d.get("kind") or "",
                                         til, url)
        hujjat_qosh(f"acp:{d['id']}", sarlavha, d.get("title") or "", "acp", d["id"], d.get("kind") or "", toifa,
                    d.get("category") or "", ishonch, hudud, til, d.get("size_bytes") or 0, (d.get("created_at") or "")[:10],
                    qism, url)
        acp_nomlar.add(nom_kaliti(d.get("title") or ""))
        acp_nomlar.add(nom_kaliti(sarlavha))
    print(f"AI Control Plane: {len(hujjatlar)} hujjat, {sum(len(v) for v in bolak_map.values())} bo'lak")

    # ---------------------------------------------------------- 2) muzey avatari
    if os.path.exists(f"{MUZEY}/index.json"):
        idx = json.load(open(f"{MUZEY}/index.json", encoding="utf-8"))
        qoshildi, otkazildi = [], []
        for s in idx.get("sources", []):
            nom = s.get("name") or s["id"]
            yol = f"{MUZEY}/sources/{s['id']}.txt"
            if not os.path.exists(yol):
                continue
            if nom_kaliti(nom) in acp_nomlar:
                otkazildi.append(nom); continue
            matn = open(yol, encoding="utf-8", errors="replace").read()
            sarlavha = sarlavha_tozala(nom, "", matn)
            toifa = "muzey" if re.search(r"muzey|eksponat", nom, re.I) else "umumiy"
            hujjat_qosh(f"muzey:{s['id']}", sarlavha, nom, "muzey", s["id"], "txt", toifa, "muzey", "ichki", "UZ",
                        til_aniqla(matn[:2000]), len(matn.encode()), (s.get("added") or "")[:10],
                        [(b, "") for b in bolakla(matn)])
            qoshildi.append(nom)
        faqs = [(f.get("q", "").strip(), f.get("a", "").strip()) for f in idx.get("faqs", [])]
        faqs = [(q, a) for q, a in faqs if q and a]
        if faqs:
            hujjat_qosh("muzey:faq", "Temir yo'l va muzey bo'yicha savol-javoblar", "faqs", "muzey", "faq", "faq", "muzey",
                        "muzey", "ichki", "UZ", "uz", sum(len(q) + len(a) for q, a in faqs), time.strftime("%Y-%m-%d"),
                        [(f"Savol: {q}\nJavob: {a}", "") for q, a in faqs])
        print(f"Muzey: {len(qoshildi)} manba qo'shildi, {len(otkazildi)} tasi serverda bor edi ({', '.join(otkazildi)}); "
              f"savol-javoblar: {len(faqs)}")

    # ---------------------------------------------------------- 3) qo'lda qo'shilgan hujjatlar
    qolda = 0
    for yol in sorted(glob.glob(f"{DATA}/hujjatlar/*/*.txt") + glob.glob(f"{DATA}/hujjatlar/*/*.md")):
        toifa = os.path.basename(os.path.dirname(yol))
        matn = open(yol, encoding="utf-8", errors="replace").read()
        nom = os.path.splitext(os.path.basename(yol))[0]
        hujjat_qosh(f"fayl:{toifa}/{os.path.basename(yol)}", sarlavha_tozala(nom, "", matn), nom, "fayl",
                    os.path.basename(yol), os.path.splitext(yol)[1][1:], toifa if toifa in TOIFA_IZOH else "umumiy", toifa,
                    "ichki", "UZ", til_aniqla(matn[:2000]), len(matn.encode()), time.strftime("%Y-%m-%d"),
                    [(b, "") for b in bolakla(matn)])
        qolda += 1
    if qolda:
        print(f"Qo'lda qo'shilgan: {qolda} hujjat")

    # ---------------------------------------------------------- 3b) egasi tasdiqlagan javoblar (tasdiqla.py)
    tasdiq = f"{DATA}/tuzatish/tasdiqlangan.csv"
    if os.path.exists(tasdiq):
        n = 0
        for i, r in enumerate(csv.DictReader(open(tasdiq, encoding="utf-8-sig")), 1):
            savol, javob = (r.get("savol") or "").strip(), (r.get("javob") or "").strip()
            if not savol or not javob:
                continue
            manba = (r.get("manba") or "").strip()
            matn = f"Savol: {savol}\nTasdiqlangan javob: {javob}" + (f"\nManba: {manba}" if manba else "")
            # har javob alohida hujjat — qo'shni bo'laklar bir-biriga ulanib ketmasin
            hujjat_qosh(f"tasdiq:{i}", f"Tasdiqlangan javob: {savol[:120]}", savol, "tasdiq", i, "faq", "tasdiqlangan",
                        "tasdiqlangan", "tasdiqlangan", "UZ", til_aniqla(matn), len(matn.encode()), r.get("sana") or "",
                        [(matn, "")])
            n += 1
        print(f"Tasdiqlangan javoblar: {n}")

    # ---------------------------------------------------------- 4) qo'lda tuzatishlar
    tuz = f"{DATA}/tuzatishlar.csv"
    if os.path.exists(tuz):
        n = 0
        for r in csv.DictReader(open(tuz, encoding="utf-8-sig")):
            maydon = {k: r[k].strip() for k in ("sarlavha", "toifa", "ishonch", "hudud", "faol") if (r.get(k) or "").strip() != ""}
            if not r.get("kalit") or not maydon:
                continue
            n += db.execute("update hujjatlar set " + ", ".join(f"{k}=?" for k in maydon) + " where kalit=?",
                            (*maydon.values(), r["kalit"])).rowcount
        print(f"Qo'lda tuzatishlar qo'llandi: {n} hujjat")

    # ---------------------------------------------------------- 5) takror va juda qisqa bo'laklar
    db.execute("update bolaklar set takror=2 where length(trim(matn)) < ?", (ENG_QISQA,))
    # qolip: 20 dan ortiq hujjatda aynan takrorlanadigan qisqa satr (sayt menyusi, tasnif kodi va h.k.)
    db.execute("""update bolaklar set takror=4 where takror=0 and length(matn) < 160 and md5 in (
        select md5 from bolaklar where takror=0 group by md5 having count(distinct hujjat_id) >= 20)""")
    db.execute("""update bolaklar set takror=1 where takror=0 and id not in (
        select min(b.id) from bolaklar b join hujjatlar h on h.id=b.hujjat_id where b.takror=0 and h.faol=1 group by b.md5)""")
    db.execute("update bolaklar set takror=3 where takror=0 and hujjat_id in (select id from hujjatlar where faol=0)")
    # hamma bo'lagi takror bo'lgan hujjat — to'liq nusxa: o'chiriladi (ro'yxatda qoladi)
    db.execute("update hujjatlar set faol=0 where faol=1 and id not in (select distinct hujjat_id from bolaklar where takror=0)")
    db.execute("insert into meta values ('yigilgan', ?)", (time.strftime("%Y-%m-%d %H:%M"),))
    db.commit()

    # ---------------------------------------------------------- hisobot
    q = lambda s: db.execute(s).fetchall()
    print(f"\nJami: {q('select count(*) from hujjatlar')[0][0]} hujjat ({q('select count(*) from hujjatlar where faol=1')[0][0]} faol), "
          f"{q('select count(*) from bolaklar')[0][0]} bo'lak")
    print("Indeksga kiradi:", q("select count(*) from bolaklar where takror=0")[0][0],
          "| takror:", q("select count(*) from bolaklar where takror=1")[0][0],
          "| juda qisqa yoki faqat tugma yozuvi:", q("select count(*) from bolaklar where takror=2")[0][0],
          "| qolip satr:", q("select count(*) from bolaklar where takror=4")[0][0])
    print("\nToifa             hujjat  bo'lak")
    for t, n, b in q("select h.toifa, count(distinct h.id), sum(b.takror=0) from hujjatlar h join bolaklar b on b.hujjat_id=h.id "
                     "where h.faol=1 group by 1 order by 3 desc"):
        print(f"  {t:17}{n:5}  {b:7}")
    print("\nIshonch:", dict(q("select ishonch, count(*) from hujjatlar where faol=1 group by 1 order by 2 desc")))
    print("Hudud:  ", dict(q("select coalesce(nullif(hudud,''),'(belgilanmagan)'), count(*) from hujjatlar where faol=1 group by 1 order by 2 desc")))
    print("Til:    ", dict(q("select til, count(*) from hujjatlar where faol=1 group by 1 order by 2 desc")))
    tozalangan = q("select count(*) from hujjatlar where sarlavha != asl_sarlavha and manba='acp'")[0][0]
    print(f"Sarlavhasi tozalangan: {tozalangan} | to'liq nusxa bo'lgani uchun o'chirilgan: "
          f"{q('select count(*) from hujjatlar where faol=0')[0][0]}")
    db.close()


if __name__ == "__main__":
    sys.exit(main())
