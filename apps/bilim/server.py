"""Aida bilim bazasi xizmati (temir yo'l), port 8098 — faqat lokal.

  GET /qidir?savol=...&soni=5&toifa=&qoshni=1   gibrid qidiruv (qidiruv.py)
  GET /toifalar                                  toifalar va hujjatlar soni
  GET /hujjatlar?toifa=...                       hujjatlar ro'yxati
  GET /health

Baza faqat o'qish uchun ochiladi. Indeks qayta qurilgach xizmatni qayta ishga tushiring (make bilim-restart).
"""
import os
import time
from collections import Counter

from fastapi import FastAPI

from qidiruv import Baza

PAPKA = os.environ.get("AIDA_BILIM", "/data")
app = FastAPI(title="Aida bilim bazasi")
BAZA = Baza(PAPKA)


@app.get("/health")
def health():
    return {"holat": "ok", "bolaklar": BAZA.n, "hujjatlar": sum(1 for h in BAZA.hujjat.values() if h["faol"]),
            "model": BAZA.embed_model, "qurilgan": BAZA.meta.get("qurilgan", "")}


@app.get("/qidir")
def qidir(savol: str, soni: int = 5, toifa: str = "", qoshni: int = 1, ishonch: str = ""):
    boshi = time.monotonic()
    natija = BAZA.qidir(savol, soni=max(1, min(soni, 12)), toifa=toifa, qoshni=max(0, min(qoshni, 3)), ishonch=ishonch)
    natija["vaqt_s"] = round(time.monotonic() - boshi, 3)
    return natija


@app.get("/toifalar")
def toifalar():
    sanoq = Counter(h["toifa"] for h in BAZA.hujjat.values() if h["faol"])
    return [{"toifa": t, "hujjatlar": n} for t, n in sorted(sanoq.items())]


@app.get("/hujjatlar")
def hujjatlar(toifa: str = ""):
    return [{"id": i, **{k: h[k] for k in ("sarlavha", "toifa", "ishonch", "hudud", "til")}}
            for i, h in sorted(BAZA.hujjat.items()) if h["faol"] and (not toifa or h["toifa"] == toifa)]
