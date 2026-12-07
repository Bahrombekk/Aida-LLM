"""Bilim bazasi indeksini quradi: bo'laklar vektorlari (vektorlar.f16) va so'z indeksi (FTS5).

  scripts/kb/run.sh indeks.py

bilim.new.db (yukla.py natijasi) dan o'qiydi. Vektorlar lokal embedding xizmatidan olinadi
(deploy/models/embedding.sh qwen4b, :8002). Oldingi indeksda bor bo'laklar qayta hisoblanmaydi
(matn xeshi bo'yicha olinadi), uzilib qolsa — qayta ishga tushirilganda davom etadi.
Oxirida fayllar almashtiriladi: bilim.new.db -> bilim.db, vektorlar.new.f16 -> vektorlar.f16.
"""
import json
import os
import sqlite3
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "apps", "bilim"))
from qidiruv import fts_matn  # noqa: E402

DATA = os.environ.get("AIDA_BILIM", "/data")
URL = os.environ.get("AIDA_EMBED_URL", "http://127.0.0.1:8002/v1/embeddings")
MODEL = os.environ.get("AIDA_EMBED_MODEL", "qwen3-emb-4b")
TOPLAM = int(os.environ.get("AIDA_EMBED_BATCH", "32"))
PARALLEL = int(os.environ.get("AIDA_EMBED_PARALLEL", "4"))
ENG_UZUN = 6000     # belgi; model 2048 token qabul qiladi
# Harorat nazorati: to'liq yuklamada plata 94 °C gacha qizigan (2026-12-07). Eng issiq datchik shu chegaradan
# oshsa, vektorlash to'xtab, 6 °C sovishini kutadi. 0 — nazoratsiz.
HARORAT_CHEGARA = int(os.environ.get("AIDA_HARORAT_CHEGARA", "78"))


def harorat() -> int:
    eng = 0
    for z in os.listdir("/sys/class/thermal") if os.path.isdir("/sys/class/thermal") else []:
        try:
            eng = max(eng, int(open(f"/sys/class/thermal/{z}/temp").read()) // 1000)
        except (OSError, ValueError):
            pass
    return eng


def sovishini_kut():
    if HARORAT_CHEGARA and harorat() >= HARORAT_CHEGARA:
        while harorat() > HARORAT_CHEGARA - 6:
            time.sleep(3)


def vektorla(matnlar: list) -> np.ndarray:
    sovishini_kut()
    body = json.dumps({"model": MODEL, "input": [m[:ENG_UZUN] for m in matnlar]}).encode()
    for urinish in range(5):
        try:
            req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
            data = json.load(urllib.request.urlopen(req, timeout=300))["data"]
            v = np.asarray([d["embedding"] for d in sorted(data, key=lambda d: d["index"])], dtype=np.float32)
            return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
        except Exception as e:
            if urinish == 4:
                raise
            print(f"  qayta urinish ({type(e).__name__}: {str(e)[:80]})", flush=True)
            time.sleep(5 * (urinish + 1))


def main():
    yangi_db, eski_db = f"{DATA}/bilim.new.db", f"{DATA}/bilim.db"
    if not os.path.exists(yangi_db):
        print("bilim.new.db yo'q — avval yukla.py ni ishga tushiring"); return 1
    db = sqlite3.connect(yangi_db)
    qatorlar = db.execute("select id, md5, matn from bolaklar where takror=0 order by hujjat_id, idx").fetchall()
    n = len(qatorlar)
    d = vektorla(["sinov"]).shape[1]
    print(f"Bo'laklar: {n}, vektor o'lchami: {d}, model: {MODEL}", flush=True)

    yangi_vek = f"{DATA}/vektorlar.new.f16"
    holat_f = f"{DATA}/vektorlar.new.json"
    imzo = f"{n}:{d}:{MODEL}:{qatorlar[0][1]}:{qatorlar[-1][1]}"
    holat = json.load(open(holat_f)) if os.path.exists(holat_f) and os.path.exists(yangi_vek) else {}
    davom = holat.get("imzo") == imzo
    vek = np.memmap(yangi_vek, dtype=np.float16, mode="r+" if davom else "w+", shape=(n, d))
    tayyor = np.zeros(n, dtype=bool)
    if davom:
        tayyor[: holat.get("tayyor", 0)] = True
        print(f"Uzilgan joydan davom: {holat.get('tayyor', 0)} bo'lak tayyor", flush=True)

    # oldingi indeksdan bir xil matnli bo'laklarni olish
    if os.path.exists(eski_db) and os.path.exists(f"{DATA}/vektorlar.f16"):
        eski = sqlite3.connect(f"file:{eski_db}?mode=ro", uri=True)
        em = dict(eski.execute("select kalit, qiymat from meta").fetchall())
        if em.get("model") == MODEL and int(em.get("olcham", 0)) == d:
            eski_vek = np.memmap(f"{DATA}/vektorlar.f16", dtype=np.float16, mode="r", shape=(int(em["vektor_soni"]), d))
            eski_map = dict(eski.execute("select md5, vrow from bolaklar where vrow is not null").fetchall())
            olindi = 0
            for i, (_, h, _) in enumerate(qatorlar):
                if not tayyor[i] and h in eski_map:
                    vek[i] = eski_vek[eski_map[h]]; tayyor[i] = True; olindi += 1
            print(f"Oldingi indeksdan olindi: {olindi}", flush=True)
        eski.close()

    kerak = np.flatnonzero(~tayyor)
    print(f"Vektorlash kerak: {len(kerak)}", flush=True)
    boshi, qilindi = time.monotonic(), 0
    toplamlar = [kerak[i:i + TOPLAM] for i in range(0, len(kerak), TOPLAM)]
    with ThreadPoolExecutor(PARALLEL) as pool:
        for nomer, (idx, v) in enumerate(zip(toplamlar, pool.map(lambda ix: vektorla([qatorlar[i][2] for i in ix]), toplamlar))):
            vek[idx] = v.astype(np.float16)
            qilindi += len(idx)
            if nomer % 50 == 49 or nomer == len(toplamlar) - 1:
                vek.flush()
                # ketma-ket tayyor bo'lgan qism (uzilsa shu yerdan davom etadi)
                json.dump({"imzo": imzo, "tayyor": int(idx[-1]) + 1 if len(kerak) == n else 0}, open(holat_f, "w"))
                o = time.monotonic() - boshi
                print(f"  {qilindi}/{len(kerak)}  {qilindi / o:.0f} bo'lak/s  qoldi ~{(len(kerak) - qilindi) / max(qilindi / o, 1e-9) / 60:.1f} daq"
                      f"  harorat {harorat()} °C", flush=True)
    vek.flush()
    del vek

    print("So'z indeksi (FTS5)...", flush=True)
    db.execute("update bolaklar set vrow=null")
    db.executemany("update bolaklar set vrow=? where id=?", [(i, r[0]) for i, r in enumerate(qatorlar)])
    db.execute("drop table if exists fts")
    db.execute("create virtual table fts using fts5(matn, tokenize='unicode61')")
    db.executemany("insert into fts (rowid, matn) values (?,?)", [(r[0], fts_matn(r[2])) for r in qatorlar])
    for k, q in (("vektor_soni", n), ("olcham", d), ("model", MODEL), ("qurilgan", time.strftime("%Y-%m-%d %H:%M"))):
        db.execute("insert into meta values (?,?) on conflict(kalit) do update set qiymat=excluded.qiymat", (k, str(q)))
    db.commit()
    db.execute("insert into fts(fts) values ('optimize')")
    db.commit()
    db.execute("vacuum")
    db.close()

    for eski in (eski_db, f"{DATA}/vektorlar.f16"):
        if os.path.exists(eski):
            os.replace(eski, eski + ".oldingi")
    os.replace(yangi_db, eski_db)
    os.replace(yangi_vek, f"{DATA}/vektorlar.f16")
    if os.path.exists(holat_f):
        os.remove(holat_f)
    print(f"Tayyor: bilim.db ({os.path.getsize(eski_db) >> 20} MB), vektorlar.f16 ({os.path.getsize(DATA + '/vektorlar.f16') >> 20} MB). "
          f"Xizmatni qayta ishga tushiring: make bilim-restart", flush=True)


if __name__ == "__main__":
    sys.exit(main())
