"""Aida Excel yordamchisi: murakkab fayllarni tushunish, o'qish, tozalash, shablonni o'rganib to'ldirish va hisobot yaratish.

    from aida_excel import tuzilma, oqi, tozala, hisobot, shablon_toldir, solishtir, birlashtir

  tuzilma(fayl)            faylni "rentgen" qiladi: varaqlar (yashirinlari ham), jadvallar, ko'p qatorli sarlavhalar,
                           "Jami" qatorlari, formulalar va varaqlararo bog'lanishlar, nomli diapazonlar, tanlov ro'yxatlari.
                           Butun jadvalni chop etmaydi — model fayl qanday tuzilganini tushunishi uchun qisqa xarita.
  oqi(fayl, varaq, jadval) jadvalni pandas DataFrame qilib qaytaradi: sarlavhalar birlashtirilgan ("2024 · Yuk"),
                           matn ko'rinishidagi raqamlar songa, "Jami" qatorlari olib tashlangan (df.attrs["jami"] da).
  hisobot(fayl, varaqlar)  rasmiy formatdagi Excel: sarlavha, manba, jonli SUBTOTAL formulali jami qatori, son
                           formatlari, filtr, muzlatilgan sarlavha, Excel'ning o'z diagrammasi. Havolani qaytaradi.
  shablon_toldir(...)      mavjud faylning shakli, formulalari va bezagini saqlab, yangi qiymatlar yozadi.
  solishtir(a, b, kalit)   ikki jadval farqi: qo'shilgan, o'chirilgan, o'zgargan qatorlar.
  birlashtir(fayllar)      bir xil tuzilmali ko'p faylni bitta jadvalga (manba ustuni bilan).

Bitta faylni joyida tahrirlash (aida_tahrir): ishchi, tahrir, ustun_qosh, qator_qosh, qator_ochir, varaq_yoz, orqaga,
korish — har o'zgarishdan oldin versiya saqlanadi, keyin chat uchun ko'rinish yangilanadi (excel_korish asbobi).

Formatlar: .xlsx .xlsm (to'liq: formulalar, birlashgan kataklar), .xls .xlsb .ods (qiymatlar — calamine), .csv (kodlash
avtomatik aniqlanadi: UTF-8 / Windows-1251).
"""
import os
import re
import time
from collections import Counter

import pandas as pd

PAPKA = os.environ.get("AIDA_FAYLLAR", "/workspace/fayllar")
URL = os.environ.get("AIDA_FAYL_URL", "http://192.168.8.165:8090").rstrip("/")
JAMI_RE = re.compile(r"^\s*(jami|hammasi|umumiy|итого|всего|total|grand total|жами|ҳаммаси)\b", re.I)
APOSTROF = str.maketrans({"‘": "'", "’": "'", "ʻ": "'", "ʼ": "'", "`": "'"})


# ------------------------------------------------------------------ xom o'qish
def _kengaytma(fayl):
    return os.path.splitext(str(fayl))[1].lower()


def _grid_openpyxl(fayl):
    """Har varaq uchun: qiymatlar, formulalar, birlashgan diapazonlar, yashirinlik."""
    from openpyxl import load_workbook
    wb_f = load_workbook(fayl, data_only=False)
    wb_v = load_workbook(fayl, data_only=True)
    natija = []
    for ws_f in wb_f.worksheets:
        ws_v = wb_v[ws_f.title]
        qiym, formula = [], {}
        for r, (row_v, row_f) in enumerate(zip(ws_v.iter_rows(values_only=True), ws_f.iter_rows(values_only=True))):
            qiym.append(list(row_v))
            for c, f in enumerate(row_f):
                if isinstance(f, str) and f.startswith("="):
                    formula[(r, c)] = f
        merged = [(m.min_row - 1, m.min_col - 1, m.max_row - 1, m.max_col - 1) for m in ws_f.merged_cells.ranges]
        natija.append({"nomi": ws_f.title, "yashirin": ws_f.sheet_state != "visible", "qiym": qiym, "formula": formula,
                       "merged": merged, "validatsiya": [(str(dv.sqref), dv.formula1) for dv in ws_f.data_validations.dataValidation]})
    nomli = []
    try:
        for n, d in wb_f.defined_names.items():
            nomli.append((n, d.attr_text))
    except Exception:  # openpyxl versiyasiga qarab
        pass
    return natija, nomli


def _grid_calamine(fayl):
    from python_calamine import CalamineWorkbook
    wb = CalamineWorkbook.from_path(str(fayl))
    natija = []
    for nom in wb.sheet_names:
        rows = wb.get_sheet_by_name(nom).to_python(skip_empty_area=False)
        natija.append({"nomi": nom, "yashirin": False, "qiym": [list(r) for r in rows], "formula": {}, "merged": [],
                       "validatsiya": []})
    return natija, []


def _grid_csv(fayl):
    from charset_normalizer import from_path
    kod = (from_path(fayl).best() or None)
    kod = kod.encoding if kod else "utf-8"
    df = pd.read_csv(fayl, header=None, sep=None, engine="python", encoding=kod, dtype=str)
    return [{"nomi": os.path.basename(fayl), "yashirin": False, "qiym": df.where(df.notna(), None).values.tolist(),
             "formula": {}, "merged": [], "validatsiya": [], "kodlash": kod}], []


def _grid(fayl):
    k = _kengaytma(fayl)
    if k in (".xlsx", ".xlsm", ".xltx", ".xltm"):
        return _grid_openpyxl(fayl)
    if k in (".xls", ".xlsb", ".ods"):
        return _grid_calamine(fayl)
    if k in (".csv", ".txt", ".tsv"):
        return _grid_csv(fayl)
    raise ValueError(f"Qo'llanmaydigan format: {k}")


# ------------------------------------------------------------------ tuzilmani aniqlash
def _bosh(v):
    return v is None or (isinstance(v, str) and not v.strip())


def _matnmi(v):
    return isinstance(v, str) and not _sonmi(v)


def _sonmi(v):
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        s = v.strip().replace(" ", "").replace(" ", "")
        return bool(re.fullmatch(r"[-+]?\d+([.,]\d+)?%?", s))
    return False


def _merged_toldir(qiym, merged):
    """Birlashgan katak qiymatini butun diapazonga yoyadi (sarlavhalarni tushunish uchun)."""
    g = [list(r) for r in qiym]
    for r1, c1, r2, c2 in merged:
        if r1 >= len(g):
            continue
        v = g[r1][c1] if c1 < len(g[r1]) else None
        for r in range(r1, min(r2 + 1, len(g))):
            for c in range(c1, c2 + 1):
                while c >= len(g[r]):
                    g[r].append(None)
                g[r][c] = v
    return g


def _bloklar(g):
    """Bo'sh qatorlar bilan ajralgan jadval bloklari: [(boshi, oxiri)]."""
    bloklar, boshi = [], None
    for i, row in enumerate(g):
        bosh = all(_bosh(v) for v in row)
        if not bosh and boshi is None:
            boshi = i
        if bosh and boshi is not None:
            bloklar.append((boshi, i - 1)); boshi = None
    if boshi is not None:
        bloklar.append((boshi, len(g) - 1))
    # Sarlavha bilan ma'lumot orasida 1–2 bo'sh qator bo'lsa (davlat blankalarida ko'p) — bu bitta jadval:
    # qisqa blok (sarlavha) keyingi blokka qo'shiladi
    birlashgan = []
    for b, o in bloklar:
        if birlashgan:
            pb, po = birlashgan[-1]
            if b - po - 1 <= 2 and po - pb + 1 <= 6:
                birlashgan[-1] = (pb, o)
                continue
        birlashgan.append((b, o))
    return birlashgan


def _keyingi_toliq(g, i, o):
    """i-qatordan boshlab (o gacha) birinchi bo'sh bo'lmagan qator indeksi yoki None."""
    while i <= o:
        if not all(_bosh(v) for v in g[i]):
            return i
        i += 1
    return None


def _jadval_top(g, b, o):
    """Blok ichida sarlavha qatori(lar)ini va ma'lumot qismini topadi."""
    kenglik = max((sum(1 for v in g[i] if not _bosh(v)) for i in range(b, o + 1)), default=0)
    if kenglik < 2:
        return None
    sarlavha = None
    for i in range(b, min(o, b + 25) + 1):
        row = g[i]
        toliq = sum(1 for v in row if not _bosh(v))
        matn = sum(1 for v in row if _matnmi(v))
        # birlashgan nom/sarlavha butun qatorga yoyilgan bo'lsa (bir xil matn) — bu jadval nomi, ustunlar emas
        xil = len({str(v).strip() for v in row if not _bosh(v)})
        if toliq >= max(2, 0.6 * kenglik) and matn >= 0.7 * toliq and xil >= max(2, 0.4 * toliq):
            sarlavha = i
            break
    if sarlavha is None:
        return None
    # ko'p qatorli sarlavha: keyingi qator ham asosan matn, undan keyingi (bo'sh bo'lmagan) qatorda raqam bo'lsa
    oxirgi = sarlavha
    while True:
        k1 = _keyingi_toliq(g, oxirgi + 1, o)
        k2 = _keyingi_toliq(g, k1 + 1, o) if k1 is not None else None
        if k1 is None or k2 is None or k1 - oxirgi > 2:
            break
        keyingi = g[k1]
        toliq = sum(1 for v in keyingi if not _bosh(v))
        matn = sum(1 for v in keyingi if _matnmi(v))
        son = sum(1 for v in g[k2] if _sonmi(v))
        if toliq >= 2 and matn >= 0.8 * toliq and son >= 1 and not JAMI_RE.match(str(keyingi[0] or "")):
            oxirgi = k1
        else:
            break
    return sarlavha, oxirgi


def _ustun_nomlari(g, s, e, kenglik):
    nomlar = []
    for c in range(kenglik):
        qismlar = []
        for r in range(s, e + 1):
            v = g[r][c] if c < len(g[r]) else None
            v = "" if _bosh(v) else re.sub(r"\s+", " ", str(v)).strip()
            if v and (not qismlar or qismlar[-1] != v):
                qismlar.append(v)
        nom = " · ".join(qismlar) or f"ustun_{c + 1}"
        nomlar.append(nom if len(nom) <= 60 else nom[:57] + "…")
    sanoq = Counter()
    natija = []
    for n in nomlar:
        sanoq[n] += 1
        natija.append(n if sanoq[n] == 1 else f"{n} ({sanoq[n]})")
    return natija


def _jadvallar(varaq):
    g = _merged_toldir(varaq["qiym"], varaq["merged"])
    jad = []
    for b, o in _bloklar(g):
        t = _jadval_top(g, b, o)
        if not t:
            # sarlavhasiz blok oldingi jadvalning davomi (ma'lumot ichidagi bo'sh qatorlar) bo'lishi mumkin
            if jad:
                w = max((sum(1 for v in g[i] if not _bosh(v)) for i in range(b, o + 1)), default=0)
                last = jad[-1]
                if 2 <= w <= last["kenglik"] + 1 and not any(JAMI_RE.match(str(x)) for x in g[b][:3] if isinstance(x, str)):
                    last["malumot"] = (last["malumot"][0], o)
            continue
        s, e = t
        kenglik = max(len(g[r]) for r in range(s, o + 1))
        while kenglik > 0 and all(_bosh(g[r][kenglik - 1]) if kenglik - 1 < len(g[r]) else True for r in range(s, o + 1)):
            kenglik -= 1
        # "Davr: ____", "Tuzuvchi: ____" kabi blanka qatorlari jadval emas
        sarl = [g[s][c] for c in range(kenglik) if c < len(g[s]) and not _bosh(g[s][c])]
        if any(isinstance(x, str) and (x.strip().endswith(":") or re.fullmatch(r"\s*[_.…]{3,}\s*", x)) for x in sarl):
            continue
        jad.append({"sarlavha_qator": (s, e), "malumot": (e + 1, o), "kenglik": kenglik,
                    "ustunlar": _ustun_nomlari(g, s, e, kenglik), "nom_qatori": [g[r][0] for r in range(b, s)]})
    return g, jad


def _harf(c):
    s = ""
    c += 1
    while c:
        c, q = divmod(c - 1, 26)
        s = chr(65 + q) + s
    return s


# ------------------------------------------------------------------ ommaviy funksiyalar
def tuzilma(fayl, namuna=3):
    """Faylning qisqa xaritasi. Natija chop etiladi va matn sifatida qaytadi."""
    varaqlar, nomli = _grid(fayl)
    q = [f"FAYL: {os.path.basename(str(fayl))}  ({len(varaqlar)} varaq)"]
    if varaqlar and varaqlar[0].get("kodlash"):
        q.append(f"  kodlash: {varaqlar[0]['kodlash']}")
    if _kengaytma(fayl) in (".xls", ".xlsb", ".ods"):
        q.append("  eslatma: bu formatda faqat qiymatlar o'qiladi (formula va birlashgan kataklar ko'rinmaydi)")
    korilgan = {}
    for vi, v in enumerate(varaqlar):
        satr = len(v["qiym"])
        ust = max((len(r) for r in v["qiym"]), default=0)
        q.append(f"\nVARAQ {vi}: «{v['nomi']}»{'  [YASHIRIN]' if v['yashirin'] else ''}  — {satr} qator × {ust} ustun"
                 + (f", birlashgan kataklar: {len(v['merged'])}" if v["merged"] else ""))
        g, jad = _jadvallar(v)
        if not jad:
            q.append("  jadval topilmadi (matn yoki bo'sh varaq)")
        for ji, j in enumerate(jad):
            s, e = j["sarlavha_qator"]
            mb, mo = j["malumot"]
            nom = " ".join(str(x) for x in j["nom_qatori"] if not _bosh(x))[:120]
            q.append(f"  JADVAL {ji}: sarlavha {s + 1}{'–' + str(e + 1) if e > s else ''}-qator"
                     f"{' (ko`p qatorli)' if e > s else ''}, ma'lumot {mb + 1}–{mo + 1}-qator" + (f"; nomi: {nom}" if nom else ""))
            jami = [r for r in range(mb, mo + 1) if any(JAMI_RE.match(str(x)) for x in g[r][:3] if isinstance(x, str))]
            if jami:
                q.append(f"    'Jami' qatorlari: {', '.join(str(r + 1) for r in jami)} — hisobda ikki marta qo'shmang")
            toliq_q = sum(1 for r in range(mb, mo + 1) if r not in jami and any(not _bosh(x) for x in g[r][1:j["kenglik"]]))
            q.append(f"    to'ldirilgan qatorlar: {toliq_q}")
            # ko'p varaqli blankalarda ustunlar takrorlanadi — bir marta to'liq, keyin qisqa
            kalit = tuple(j["ustunlar"])
            if kalit in korilgan and len(kalit) > 3:
                q.append(f"    ustunlari VARAQ {korilgan[kalit]} dagi jadval bilan bir xil ({len(kalit)} ta)")
                continue
            korilgan.setdefault(kalit, vi)
            for c, nomi in enumerate(j["ustunlar"]):
                vals = [g[r][c] for r in range(mb, mo + 1) if c < len(g[r]) and not _bosh(g[r][c]) and r not in jami]
                f_soni = sum(1 for r in range(mb, mo + 1) if (r, c) in v["formula"] and r not in jami)
                if not vals:
                    if f_soni:
                        misol = next(v["formula"][(r, c)] for r in range(mb, mo + 1) if (r, c) in v["formula"])
                        q.append(f"    {_harf(c)}  {nomi}: {f_soni} ta formula, natijasi faylda saqlanmagan (Excel'da qayta "
                                 f"hisoblanmagan) — qiymatni formuladan o'zing hisobla: {misol[:70]}")
                    else:
                        q.append(f"    {_harf(c)}  {nomi}: bo'sh")
                    continue
                sonlar = sum(1 for x in vals if _sonmi(x))
                matnli_son = sum(1 for x in vals if isinstance(x, str) and _sonmi(x))
                sana = sum(1 for x in vals if hasattr(x, "year"))
                kod = bool(re.search(r"\b(kod|kodi|code|id|esr|inn|stir|raqam|№|nomer|номер|код)\b", nomi, re.I)) or (
                    sonlar == len(vals) and len(set(map(str, vals))) == len(vals) and
                    all(re.fullmatch(r"\d{5,}", str(x).replace(".0", "")) for x in vals))
                tur = "sana" if sana > 0.6 * len(vals) else "kod" if kod and sonlar > 0.6 * len(vals) else \
                    "son" if sonlar > 0.6 * len(vals) else "matn"
                qo = f" (formula: {f_soni} ta)" if f_soni else ""
                if tur == "kod":
                    qo += f" [identifikator — yig'ilmaydi; masalan: {', '.join(str(x) for x in vals[:namuna])}]"
                elif tur == "son":
                    nums = [float(str(x).replace(" ", "").replace(" ", "").replace(",", ".").rstrip("%")) for x in vals if _sonmi(x)]
                    qo += f" [{min(nums):g} … {max(nums):g}, yig'indi {sum(nums):g}]"
                    if matnli_son:
                        qo += f" ⚠ {matnli_son} tasi matn ko'rinishida"
                elif tur == "matn":
                    noyob = len(set(map(str, vals)))
                    qo += f" [{noyob} xil; masalan: {', '.join(repr(str(x))[:30] for x in list(dict.fromkeys(vals))[:namuna])}]"
                q.append(f"    {_harf(c)}  {nomi}: {tur}, {len(vals)} ta{qo}")
        # shablon (blanka): yorliq yonidagi bo'sh joylar va formulali bo'sh jadval qismlari
        joylar = []
        for r, row in enumerate(g):
            for c, val in enumerate(row):
                if isinstance(val, str) and re.fullmatch(r"\s*[_.…]{3,}\s*", val):
                    yorliq = next((str(row[k]) for k in range(c - 1, -1, -1) if not _bosh(row[k])), "")
                    joylar.append(f"{_harf(c)}{r + 1} ({val.strip()[:6]}{', yorliq «' + yorliq[:30] + '»' if yorliq else ''})")
                elif isinstance(val, str) and val.strip().endswith(":") and len(val) < 40:
                    if c + 1 >= len(row) or _bosh(row[c + 1]):
                        if (r, c + 1) not in v["formula"]:
                            joylar.append(f"{_harf(c + 1)}{r + 1} (bo'sh, yorliq «{val.strip()[:30]}»)")
        for j in jad:
            s, e = j["sarlavha_qator"]
            mb, mo = j["malumot"]
            if mo >= mb:
                continue
            f_qatorlar = sorted({r for (r, c) in v["formula"] if r > e})
            if f_qatorlar:
                r1, r2 = f_qatorlar[0], f_qatorlar[0]
                while r2 + 1 in f_qatorlar:
                    r2 += 1
                f_ust = sorted({c for (r, c) in v["formula"] if r1 <= r <= r2})
                bosh_ust = [c for c in range(j["kenglik"]) if c not in f_ust]
                joylar.append(f"jadval {_harf(bosh_ust[0]) if bosh_ust else 'A'}{r1 + 1}:{_harf(bosh_ust[-1]) if bosh_ust else 'A'}{r2 + 1} "
                              f"(ustunlar: {', '.join(j['ustunlar'][c] for c in bosh_ust)}) — qiymat yoziladi; "
                              f"{', '.join(_harf(c) for c in f_ust)} ustunida formula — tegilmaydi")
        if joylar:
            q.append("  TO'LDIRILADIGAN JOYLAR (shablon): " + "; ".join(joylar[:12])
                     + "\n    → shablon_toldir() bilan faqat shu joylarga yoz; yorliq kataklariga va formulalarga tegma")
        if v["formula"]:
            f = v["formula"]
            boshqa = sorted({(a or b) for x in f.values() for a, b in re.findall(r"(?:'([^']+)'|([A-Za-z_Ѐ-ӿ][\w.Ѐ-ӿ]*))!", x)}
                            - {v["nomi"]})
            funks = Counter(fn for x in f.values() for fn in re.findall(r"([A-Z][A-Z0-9.]+)\(", x))
            q.append(f"  FORMULALAR: {len(f)} ta; funksiyalar: {', '.join(f'{k}×{n}' for k, n in funks.most_common(6))}"
                     + (f"; bu varaq shu varaqlardan O'QIYDI (ularni o'zgartirmaydi): {', '.join(boshqa)}" if boshqa else ""))
            for (r, c), x in list(f.items())[:namuna]:
                q.append(f"    {_harf(c)}{r + 1}: {x[:90]}")
        for sq, f1 in v["validatsiya"][:3]:
            q.append(f"  TANLOV RO'YXATI {sq}: {str(f1)[:80]}")
    if nomli:
        q.append("\nNOMLI DIAPAZONLAR: " + "; ".join(f"{n} = {t}" for n, t in nomli[:10]))
    matn = "\n".join(q)
    print(matn)
    return matn


def tozala(df):
    """Matnni tekislaydi, apostroflarni bir xil qiladi, matn ko'rinishidagi raqamlarni songa, bo'sh qator/ustunlarni olib tashlaydi."""
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c]):
            s = df[c].map(lambda x: re.sub(r"\s+", " ", x.translate(APOSTROF)).strip() if isinstance(x, str) else x)
            s = s.replace({"": None, "-": None, "—": None})
            nonbosh = s.dropna()
            if len(nonbosh) and nonbosh.map(_sonmi).mean() > 0.8:
                s = pd.to_numeric(s.map(lambda x: str(x).replace(" ", "").replace(" ", "").replace(",", ".").rstrip("%")
                                         if isinstance(x, str) else x), errors="coerce")
            df[c] = s
    df = df.dropna(how="all").dropna(axis=1, how="all")
    return df.reset_index(drop=True)


def oqi(fayl, varaq=0, jadval=0, jami_qoldir=False):
    """Jadvalni DataFrame qilib qaytaradi. varaq — nomi yoki tartib raqami (yashirinlar ham hisoblanadi)."""
    varaqlar, _ = _grid(fayl)
    v = next((x for x in varaqlar if x["nomi"] == varaq), None) if isinstance(varaq, str) else varaqlar[varaq]
    if v is None:
        raise ValueError(f"Varaq topilmadi: {varaq}. Mavjud: {[x['nomi'] for x in varaqlar]}")
    g, jad = _jadvallar(v)
    if not jad:
        raise ValueError(f"«{v['nomi']}» varag'ida jadval topilmadi — tuzilma() bilan tekshiring")
    j = jad[jadval]
    mb, mo = j["malumot"]
    rows = [(g[r] + [None] * j["kenglik"])[: j["kenglik"]] for r in range(mb, mo + 1)]
    df = pd.DataFrame(rows, columns=j["ustunlar"])
    jami_mask = df.apply(lambda r: any(isinstance(x, str) and JAMI_RE.match(x) for x in list(r)[:3]), axis=1)
    jami = df[jami_mask]
    if not jami_qoldir:
        df = df[~jami_mask]
    df = tozala(df)
    # attrs ichida DataFrame saqlanmaydi (pandas merge/concat'ni buzadi) — oddiy ro'yxat
    df.attrs["jami"] = tozala(jami).to_dict("records") if len(jami) else []
    df.attrs["manba"] = f"{os.path.basename(str(fayl))} › {v['nomi']}"
    return df


def _yol(fayl):
    os.makedirs(PAPKA, exist_ok=True)
    nom = os.path.basename(str(fayl))
    if not nom.lower().endswith((".xlsx", ".xlsm")):
        nom += ".xlsx"
    nom = re.sub(r"[^A-Za-z0-9_.-]+", "_", nom)
    return os.path.join(PAPKA, nom), nom


def hisobot(fayl, varaqlar, sarlavha="", manba="", izoh="", jami=True, diagramma=None, foiz_ustunlar=()):
    """Rasmiy formatdagi Excel hisobot.
    varaqlar: {"Varaq nomi": DataFrame} yoki bitta DataFrame.
    diagramma: {"varaq": nom, "tur": "column"|"bar"|"line"|"pie", "x": ustun, "y": [ustunlar], "sarlavha": "..."}
    foiz_ustunlar: shu ustunlar 0,0% formatda (qiymat 0.153 = 15,3%)."""
    if isinstance(varaqlar, pd.DataFrame):
        varaqlar = {"Hisobot": varaqlar}
    yol, nom = _yol(fayl)
    with pd.ExcelWriter(yol, engine="xlsxwriter") as xw:
        wb = xw.book
        f_sarl = wb.add_format({"bold": True, "font_size": 14, "font_color": "#0B3C6E"})
        f_izoh = wb.add_format({"italic": True, "font_color": "#5F6B7A"})
        f_bosh = wb.add_format({"bold": True, "bg_color": "#0B3C6E", "font_color": "white", "border": 1, "text_wrap": True,
                                "valign": "vcenter", "align": "center"})
        f_son = wb.add_format({"num_format": "#,##0", "border": 1, "border_color": "#E4E8EE"})
        f_kasr = wb.add_format({"num_format": "#,##0.0#", "border": 1, "border_color": "#E4E8EE"})
        f_foiz = wb.add_format({"num_format": "0.0%", "border": 1, "border_color": "#E4E8EE"})
        f_matn = wb.add_format({"border": 1, "border_color": "#E4E8EE"})
        f_sana = wb.add_format({"num_format": "dd.mm.yyyy", "border": 1, "border_color": "#E4E8EE"})
        f_jami = wb.add_format({"bold": True, "top": 2, "bg_color": "#F4F7FB", "num_format": "#,##0.##"})
        joy = {}
        for vnom, df in varaqlar.items():
            vnom = re.sub(r"[\[\]:*?/\\]", "_", str(vnom))[:31]
            df = df.reset_index(drop=True)
            ust = 3 if (sarlavha or manba or izoh) else 0
            ws = wb.add_worksheet(vnom)
            xw.sheets[vnom] = ws
            if sarlavha:
                ws.write(0, 0, sarlavha, f_sarl)
            pastki = " · ".join(x for x in (izoh, f"Manba: {manba}" if manba else "", f"Tuzildi: {time.strftime('%d.%m.%Y')}") if x)
            if ust:
                ws.write(1, 0, pastki, f_izoh)
            for c, col in enumerate(df.columns):
                ws.write(ust, c, str(col), f_bosh)
                ser = df[col]
                sonli = pd.api.types.is_numeric_dtype(ser) and not pd.api.types.is_bool_dtype(ser)
                sana = pd.api.types.is_datetime64_any_dtype(ser)
                for r, v in enumerate(ser.tolist()):
                    if v is None or (isinstance(v, float) and pd.isna(v)):
                        ws.write_blank(ust + 1 + r, c, None, f_matn)
                    elif sana:
                        ws.write_datetime(ust + 1 + r, c, pd.Timestamp(v).to_pydatetime(), f_sana)
                    elif sonli:
                        fmt = f_foiz if col in foiz_ustunlar else (f_son if float(v) == int(float(v)) else f_kasr)
                        ws.write_number(ust + 1 + r, c, float(v), fmt)
                    else:
                        ws.write(ust + 1 + r, c, v, f_matn)
                kenglik = max([len(str(col))] + [len(str(x)) for x in ser.head(200).tolist()]) + 2
                ws.set_column(c, c, min(max(kenglik, 8), 48))
            oxirgi = ust + len(df)
            if jami and len(df):
                ws.write(oxirgi + 1, 0, "Jami", f_jami)
                for c, col in enumerate(df.columns):
                    if c and pd.api.types.is_numeric_dtype(df[col]) and col not in foiz_ustunlar:
                        ws.write_formula(oxirgi + 1, c, f"=SUBTOTAL(109,{_harf(c)}{ust + 2}:{_harf(c)}{oxirgi + 1})", f_jami)
            ws.freeze_panes(ust + 1, 1)
            if len(df):
                ws.autofilter(ust, 0, oxirgi, len(df.columns) - 1)
            ws.set_row(ust, 32)
            joy[vnom] = (ws, df, ust)
        if diagramma:
            vnom = diagramma.get("varaq") or next(iter(joy))
            ws, df, ust = joy[vnom]
            ch = wb.add_chart({"type": diagramma.get("tur", "column")})
            xc = list(df.columns).index(diagramma["x"])
            for col in diagramma["y"]:
                yc = list(df.columns).index(col)
                ch.add_series({"name": [vnom, ust, yc], "categories": [vnom, ust + 1, xc, ust + len(df), xc],
                               "values": [vnom, ust + 1, yc, ust + len(df), yc], "data_labels": {"value": len(df) <= 12}})
            ch.set_title({"name": diagramma.get("sarlavha", sarlavha or "")})
            ch.set_style(10)
            ch.set_legend({"position": "bottom" if len(diagramma["y"]) > 1 else "none"})
            ws.insert_chart(ust, len(df.columns) + 1, ch, {"x_scale": 1.4, "y_scale": 1.3})
    from aida_tahrir import _korish_yarat
    _korish_yarat(yol)
    md = f"[{nom}]({URL}/{nom})"
    print(f"{md}\nchatda ko'rsatish: excel_korish(\"{nom}\") asbobini chaqir; keyingi o'zgarishlar shu faylda (ustun_qosh, tahrir...)")
    return md


def shablon_toldir(shablon, yangi_fayl, kataklar=None, jadval=None):
    """Mavjud Excel shaklini (bezak, formulalar, birlashgan kataklar) saqlab, yangi qiymat yozadi.
    kataklar: {"Varaq!B5": qiymat, "C7": qiymat}  (varaqsiz — birinchi varaq)
    jadval:  {"varaq": nom_yoki_raqam, "boshi": "A6", "df": DataFrame}  — qatorlab yoziladi; formulali kataklarga tegilmaydi."""
    from openpyxl import load_workbook
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
    wb = load_workbook(shablon)
    ozgardi = 0
    for manzil, qiymat in (kataklar or {}).items():
        vnom, _, kat = manzil.rpartition("!")
        ws = wb[vnom.strip("'")] if vnom else wb.worksheets[0]
        ws[kat] = qiymat
        ozgardi += 1
    otkazildi = 0
    if jadval:
        v = jadval.get("varaq", 0)
        ws = wb[v] if isinstance(v, str) else wb.worksheets[v]
        harf, qator = coordinate_from_string(jadval["boshi"])
        c0 = column_index_from_string(harf)
        for i, row in enumerate(jadval["df"].itertuples(index=False)):
            for j, val in enumerate(row):
                kat = ws.cell(row=qator + i, column=c0 + j)
                if isinstance(kat.value, str) and kat.value.startswith("="):
                    otkazildi += 1
                    continue
                kat.value = None if (isinstance(val, float) and pd.isna(val)) else val
                ozgardi += 1
    yol, nom = _yol(yangi_fayl)
    try:
        wb.calculation.fullCalcOnLoad = True
    except Exception:
        pass
    wb.save(yol)
    from aida_tahrir import _korish_yarat
    _korish_yarat(yol)
    md = f"[{nom}]({URL}/{nom})"
    print(f"{ozgardi} katak yozildi" + (f", {otkazildi} ta formulali katak saqlab qolindi" if otkazildi else "") +
          f"\n{md}\nchatda ko'rsatish: excel_korish(\"{nom}\") asbobini chaqir; keyingi o'zgarishlar shu faylda (tahrir, ustun_qosh...)")
    return md


def solishtir(a, b, kalit):
    """Ikki jadval farqi kalit ustun(lar) bo'yicha: {"qoshilgan", "ochirilgan", "ozgargan"} DataFrame'lari."""
    kalit = [kalit] if isinstance(kalit, str) else list(kalit)
    a, b = a.drop_duplicates(kalit), b.drop_duplicates(kalit)
    m = a.merge(b, on=kalit, how="outer", suffixes=(" (eski)", " (yangi)"), indicator=True)
    qosh = m[m["_merge"] == "right_only"].drop(columns="_merge")
    och = m[m["_merge"] == "left_only"].drop(columns="_merge")
    ikki = m[m["_merge"] == "both"].drop(columns="_merge")
    umumiy = [c for c in a.columns if c in b.columns and c not in kalit]
    farq = pd.Series(False, index=ikki.index)
    for c in umumiy:
        e, y = ikki[f"{c} (eski)"], ikki[f"{c} (yangi)"]
        farq |= ~((e == y) | (e.isna() & y.isna()))
    ozg = ikki[farq]
    print(f"qo'shilgan: {len(qosh)}, o'chirilgan: {len(och)}, o'zgargan: {len(ozg)}, bir xil: {len(ikki) - len(ozg)}")
    return {"qoshilgan": qosh.dropna(axis=1, how="all"), "ochirilgan": och.dropna(axis=1, how="all"), "ozgargan": ozg}


def birlashtir(fayllar, varaq=0, jadval=0):
    """Bir xil tuzilmali fayllarni bitta jadvalga; "manba_fayl" ustuni qo'shiladi."""
    qismlar = []
    for f in fayllar:
        df = oqi(f, varaq, jadval)
        df.insert(0, "manba_fayl", os.path.basename(str(f)))
        qismlar.append(df)
    natija = pd.concat(qismlar, ignore_index=True)
    farqli = {os.path.basename(str(f)): set(d.columns) ^ set(qismlar[0].columns) for f, d in zip(fayllar, qismlar)}
    farqli = {k: v for k, v in farqli.items() if v}
    print(f"{len(fayllar)} fayl, {len(natija)} qator" + (f"; ustunlari farq qiladi: {farqli}" if farqli else ""))
    return natija


# bitta faylni joyida tahrirlash va chatda ko'rsatish
from aida_tahrir import ishchi, tahrir, ustun_qosh, qator_qosh, qator_ochir, varaq_yoz, orqaga, korish  # noqa: E402,F401
