"""Aida diagrammalari: rahbarlar uchun bir xil, rasmiy uslubdagi grafiklar.

    from aida_grafik import ustun, chiziq, guruh_ustun, doira, kpi

Har funksiya PNG ni /workspace/fayllar/ ga saqlaydi va chatga qo'yiladigan markdown qatorini qaytaradi va chop etadi:
    ![Sarlavha](http://<server>:8090/<fayl>.png)
Shu qatorni javobga AYNAN qo'yish kerak — rasm chatda ko'rinadi.

Barcha funksiyalarda:  sarlavha — nima ko'rsatilgani;  birlik — "mln tonna", "ta", "%";  manba — qayerdan olingani
(pastki chap burchakda yoziladi);  davr — "2015–2024" kabi (sarlavha ostida);  fayl — nomi (bo'lmasa sarlavhadan).
Raqamlar o'zbekcha formatda: 105,7 · 12 450.
"""
import os
import re
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

PAPKA = os.environ.get("AIDA_FAYLLAR", "/workspace/fayllar")
URL = os.environ.get("AIDA_FAYL_URL", "http://192.168.8.165:8090").rstrip("/")

# Rasmiy palitra: asosiy to'q ko'k, keyin tinch ranglar; ajratish uchun to'q sariq
ASOSIY = "#0B3C6E"
RANGLAR = ["#0B3C6E", "#2E7DBE", "#7FB3DE", "#E08A1E", "#5B8C5A", "#9C5B8C", "#8C8C8C", "#C44E52"]
AJRATISH = "#E08A1E"
MATN, IKKINCHI, TOR = "#1F2933", "#5F6B7A", "#E4E8EE"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": TOR, "axes.labelcolor": IKKINCHI,
    "xtick.color": IKKINCHI, "ytick.color": IKKINCHI, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": TOR, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
})


def son(v, kasr=None) -> str:
    """O'zbekcha son formati: 12 450 · 105,7 · 0,25"""
    if v is None:
        return "—"
    v = float(v)
    if kasr is None:            # aniqlik yo'qolmasin: 105,7 -> "105,7", lekin 12 450,0 -> "12 450"
        kasr = 0 if v == int(v) or abs(v) >= 10000 else (1 if abs(v) >= 10 else 2)
    s = f"{v:,.{kasr}f}".replace(",", " ").replace(".", ",")
    return s


def _oq(v, _=None) -> str:
    """O'q belgilari: ortiqcha nollarsiz (2,5 — "2,50" emas)."""
    return son(v, 0 if float(v) == int(v) else 1)


def _fayl(sarlavha, fayl):
    nom = fayl or re.sub(r"[^a-z0-9]+", "_", sarlavha.lower().translate(str.maketrans("ʻ‘’'`", "     ")))[:40].strip("_")
    nom = re.sub(r"[^A-Za-z0-9_-]+", "_", nom).strip("_") or "grafik"
    return f"{nom}_{time.strftime('%H%M%S')}.png"


def _bezak(fig, ax, sarlavha, davr, birlik, manba):
    fig.text(0.012, 0.965, sarlavha, fontsize=15, fontweight="bold", color=MATN, ha="left", va="top")
    osti = " · ".join(x for x in (davr, birlik) if x)
    if osti:
        fig.text(0.012, 0.905, osti, fontsize=11, color=IKKINCHI, ha="left", va="top")
    if manba:
        fig.text(0.012, 0.018, f"Manba: {manba}", fontsize=9, color=IKKINCHI, ha="left", va="bottom")
    if ax is not None:
        ax.tick_params(length=0)


def _saqla(fig, sarlavha, fayl, ust=0.84, chap=0.08, ong=0.97):
    os.makedirs(PAPKA, exist_ok=True)
    nom = _fayl(sarlavha, fayl)
    fig.subplots_adjust(top=ust, bottom=0.14, left=chap, right=ong)
    fig.savefig(os.path.join(PAPKA, nom), dpi=150)
    plt.close(fig)
    md = f"![{sarlavha}]({URL}/{nom})"
    print(md)
    return md


def ustun(nomlar, qiymatlar, sarlavha, birlik="", manba="", davr="", fayl=None, ajrat=None, gorizontal=None, kasr=None):
    """Solishtirish uchun ustunli diagramma. ajrat — ajratib ko'rsatiladigan ustun nomi yoki indeksi.
    Nomlar uzun yoki 8 tadan ko'p bo'lsa, avtomatik gorizontal chiziladi (eng kattasi tepada)."""
    nomlar, qiymatlar = [str(n) for n in nomlar], [float(q) for q in qiymatlar]
    if gorizontal is None:
        gorizontal = len(nomlar) > 8 or max(len(n) for n in nomlar) > 12
    if isinstance(ajrat, str):
        ajrat = nomlar.index(ajrat) if ajrat in nomlar else None
    ranglar = [AJRATISH if i == ajrat else ASOSIY for i in range(len(nomlar))]
    fig, ax = plt.subplots(figsize=(10, max(5.6, 0.42 * len(nomlar) + 1.8) if gorizontal else 5.6))
    if gorizontal:
        tartib = sorted(range(len(nomlar)), key=lambda i: qiymatlar[i])
        ax.barh([nomlar[i] for i in tartib], [qiymatlar[i] for i in tartib], color=[ranglar[i] for i in tartib], height=0.62)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_major_formatter(FuncFormatter(_oq))
        eng = max(qiymatlar) or 1
        for y, i in enumerate(tartib):
            ax.text(qiymatlar[i] + eng * 0.01, y, son(qiymatlar[i], kasr), va="center", fontsize=10, color=MATN)
        ax.set_xlim(0, eng * 1.12)
    else:
        ax.bar(nomlar, qiymatlar, color=ranglar, width=0.62)
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(FuncFormatter(_oq))
        eng = max(qiymatlar) or 1
        for x, q in enumerate(qiymatlar):
            ax.text(x, q + eng * 0.015, son(q, kasr), ha="center", va="bottom", fontsize=10, color=MATN, fontweight="bold")
        ax.set_ylim(0, eng * 1.15)
        if len(nomlar) > 5:
            plt.setp(ax.get_xticklabels(), rotation=0, fontsize=10)
    _bezak(fig, ax, sarlavha, davr, birlik, manba)
    return _saqla(fig, sarlavha, fayl)


def chiziq(x, seriyalar, sarlavha, birlik="", manba="", davr="", fayl=None, kasr=None):
    """Vaqt bo'yicha o'zgarish. seriyalar: {"Yuk": [..], "Yo'lovchi": [..]} yoki bitta ro'yxat.
    Har seriyaning oxirgi qiymati va boshidan beri o'zgarish foizi yozib qo'yiladi."""
    if not isinstance(seriyalar, dict):
        seriyalar = {sarlavha: seriyalar}
    # Yillar notekis bo'lsa (2016, 2021, 2023) haqiqiy oraliq bilan chiziladi — aks holda o'sish buzilib ko'rinadi
    try:
        xs = [float(v) for v in x]
        sonli = all(1900 <= v <= 2100 for v in xs) and len(set(xs)) == len(xs)
    except (TypeError, ValueError):
        sonli = False
    belgilar = [str(int(float(v))) if sonli else str(v) for v in x]
    pos = xs if sonli else list(range(len(x)))
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for n, (nom, qiym) in enumerate(seriyalar.items()):
        q = [None if v is None else float(v) for v in qiym]
        rang = RANGLAR[n % len(RANGLAR)]
        ax.plot(pos, q, color=rang, linewidth=2.6, marker="o", markersize=5, label=nom)
        oxirgi = max(i for i, v in enumerate(q) if v is not None)
        birinchi = min(i for i, v in enumerate(q) if v is not None)
        yozuv = son(q[oxirgi], kasr)
        if q[birinchi]:
            ozg = (q[oxirgi] - q[birinchi]) / abs(q[birinchi]) * 100
            yozuv += f"  ({'+' if ozg >= 0 else ''}{son(ozg, 1)}%)"
        ax.annotate(yozuv, (pos[oxirgi], q[oxirgi]), xytext=(6, 6), textcoords="offset points", fontsize=10,
                    color=rang, fontweight="bold")
    ax.yaxis.set_major_formatter(FuncFormatter(_oq))
    ax.grid(axis="x", visible=False)
    qadam = max(1, len(x) // 10) if len(x) > 12 else 1
    ax.set_xticks(pos[::qadam], belgilar[::qadam])
    if len(seriyalar) > 1:
        ax.legend(frameon=False, loc="upper left", ncol=min(4, len(seriyalar)))
    oraliq = (pos[-1] - pos[0]) or 1
    ax.set_xlim(pos[0] - oraliq * 0.04, pos[-1] + oraliq * 0.26)   # o'ngda oxirgi qiymat yozuvi uchun joy
    _bezak(fig, ax, sarlavha, davr, birlik, manba)
    return _saqla(fig, sarlavha, fayl)


def guruh_ustun(nomlar, seriyalar, sarlavha, birlik="", manba="", davr="", fayl=None, kasr=None):
    """Bir necha ko'rsatkichni guruhlab solishtirish: seriyalar = {"2023": [..], "2024": [..]}."""
    import numpy as np
    nomlar = [str(n) for n in nomlar]
    k = len(seriyalar)
    en = 0.8 / k
    fig, ax = plt.subplots(figsize=(10, 5.6))
    xs = np.arange(len(nomlar))
    eng = max(max(float(v) for v in q) for q in seriyalar.values()) or 1
    for n, (nom, qiym) in enumerate(seriyalar.items()):
        q = [float(v) for v in qiym]
        pos = xs - 0.4 + en * (n + 0.5)
        ax.bar(pos, q, width=en * 0.92, color=RANGLAR[n % len(RANGLAR)], label=nom)
        if len(nomlar) * k <= 16:
            for p, v in zip(pos, q):
                ax.text(p, v + eng * 0.012, son(v, kasr), ha="center", va="bottom", fontsize=9, color=MATN)
    ax.set_xticks(xs, nomlar)
    ax.yaxis.set_major_formatter(FuncFormatter(_oq))
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, eng * 1.15)
    ax.legend(frameon=False, loc="upper left", ncol=min(4, k))
    _bezak(fig, ax, sarlavha, davr, birlik, manba)
    return _saqla(fig, sarlavha, fayl)


def doira(nomlar, qiymatlar, sarlavha, birlik="", manba="", davr="", fayl=None):
    """Ulushlar (tarkib). 6 tadan ortiq bo'lak bo'lsa, kichiklari "Boshqalar" ga birlashtiriladi."""
    juft = sorted(zip([str(n) for n in nomlar], [float(q) for q in qiymatlar]), key=lambda t: -t[1])
    if len(juft) > 6:
        juft = juft[:5] + [("Boshqalar", sum(q for _, q in juft[5:]))]
    jami = sum(q for _, q in juft) or 1
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.grid(False)
    ax.pie([q for _, q in juft], colors=RANGLAR[:len(juft)], startangle=90, counterclock=False,
           wedgeprops={"width": 0.38, "edgecolor": "white", "linewidth": 2})
    ax.text(0, 0.06, son(jami), ha="center", va="center", fontsize=20, fontweight="bold", color=MATN)
    ax.text(0, -0.16, birlik or "jami", ha="center", va="center", fontsize=10, color=IKKINCHI)
    ax.legend([f"{n} — {son(q)} ({son(q / jami * 100, 1)}%)" for n, q in juft], frameon=False,
              loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=11)
    ax.set_aspect("equal")
    _bezak(fig, None, sarlavha, davr, "", manba)
    return _saqla(fig, sarlavha, fayl, chap=0.0, ong=0.52)


def kpi(korsatkichlar, sarlavha, manba="", davr="", fayl=None):
    """Asosiy ko'rsatkichlar kartochkalari (2–4 ta). Har biri: (nom, qiymat, birlik, o'zgarish_foizi yoki None).
    Masalan: kpi([("Yuk tashildi", 105.7, "mln tonna", 3.2), ("Yuk aylanmasi", 27.9, "mlrd t·km", None)], "2024-yil")"""
    n = len(korsatkichlar)
    fig = plt.figure(figsize=(10, 3.4))
    for i, k in enumerate(korsatkichlar):
        nom, qiymat, birlik, ozg = (list(k) + [None, None, None])[:4]
        x0 = 0.012 + i * (0.976 / n)
        w = 0.976 / n - 0.02
        fig.patches.append(matplotlib.patches.FancyBboxPatch((x0, 0.16), w, 0.6, boxstyle="round,pad=0,rounding_size=0.02",
                                                             transform=fig.transFigure, facecolor="#F4F7FB", edgecolor=TOR))
        fig.text(x0 + 0.02, 0.68, nom, fontsize=11, color=IKKINCHI, va="top")
        fig.text(x0 + 0.02, 0.42, son(qiymat), fontsize=26, fontweight="bold", color=ASOSIY, va="center")
        if birlik:
            fig.text(x0 + 0.02, 0.24, birlik, fontsize=10, color=IKKINCHI, va="center")
        if ozg is not None:
            rang = "#2E8B57" if ozg >= 0 else "#C44E52"
            fig.text(x0 + w - 0.02, 0.24, f"{'▲' if ozg >= 0 else '▼'} {son(abs(ozg), 1)}%", fontsize=11,
                     color=rang, ha="right", va="center", fontweight="bold")
    fig.text(0.012, 0.95, sarlavha, fontsize=15, fontweight="bold", color=MATN, va="top")
    if davr:
        fig.text(0.98, 0.95, davr, fontsize=11, color=IKKINCHI, va="top", ha="right")
    if manba:
        fig.text(0.012, 0.03, f"Manba: {manba}", fontsize=9, color=IKKINCHI)
    os.makedirs(PAPKA, exist_ok=True)
    nom = _fayl(sarlavha, fayl)
    fig.savefig(os.path.join(PAPKA, nom), dpi=150)
    plt.close(fig)
    md = f"![{sarlavha}]({URL}/{nom})"
    print(md)
    return md
