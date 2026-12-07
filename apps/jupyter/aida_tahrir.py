"""Bitta Excel faylini joyida tahrirlash va uni chatda ko'rsatish (aida_excel orqali import qilinadi).

    from aida_excel import ishchi, tahrir, ustun_qosh, qator_qosh, qator_ochir, varaq_yoz, orqaga, korish

Ish tartibi — odam Excel'da ishlagandek, har safar yangi fayl EMAS:
  yol = ishchi("/yuklanganlar/....xlsx")   bir marta: tahrirlanadigan nusxa /workspace/fayllar/<nom>.xlsx
  ustun_qosh(yol, "Bajarilish", formula="=E{r}/D{r}", format="0.0%")
  qator_qosh(yol, [["Jizzax", 900, 950, 1000, 1020]])
  qator_ochir(yol, "Hudud", "Farg'ona")
  tahrir(yol, kataklar={"B2": "2025-yil"})
  varaq_yoz(yol, "Xulosa", df, sarlavha="...")
  orqaga(yol)                               oxirgi o'zgarishni bekor qilish

Har saqlashdan oldin eski holat .versiyalar/ ga yoziladi; har saqlashdan keyin chat uchun ko'rinish (.korish/<nom>.html)
yangilanadi — uni Open WebUI'dagi `excel_korish(fayl_nomi)` asbobi chat ichida jadval qilib ochadi.
Formulalar faylda jonli qoladi; Excel faylni ochganda qayta hisoblaydi, ko'rinish uchun esa pycel hisoblaydi.
"""
import glob
import hashlib
import html
import os
import re
import shutil
import time

PAPKA = os.environ.get("AIDA_FAYLLAR", "/workspace/fayllar")
URL = os.environ.get("AIDA_FAYL_URL", "http://192.168.8.165:8090").rstrip("/")
VERS = os.path.join(PAPKA, ".versiyalar")
KOR = os.path.join(PAPKA, ".korish")
REF = re.compile(r"(?<![A-Za-z_\d.])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\d(])")


# ------------------------------------------------------------------ ishchi fayl va versiyalar
def _nom(yol):
    return os.path.basename(str(yol))


def _xesh(yol):
    return hashlib.md5(open(yol, "rb").read()).hexdigest()


def ishchi(fayl, yangidan=False):
    """Faylni tahrirlash uchun ishchi nusxaga aylantiradi va yo'lini qaytaradi. Yuklangan fayllar faqat o'qish uchun,
    shuning uchun /workspace/fayllar/ ga bir marta nusxa olinadi; .xls/.xlsb/.ods/.csv — .xlsx ga o'giriladi (qiymatlar).
    Shu nomdagi ishchi nusxa allaqachon bo'lsa, O'SHA ishlatiladi (oldingi tahrirlar saqlanadi); asl fayldan qaytadan
    boshlash uchun yangidan=True."""
    from aida_excel import _grid, _kengaytma
    src = str(fayl)
    if os.path.abspath(os.path.dirname(src)) == os.path.abspath(PAPKA) and _kengaytma(src) in (".xlsx", ".xlsm"):
        _korish_yarat(src)
        _xabar(src, "ishchi fayl")
        return src
    nom = re.sub(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}_", "", os.path.basename(src))
    asos, k = os.path.splitext(nom)
    asos = re.sub(r"[^A-Za-z0-9_-]+", "_", asos).strip("_") or "fayl"
    k = k.lower() if k.lower() in (".xlsx", ".xlsm") else ".xlsx"
    yol = os.path.join(PAPKA, asos + k)
    os.makedirs(PAPKA, exist_ok=True)
    if os.path.exists(yol) and not yangidan:
        _korish_yarat(yol)
        _xabar(yol, "mavjud ishchi nusxa ishlatildi (oldingi tahrirlar saqlangan; asl fayldan qayta boshlash: yangidan=True)")
        return yol
    if os.path.exists(yol):
        _versiya(yol)
    if _kengaytma(src) in (".xlsx", ".xlsm"):
        shutil.copy2(src, yol)
    else:
        from openpyxl import Workbook
        varaqlar, _ = _grid(src)
        wb = Workbook()
        wb.remove(wb.active)
        for v in varaqlar:
            ws = wb.create_sheet(re.sub(r"[\[\]:*?/\\]", "_", v["nomi"])[:31])
            for row in v["qiym"]:
                ws.append(list(row))
        wb.save(yol)
    _korish_yarat(yol)
    _xabar(yol, "ishchi fayl yaratildi — keyingi barcha o'zgarishlar shu faylda")
    return yol


def _versiya(yol):
    os.makedirs(VERS, exist_ok=True)
    # mikrosoniyagacha: bir soniyada bir necha o'zgarish bo'lsa ham versiyalar bir-birini bosmaydi
    nus = os.path.join(VERS, f"{_nom(yol)}.{time.strftime('%Y%m%d-%H%M%S')}{time.time_ns() // 1000 % 1000000:06d}.xlsx")
    shutil.copy2(yol, nus)
    return nus


def _versiyalar(yol):
    return sorted(glob.glob(os.path.join(VERS, f"{glob.escape(_nom(yol))}.*.xlsx")))


def _yukla(yol):
    from openpyxl import load_workbook
    return load_workbook(yol, keep_vba=str(yol).lower().endswith(".xlsm"))


def _saqla(wb, yol, nima):
    _versiya(yol)
    try:
        wb.calculation.fullCalcOnLoad = True   # Excel ochganda formulalarni qayta hisoblaydi
    except Exception:
        pass
    wb.save(yol)
    _korish_yarat(yol)
    _xabar(yol, nima)


def _xabar(yol, nima):
    nom = _nom(yol)
    print(f"{nima}: {nom}  (versiyalar: {len(_versiyalar(yol))})\n"
          f"yuklab olish: [{nom}]({URL}/{nom})\n"
          f"chatda ko'rsatish: excel_korish(\"{nom}\") asbobini chaqir")


def orqaga(yol):
    """Oxirgi o'zgarishni bekor qiladi (oldingi versiyani tiklaydi)."""
    v = _versiyalar(yol)
    if not v:
        print("Bekor qilinadigan o'zgarish yo'q.")
        return yol
    shutil.copy2(v[-1], yol)
    os.remove(v[-1])
    _korish_yarat(yol)
    _xabar(yol, "oxirgi o'zgarish bekor qilindi")
    return yol


# ------------------------------------------------------------------ formulalarni siljitish (qator qo'shish/o'chirish)
def _siljit(formula, chegara, n, varaq_bu, varaq_ozi, oxirgi_malumot=None):
    """chegara (1-asosli) va undan pastdagi havolalarni n qatorga suradi. Diapazon oxiri oxirgi_malumot ga teng bo'lsa,
    u ham suriladi (SUM(B6:B11) -> SUM(B6:B12)). Boshqa varaqqa ishora faqat o'sha varaq bo'lsa o'zgaradi."""
    if not isinstance(formula, str) or not formula.startswith("="):
        return formula

    def ozgart(m, mos):
        d1, harf, d2, raqam = m.group(1), m.group(2), m.group(3), int(m.group(4))
        if mos and raqam >= chegara:
            raqam = max(1, raqam + n)
        return f"{d1}{harf}{d2}{raqam}"

    natija = []
    for qism in re.split(r"('(?:[^']|'')+'!|[A-Za-z_][\w.]*!)", formula):
        if qism.endswith("!"):
            natija.append(qism)
            continue
        oldingi = natija[-1] if natija else ""
        mos = (oldingi.rstrip("!").strip("'") == varaq_bu) if oldingi.endswith("!") else (varaq_ozi == varaq_bu)
        # diapazonlar: oxiri oxirgi ma'lumot qatoriga teng bo'lsa kengaytiriladi/qisqartiriladi
        def diapazon(m):
            a, b = m.group(1), m.group(2)
            ma, mb = REF.fullmatch(a), REF.fullmatch(b)
            if not (ma and mb and mos):
                return m.group(0)
            ra, rb = int(ma.group(4)), int(mb.group(4))
            ra2 = ra + n if ra >= chegara else ra
            if n < 0:   # o'chirish: chegara-1 — o'chirilgan qator; diapazon oxiri unga teng bo'lsa ham qisqaradi
                rb2 = rb + n if rb >= chegara - 1 else rb
            else:
                rb2 = rb + n if (rb >= chegara or (oxirgi_malumot and rb == oxirgi_malumot)) else rb
            return f"{ma.group(1)}{ma.group(2)}{ma.group(3)}{max(1, ra2)}:{mb.group(1)}{mb.group(2)}{mb.group(3)}{max(1, rb2)}"
        qism = re.sub(r"(\$?[A-Z]{1,3}\$?\d+):(\$?[A-Z]{1,3}\$?\d+)", diapazon, qism)
        qism = re.sub(r"(?<!:)" + REF.pattern + r"(?!:)", lambda m: ozgart(m, mos), qism)
        natija.append(qism)
    return "".join(natija)


def _formulalarni_siljit(wb, varaq_bu, chegara, n, oxirgi_malumot):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    c.value = _siljit(c.value, chegara, n, varaq_bu, ws.title, oxirgi_malumot)


def _jadval(yol, varaq, jadval):
    """Varaq nomi, sarlavha qatori (1-asosli), ma'lumot qatorlari, jami qatorlari va kenglik."""
    from aida_excel import _grid, _jadvallar, JAMI_RE
    varaqlar, _ = _grid(yol)
    v = next(x for x in varaqlar if x["nomi"] == varaq) if isinstance(varaq, str) else varaqlar[varaq]
    g, jad = _jadvallar(v)
    if not jad:
        raise ValueError(f"«{v['nomi']}» varag'ida jadval topilmadi — tuzilma() bilan tekshir")
    j = jad[jadval]
    mb, mo = j["malumot"]
    jami = [r for r in range(mb, mo + 1) if any(isinstance(x, str) and JAMI_RE.match(x) for x in g[r][:3])]
    malumot = [r for r in range(mb, mo + 1) if r not in jami and any(x not in (None, "") for x in g[r])]
    return v["nomi"], j, [r + 1 for r in malumot], [r + 1 for r in jami]


def _uslub_nusxa(manba, nishon):
    from copy import copy
    if manba.has_style:
        nishon.font, nishon.fill, nishon.border = copy(manba.font), copy(manba.fill), copy(manba.border)
        nishon.alignment, nishon.number_format, nishon.protection = copy(manba.alignment), manba.number_format, copy(manba.protection)


# ------------------------------------------------------------------ tahrir amallari
def tahrir(yol, kataklar=None, jadval=None):
    """Kataklarga qiymat yoki formula yozadi: kataklar={"B5": 120, "Varaq2!C3": "=SUM(C1:C2)"}.
    jadval={"varaq": 0, "boshi": "A6", "df": DataFrame} — qatorlab yoziladi, formulali kataklarga tegilmaydi."""
    from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
    wb = _yukla(yol)
    n = 0
    for manzil, qiymat in (kataklar or {}).items():
        vnom, _, kat = manzil.rpartition("!")
        ws = wb[vnom.strip("'")] if vnom else wb.worksheets[0]
        ws[kat] = qiymat
        n += 1
    if jadval:
        v = jadval.get("varaq", 0)
        ws = wb[v] if isinstance(v, str) else wb.worksheets[v]
        harf, qator = coordinate_from_string(jadval["boshi"])
        c0 = column_index_from_string(harf)
        for i, row in enumerate(jadval["df"].itertuples(index=False)):
            for j, val in enumerate(row):
                kat = ws.cell(row=qator + i, column=c0 + j)
                if isinstance(kat.value, str) and kat.value.startswith("="):
                    continue
                kat.value = None if (isinstance(val, float) and val != val) else val
                n += 1
    _saqla(wb, yol, f"{n} katak yozildi")
    return yol


def ustun_qosh(yol, nom, formula=None, qiymatlar=None, varaq=0, jadval=0, format=None, jami=None):
    """Jadvalga o'ng tomondan yangi ustun qo'shadi. formula — har qator uchun shablon, {r} o'rniga qator raqami qo'yiladi:
    "=E{r}/D{r}". format: "0.0%", "#,##0", "#,##0.0". jami: "SUM"/"AVERAGE" — jami qatoriga formula yoziladi."""
    from openpyxl.utils import get_column_letter
    vnom, j, malumot, jami_q = _jadval(yol, varaq, jadval)
    wb = _yukla(yol)
    ws = wb[vnom]
    s, e = j["sarlavha_qator"]
    c = j["kenglik"] + 1
    for r in range(s + 1, e + 2):
        _uslub_nusxa(ws.cell(row=r, column=c - 1), ws.cell(row=r, column=c))
    ws.cell(row=e + 1, column=c, value=nom)
    if e > s:
        ws.cell(row=s + 1, column=c, value=None)
    for i, r in enumerate(malumot):
        kat = ws.cell(row=r, column=c)
        _uslub_nusxa(ws.cell(row=r, column=c - 1), kat)
        kat.value = formula.format(r=r) if formula else (qiymatlar[i] if qiymatlar is not None and i < len(qiymatlar) else None)
        if format:
            kat.number_format = format
    harf = get_column_letter(c)
    for r in jami_q:
        kat = ws.cell(row=r, column=c)
        _uslub_nusxa(ws.cell(row=r, column=c - 1), kat)
        kat.value = f"={jami}({harf}{malumot[0]}:{harf}{malumot[-1]})" if jami and malumot else None
        if format:
            kat.number_format = format
    w = ws.column_dimensions[get_column_letter(c - 1)].width
    ws.column_dimensions[harf].width = max(w or 10, len(str(nom)) + 2)
    _saqla(wb, yol, f"«{nom}» ustuni qo'shildi ({harf} ustun, {len(malumot)} qator)")
    return yol


def qator_qosh(yol, qatorlar, varaq=0, jadval=0):
    """Jadval oxiriga ("Jami" qatoridan oldin) qatorlar qo'shadi. qatorlar — ro'yxatlar ro'yxati (ustunlar tartibida) yoki
    lug'atlar ({"Hudud": "Jizzax", ...}). Uslub oldingi qatordan, formulali ustunlar formulasi avtomatik davom ettiriladi,
    "Jami" va boshqa formulalardagi diapazonlar kengaytiriladi."""
    from openpyxl.formula.translate import Translator
    vnom, j, malumot, jami_q = _jadval(yol, varaq, jadval)
    wb = _yukla(yol)
    ws = wb[vnom]
    oxirgi = malumot[-1]
    n = len(qatorlar)
    joy = oxirgi + 1
    if any(r >= joy for r in jami_q) or any(ws.cell(row=joy, column=c).value not in (None, "") for c in range(1, j["kenglik"] + 1)):
        ws.insert_rows(joy, n)
        _formulalarni_siljit(wb, vnom, joy, n, oxirgi)
        for m in list(ws.merged_cells.ranges):
            if m.min_row >= joy:
                m.shift(0, n)
    ustunlar = j["ustunlar"]
    # har ustun uchun formula manbasi: shu ustunda formulasi bor eng oxirgi ma'lumot qatori
    # (oxirgi qatorda tasodifan formula yo'qolgan bo'lsa ham, ustunning formulasi davom etsin)
    f_manba = {}
    for c in range(1, j["kenglik"] + 1):
        for rr in reversed(malumot):
            v = ws.cell(row=rr, column=c).value
            if isinstance(v, str) and v.startswith("="):
                f_manba[c] = ws.cell(row=rr, column=c)
                break
    for i, q in enumerate(qatorlar):
        r = joy + i
        if isinstance(q, dict):
            q = [q.get(u) for u in ustunlar]
        for c in range(1, j["kenglik"] + 1):
            manba = f_manba.get(c, ws.cell(row=oxirgi, column=c))
            kat = ws.cell(row=r, column=c)
            _uslub_nusxa(ws.cell(row=oxirgi, column=c), kat)
            qiymat = q[c - 1] if c - 1 < len(q) else None
            if isinstance(qiymat, str) and not qiymat.strip():
                qiymat = None
            # formulali ustun: qiymat berilmagan bo'lsa ham, berilgan bo'lsa ham (formula ustunini qo'lda to'ldirmaslik) formula davom etadi
            if isinstance(manba.value, str) and manba.value.startswith("=") and (qiymat is None or not str(qiymat).startswith("=")):
                kat.value = Translator(manba.value, origin=manba.coordinate).translate_formula(kat.coordinate)
            else:
                kat.value = qiymat
    _saqla(wb, yol, f"{n} qator qo'shildi ({joy}–{joy + n - 1}-qator)")
    return yol


def qator_ochir(yol, ustun, qiymat, varaq=0, jadval=0):
    """Jadvaldan `ustun` = `qiymat` bo'lgan qator(lar)ni o'chiradi; formulalardagi havolalar va diapazonlar to'g'rilanadi."""
    vnom, j, malumot, jami_q = _jadval(yol, varaq, jadval)
    if ustun not in j["ustunlar"]:
        raise ValueError(f"Ustun topilmadi: {ustun}. Mavjud: {j['ustunlar']}")
    c = j["ustunlar"].index(ustun) + 1
    wb = _yukla(yol)
    ws = wb[vnom]
    norm = lambda x: re.sub(r"[‘’ʻʼ`]", "'", str(x)).strip().casefold()
    topildi = [r for r in malumot if norm(ws.cell(row=r, column=c).value) == norm(qiymat)]
    if not topildi:
        print(f"«{qiymat}» topilmadi ({ustun} ustunida). Hech narsa o'zgarmadi.")
        return yol
    for r in sorted(topildi, reverse=True):
        ws.delete_rows(r, 1)
        _formulalarni_siljit(wb, vnom, r + 1, -1, None)
    _saqla(wb, yol, f"{len(topildi)} qator o'chirildi ({ustun} = {qiymat})")
    return yol


def varaq_yoz(yol, nom, df, sarlavha="", manba="", jami=True, foiz_ustunlar=()):
    """Mavjud faylga yangi varaq qo'shadi (shu nomli varaq bo'lsa almashtiradi): rasmiy format, jonli SUBTOTAL jami."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    import pandas as pd
    wb = _yukla(yol)
    nom = re.sub(r"[\[\]:*?/\\]", "_", str(nom))[:31]
    if nom in wb.sheetnames:
        del wb[nom]
    ws = wb.create_sheet(nom)
    ust = 3 if (sarlavha or manba) else 0
    if sarlavha:
        ws.cell(row=1, column=1, value=sarlavha).font = Font(bold=True, size=14, color="0B3C6E")
    if ust:
        ws.cell(row=2, column=1, value=" · ".join(x for x in (f"Manba: {manba}" if manba else "", f"Tuzildi: {time.strftime('%d.%m.%Y')}") if x)).font = Font(italic=True, color="5F6B7A")
    chiz = Side(style="thin", color="E4E8EE")
    df = df.reset_index(drop=True)
    for c, col in enumerate(df.columns, 1):
        k = ws.cell(row=ust + 1, column=c, value=str(col))
        k.font, k.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="0B3C6E")
        k.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        sonli = pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col])
        for r, v in enumerate(df[col].tolist(), ust + 2):
            k = ws.cell(row=r, column=c, value=None if (isinstance(v, float) and v != v) else v)
            k.border = Border(top=chiz, bottom=chiz, left=chiz, right=chiz)
            if sonli:
                k.number_format = "0.0%" if col in foiz_ustunlar else ("#,##0" if all(float(x) == int(float(x)) for x in df[col].dropna()) else "#,##0.0#")
        ws.column_dimensions[get_column_letter(c)].width = min(max(len(str(col)), *(len(str(x)) for x in df[col].head(200))) + 2, 48)
        if jami and c > 1 and sonli and col not in foiz_ustunlar and len(df):
            h = get_column_letter(c)
            k = ws.cell(row=ust + 2 + len(df), column=c, value=f"=SUBTOTAL(109,{h}{ust + 2}:{h}{ust + 1 + len(df)})")
            k.font = Font(bold=True)
            k.number_format = "#,##0.##"
    if jami and len(df):
        ws.cell(row=ust + 2 + len(df), column=1, value="Jami").font = Font(bold=True)
    ws.freeze_panes = ws.cell(row=ust + 2, column=2)
    if len(df):
        ws.auto_filter.ref = f"A{ust + 1}:{get_column_letter(len(df.columns))}{ust + 1 + len(df)}"
    _saqla(wb, yol, f"«{nom}» varag'i yozildi ({len(df)} qator)")
    return yol


# ------------------------------------------------------------------ chat uchun ko'rinish
def _qiymatlar(yol):
    """Formulalar natijasi: avval faylda saqlangani, bo'lmasa pycel bilan hisoblanadi."""
    from openpyxl import load_workbook
    wb_v = load_workbook(yol, data_only=True)
    natija = {}
    kerak = []
    wb_f = load_workbook(yol)
    for ws in wb_f.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    v = wb_v[ws.title][c.coordinate].value
                    if v is None:
                        kerak.append(f"'{ws.title}'!{c.coordinate}")
                    else:
                        natija[(ws.title, c.coordinate)] = v
    if kerak:
        import contextlib
        import io
        import logging
        logging.getLogger("pycel").setLevel(logging.CRITICAL)
        try:
            from pycel import ExcelCompiler
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                xc = ExcelCompiler(filename=str(yol))
                for adr in kerak:
                    try:
                        v = xc.evaluate(adr)
                        if v is not None and not (isinstance(v, str) and v.startswith("#")) and type(v).__name__ not in ("ExcelError",):
                            vnom, kat = adr.rsplit("!", 1)
                            natija[(vnom.strip("'"), kat)] = v
                    except Exception:
                        pass
        except Exception:
            pass
    return natija


def _korinish(v, fmt):
    if v is None:
        return ""
    if hasattr(v, "strftime"):
        return v.strftime("%d.%m.%Y")
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (int, float)):
        f = (fmt or "General")
        if "%" in f:
            kasr = len(f.split(".")[1].rstrip("%")) if "." in f else 0
            return f"{v * 100:,.{kasr}f}%".replace(",", " ").replace(".", ",")
        kasr = len(re.sub(r"[^0#]", "", f.split(".")[1])) if "." in f else (0 if float(v) == int(v) else 2)
        s = f"{v:,.{kasr}f}" if ("," in f or abs(v) >= 1000) else f"{v:.{kasr}f}"
        return s.replace(",", " ").replace(".", ",")
    return str(v)


def _rang(c):
    try:
        rgb = c.rgb if c is not None and c.type == "rgb" else None
        return f"#{rgb[-6:]}" if isinstance(rgb, str) and len(rgb) >= 6 and rgb not in ("00000000",) else None
    except Exception:
        return None


def _korish_yarat(yol, maks_qator=300, maks_ustun=40):
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
    os.makedirs(KOR, exist_ok=True)
    wb = load_workbook(yol)
    qiym = _qiymatlar(yol)
    nom = _nom(yol)
    tablar, panellar = [], []
    for i, ws in enumerate(wb.worksheets):
        qatorlar = min(ws.max_row, maks_qator)
        ustunlar = min(ws.max_column, maks_ustun)
        birlash, yashir = {}, set()
        for m in ws.merged_cells.ranges:
            birlash[(m.min_row, m.min_col)] = (m.max_row - m.min_row + 1, m.max_col - m.min_col + 1)
            for r in range(m.min_row, m.max_row + 1):
                for c in range(m.min_col, m.max_col + 1):
                    if (r, c) != (m.min_row, m.min_col):
                        yashir.add((r, c))
        q = ["<table><thead><tr><th class='b'></th>"]
        for c in range(1, ustunlar + 1):
            w = ws.column_dimensions[get_column_letter(c)].width
            q.append(f"<th class='b' style='min-width:{int((w or 9) * 7)}px'>{get_column_letter(c)}</th>")
        q.append("</tr></thead><tbody>")
        for r in range(1, qatorlar + 1):
            q.append(f"<tr><th class='b'>{r}</th>")
            oqish = 0
            for c in range(1, ustunlar + 1):
                if (r, c) in yashir:
                    continue
                if oqish:           # oldingi uzun matn shu bo'sh katakka "oqib" o'tgan (Excel'dagidek)
                    oqish -= 1
                    continue
                k = ws.cell(row=r, column=c)
                v = k.value
                if isinstance(v, str) and not v.startswith("=") and (r, c) not in birlash and len(v) > 12:
                    while c + oqish + 1 <= ustunlar and (r, c + oqish + 1) not in yashir and (r, c + oqish + 1) not in birlash \
                            and ws.cell(row=r, column=c + oqish + 1).value in (None, "") and oqish < 8:
                        oqish += 1
                    if oqish:
                        birlash[(r, c)] = (1, oqish + 1)
                f = isinstance(v, str) and v.startswith("=")
                if f:
                    v = qiym.get((ws.title, k.coordinate), v)
                st = []
                if k.font is not None and k.font.b:
                    st.append("font-weight:600")
                if k.font is not None and k.font.i:
                    st.append("font-style:italic")
                fg = _rang(k.font.color) if k.font is not None else None
                bg = _rang(k.fill.fgColor) if k.fill is not None and k.fill.fill_type == "solid" else None
                if fg and fg.lower() != "#000000":
                    st.append(f"color:{fg}")
                if bg:
                    st.append(f"background:{bg}")
                son = isinstance(v, (int, float)) and not isinstance(v, bool)
                al = k.alignment.horizontal if k.alignment is not None else None
                if al in ("center", "right", "left"):
                    st.append(f"text-align:{al}")
                elif son:
                    st.append("text-align:right")
                span = ""
                if (r, c) in birlash:
                    rs, cs = birlash[(r, c)]
                    span = (f" rowspan='{rs}'" if rs > 1 else "") + (f" colspan='{cs}'" if cs > 1 else "")
                matn = html.escape(_korinish(v, k.number_format)) if not (f and v == k.value) else f"<i class='f'>{html.escape(str(v))}</i>"
                title = f" title='{html.escape(k.value)}'" if f else ""
                q.append(f"<td{span}{title} style='{';'.join(st)}'>{matn}</td>")
            q.append("</tr>")
        q.append("</tbody></table>")
        if ws.max_row > maks_qator or ws.max_column > maks_ustun:
            q.append(f"<p class='izoh'>Faqat birinchi {qatorlar} qator va {ustunlar} ustun ko'rsatildi (jami {ws.max_row}×{ws.max_column}).</p>")
        yashirin = " (yashirin)" if ws.sheet_state != "visible" else ""
        tablar.append(f"<input type='radio' name='v' id='v{i}' {'checked' if i == 0 else ''}><label for='v{i}'>{html.escape(ws.title)}{yashirin}</label>")
        panellar.append(f"<div class='p' id='p{i}'>{''.join(q)}</div>")
    css_tab = "".join(f"#v{i}:checked~.ps #p{i}{{display:block}}" for i in range(len(panellar)))
    sahifa = f"""<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(nom)}</title><style>
body{{margin:0;font:13px/1.35 -apple-system,Segoe UI,Roboto,sans-serif;background:#fff;color:#1f2933}}
.top{{display:flex;justify-content:space-between;align-items:center;padding:8px 10px;background:#0B3C6E;color:#fff}}
.top a{{color:#fff;font-weight:600}} input{{display:none}}
label{{display:inline-block;padding:6px 12px;margin:6px 2px 0;border:1px solid #d8dee6;border-bottom:none;border-radius:6px 6px 0 0;
cursor:pointer;background:#f4f7fb;color:#5f6b7a}} input:checked+label{{background:#fff;color:#0B3C6E;font-weight:600}}
.ps{{border-top:1px solid #d8dee6}} .p{{display:none;overflow:auto;max-height:520px}} {css_tab}
table{{border-collapse:collapse}} td,th{{border:1px solid #e4e8ee;padding:3px 6px;white-space:nowrap}}
th.b{{background:#f0f3f7;color:#7b8794;font-weight:500;position:sticky;top:0;z-index:1}} tbody th.b{{position:sticky;left:0}}
i.f{{color:#9aa5b1}} .izoh{{color:#7b8794;padding:6px 10px}}
</style></head><body><div class='top'><span>📊 {html.escape(nom)}</span><a href='{URL}/{html.escape(nom)}' target='_blank'>Yuklab olish</a></div>
{''.join(tablar)}<div class='ps'>{''.join(panellar)}</div></body></html>"""
    open(os.path.join(KOR, nom + ".html"), "w", encoding="utf-8").write(sahifa)
    return os.path.join(KOR, nom + ".html")


def korish(yol):
    """Ko'rinishni qayta yaratadi (fayl tashqaridan o'zgargan bo'lsa)."""
    _korish_yarat(yol)
    _xabar(yol, "ko'rinish yangilandi")
    return yol
