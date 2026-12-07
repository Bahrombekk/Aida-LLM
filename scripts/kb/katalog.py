"""Bilim bazasi katalogi: hujjatlar ro'yxatini ko'rish va qo'lda tuzatish uchun CSV.

  scripts/kb/run.sh katalog.py            -> var/data/bilim/katalog.csv (Excel'da ochiladi)

Tuzatish: katalog.csv dan kerakli qatorlarni tuzatishlar.csv ga ko'chiring (kalit ustuni shart) va
toifa / ishonch / hudud / sarlavha / faol (0 — bazadan chiqarish) ustunlarini o'zgartiring. So'ng:
  make bilim-qur      (yukla.py + indeks.py; o'zgarmagan bo'laklar qayta vektorlanmaydi)
"""
import csv
import os
import sqlite3

DATA = os.environ.get("AIDA_BILIM", "/data")
db_yol = f"{DATA}/bilim.db" if os.path.exists(f"{DATA}/bilim.db") else f"{DATA}/bilim.new.db"
db = sqlite3.connect(f"file:{db_yol}?mode=ro", uri=True)
ustunlar = ["kalit", "sarlavha", "toifa", "ishonch", "hudud", "faol", "til", "tur", "bolak_soni", "indeksda",
            "asl_toifa", "asl_sarlavha", "manba", "qoshilgan"]
qatorlar = db.execute(
    "select h.kalit, h.sarlavha, h.toifa, h.ishonch, h.hudud, h.faol, h.til, h.tur, h.bolak_soni, "
    "(select count(*) from bolaklar b where b.hujjat_id=h.id and b.takror=0), h.asl_toifa, h.asl_sarlavha, h.manba, h.qoshilgan "
    "from hujjatlar h order by h.toifa, h.ishonch, h.sarlavha").fetchall()
with open(f"{DATA}/katalog.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(ustunlar)
    w.writerows([[("" if v is None else str(v).replace("\n", " ")) for v in r] for r in qatorlar])
print(f"katalog.csv: {len(qatorlar)} hujjat ({db_yol})")
