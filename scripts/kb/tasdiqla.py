"""Aida'ga berilgan tuzatishlarni ko'rish va tasdiqlash.

  scripts/kb/run.sh tasdiqla.py               kutilayotgan tuzatishlar ro'yxati
  scripts/kb/run.sh tasdiqla.py 3 5           3- va 5-tuzatishni tasdiqlash
  scripts/kb/run.sh tasdiqla.py --hammasi     hammasini tasdiqlash
  scripts/kb/run.sh tasdiqla.py --rad 4       4-tuzatishni rad etish

Tasdiqlangani var/data/bilim/tuzatish/tasdiqlangan.csv ga yoziladi; bilim bazasiga `make bilim-qur` dan keyin
kiradi va boshqa manbalardan ustun turadi. CSV'ni qo'lda ham tahrirlash mumkin (ustunlar: savol, javob, manba, sana).
"""
import csv
import json
import os
import sys
import time

D = os.path.join(os.environ.get("AIDA_BILIM", "/data"), "tuzatish")
TAKLIF, TASDIQ = f"{D}/takliflar.jsonl", f"{D}/tasdiqlangan.csv"


def main():
    os.makedirs(D, exist_ok=True)
    rows = [json.loads(l) for l in open(TAKLIF, encoding="utf-8")] if os.path.exists(TAKLIF) else []
    kutilgan = [r for r in rows if r.get("holat") == "kutilmoqda"]
    args = sys.argv[1:]
    if not args:
        if not kutilgan:
            print("Kutilayotgan tuzatish yo'q.")
        for r in kutilgan:
            print(f"[{r['id']}] {r['vaqt']}\n  savol: {r['savol']}\n  javob: {r['javob']}\n  manba: {r.get('manba') or '-'}"
                  + (f"\n  izoh:  {r['izoh']}" if r.get("izoh") else "") + "\n")
        return 0
    rad = "--rad" in args
    tanlov = {r["id"] for r in kutilgan} if "--hammasi" in args else {int(a) for a in args if a.isdigit()}
    yangi = not os.path.exists(TASDIQ)
    n = 0
    with open(TASDIQ, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if yangi and not rad:
            w.writerow(["savol", "javob", "manba", "sana"])
        for r in rows:
            if r.get("holat") == "kutilmoqda" and r["id"] in tanlov:
                r["holat"] = "rad etildi" if rad else "tasdiqlandi"
                r["hal_qilingan"] = time.strftime("%Y-%m-%d %H:%M")
                if not rad:
                    w.writerow([r["savol"], r["javob"], r.get("manba", ""), time.strftime("%Y-%m-%d")])
                n += 1
    with open(TAKLIF, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    print(f"{n} ta tuzatish {'rad etildi' if rad else 'tasdiqlandi'}." + ("" if rad else " Bazaga qo'shish: make bilim-qur"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
