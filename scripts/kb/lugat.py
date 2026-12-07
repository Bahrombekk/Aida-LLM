"""Kodlar lug'atini quradi -> var/data/bilim/lugat.json (apps/bilim/kod.py o'qiydi).

  scripts/kb/run.sh lugat.py

Manbalar:
  apps/bilim/lugat/atamalar.md   qo'lda tuzilgan va bazadagi hujjatlar bilan tekshirilgan lug'at
                                 (bo'linmalar, qisqartmalar, vagon turlari, atamalar). Tahrirlash shu faylda.
  bilim.db -> "ESR kodlari" hujjati   stansiyalar va ESR kodlari (437 ta)
"""
import json
import os
import re
import sqlite3
import sys

DATA = os.environ.get("AIDA_BILIM", "/data")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
MD = os.path.join(ROOT, "apps", "bilim", "lugat", "atamalar.md")

TURLAR = {
    "PCH": ("temir yo'l masofasi", "yo'lning ustki qurilmasi — rels, shpala, ballast, strelka o'tkazgichlarini saqlaydi"),
    "ECH": ("elektr ta'minoti masofasi", "kontakt tarmog'i va tortish podstansiyalarini saqlaydi"),
    "SHCH": ("signallashtirish va aloqa masofasi", "svetofor, markazlashtirish, blokirovka va aloqa qurilmalarini saqlaydi"),
    "MTU": ("mintaqaviy temir yo'l uzeli", ""),
}


def toza(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", s)).strip(" .")


def main():
    md = open(MD, encoding="utf-8").read()
    out = {"manbalar": {
        "bolinmalar": "«Temiryo'linfratuzilma» AJ ustavi, 8-band (tekshirilgan lug'at)",
        "qisqartmalar": "Temir yo'l atamalari va qisqartmalari — tekshirilgan lug'at",
        "stansiyalar": "ESR reyestri (O'zbekiston temir yo'l stansiyalari — ESR kodlari)",
    }, "bolinmalar": [], "qisqartmalar": [], "vagon_turlari": [], "atamalar": [], "stansiyalar": []}

    # bo'linmalar jadvali: | `ПЧ-7` / `PCh-7` | Andijon temir yo'l masofasi |
    for kir, lat, nomi in re.findall(r"\|\s*`([А-ЯЁ]{2,4}-\d{1,2})`\s*/\s*`([A-Za-z]{2,5}-\d{1,2})`\s*\|\s*([^|]+?)\s*\|", md):
        harf = lat.split("-")[0].upper()
        turi, vazifa = TURLAR.get(harf, ("", ""))
        out["bolinmalar"].append({"kalit": harf + str(int(lat.split("-")[1])), "kirill": kir, "lotin": lat,
                                  "nomi": toza(nomi), "turi": turi, "vazifasi": vazifa,
                                  "tashkilot": "«Temiryo'linfratuzilma» AJ filiali"})

    # qisqartmalar: "- `ДСП` / `DSP` — **stansiya navbatchisi** (*дежурный по станции*, *station duty officer*). Izoh."
    #               "`ПЧ` = `PCh` — **temir yo'l masofasi** (ruscha: *дистанция пути*, inglizcha: *...*). Izoh."
    naqsh = re.compile(r"`([^`\n]{1,12})`\s*(?:/|=)\s*`([^`\n]{1,12})`\s*—\s*(.+?)(?=\n\s*\n|\n- |\n#|\Z)", re.S)
    korilgan = set()
    for kir, lat, matn in naqsh.findall(md):
        if re.search(r"-\d", kir) or kir in korilgan:
            continue
        korilgan.add(kir)
        matn = re.sub(r"\s+", " ", matn)
        nomi = re.search(r"\*\*(.+?)\*\*", matn)
        qavs = re.search(r"\((.+?)\)", matn)
        italik = re.findall(r"\*([^*]+?)\*", qavs.group(1)) if qavs else []
        italik = [re.sub(r"^(ruscha|inglizcha):\s*", "", i) for i in italik]
        izoh = matn[qavs.end():].strip(" .") if qavs else ""
        out["qisqartmalar"].append({
            "kirill": kir, "lotin": lat,
            "nomi": toza(nomi.group(1)) if nomi else toza(re.split(r"[(.]", matn)[0]),
            "ruscha": italik[0] if italik else "", "inglizcha": italik[1] if len(italik) > 1 else "",
            "izoh": toza(izoh)})

    # vagon turlari: | Yarim vagon | полувагон | gondola / open wagon | Vazifasi |
    bolim = md[md.find("### Vagon turlari"):md.find("## 5.")]
    for r in re.findall(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", bolim, re.M):
        if r[0] not in ("O'zbekcha", "---"):
            out["vagon_turlari"].append({"uz": toza(r[0]), "ru": r[1], "en": r[2], "vazifasi": toza(r[3])})
    bolim = md[md.find("## 6."):md.find("## 7.")]
    for r in re.findall(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", bolim, re.M):
        if r[0] not in ("O'zbekcha", "---"):
            out["atamalar"].append({"uz": r[0], "ru": r[1], "en": r[2]})

    # stansiyalar: bazadagi ESR hujjatidan
    db = sqlite3.connect(f"file:{DATA}/bilim.db?mode=ro", uri=True)
    h = db.execute("select id from hujjatlar where sarlavha like '%ESR kodlari%' limit 1").fetchone()
    if h:
        matn = "\n".join(m for (m,) in db.execute("select matn from bolaklar where hujjat_id=? order by idx", h))
        matn = matn.replace("| |", "|\n|")
        for nomi, esr, turi, bolim in re.findall(r"\|\s*([^|\n]+?)\s*\|\s*(\d{6})\s*\|\s*([^|\n]*?)\s*\|\s*([^|\n]*?)\s*\|", matn):
            out["stansiyalar"].append({"nomi": nomi, "esr": esr, "turi": turi, "bolim": bolim})
    noyob = {s["esr"]: s for s in out["stansiyalar"]}
    out["stansiyalar"] = sorted(noyob.values(), key=lambda s: s["nomi"])

    json.dump(out, open(f"{DATA}/lugat.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"lugat.json: bo'linmalar {len(out['bolinmalar'])}, qisqartmalar {len(out['qisqartmalar'])}, "
          f"vagon turlari {len(out['vagon_turlari'])}, atamalar {len(out['atamalar'])}, stansiyalar {len(out['stansiyalar'])}")
    print("qisqartmalar:", ", ".join(q["lotin"] for q in out["qisqartmalar"]))


if __name__ == "__main__":
    sys.exit(main())
