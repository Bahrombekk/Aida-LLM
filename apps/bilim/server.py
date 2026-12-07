"""Aida bilim bazasi xizmati (temir yo'l), port 8098 — faqat lokal.

  GET  /qidir?savol=...&soni=5&toifa=&qoshni=1   gibrid qidiruv (qidiruv.py)
  GET  /kod?matn=...                             kod, raqam yoki nomni izohlash (kod.py): ПЧ-7, ESR, vagon raqami
  POST /tuzatish {savol, javob, manba, izoh}     foydalanuvchi tuzatishini saqlash (tasdiqlashni kutadi)
  GET  /toifalar | /hujjatlar?toifa= | /health

Baza faqat o'qish uchun ochiladi. Indeks qayta qurilgach xizmatni qayta ishga tushiring (make bilim-restart).
"""
import json
import os
import threading
import time
from collections import Counter

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from kod import Lugat
from qidiruv import Baza

PAPKA = os.environ.get("AIDA_BILIM", "/data")
TUZATISH = os.environ.get("AIDA_TUZATISH", "/tuzatish")
app = FastAPI(title="Aida bilim bazasi")
BAZA = Baza(PAPKA)
LUGAT = Lugat(f"{PAPKA}/lugat.json")
_qulf = threading.Lock()


@app.get("/health")
def health():
    return {"holat": "ok", "bolaklar": BAZA.n, "hujjatlar": sum(1 for h in BAZA.hujjat.values() if h["faol"]),
            "model": BAZA.embed_model, "qurilgan": BAZA.meta.get("qurilgan", ""),
            "lugat": {"bolinmalar": len(LUGAT.bolinma), "stansiyalar": len(LUGAT.stansiya)}}


@app.get("/qidir")
def qidir(savol: str, soni: int = 5, toifa: str = "", qoshni: int = 1, ishonch: str = ""):
    boshi = time.monotonic()
    natija = BAZA.qidir(savol, soni=max(1, min(soni, 12)), toifa=toifa, qoshni=max(0, min(qoshni, 3)), ishonch=ishonch)
    natija["vaqt_s"] = round(time.monotonic() - boshi, 3)
    return natija


@app.get("/kod")
def kod(matn: str):
    return {"natijalar": LUGAT.izohla(matn[:500])}


class Tuzatish(BaseModel):
    savol: str = Field(min_length=3, max_length=1000)
    javob: str = Field(min_length=2, max_length=4000)
    manba: str = Field("", max_length=500)
    izoh: str = Field("", max_length=1000)


@app.post("/tuzatish")
def tuzatish(t: Tuzatish):
    os.makedirs(TUZATISH, exist_ok=True)
    yol = f"{TUZATISH}/takliflar.jsonl"
    with _qulf:
        n = sum(1 for _ in open(yol, encoding="utf-8")) if os.path.exists(yol) else 0
        yozuv = {"id": n + 1, "vaqt": time.strftime("%Y-%m-%d %H:%M"), "holat": "kutilmoqda", **t.model_dump()}
        try:
            with open(yol, "a", encoding="utf-8") as f:
                f.write(json.dumps(yozuv, ensure_ascii=False) + "\n")
        except OSError as e:
            raise HTTPException(500, f"saqlab bo'lmadi: {e}")
    return {"saqlandi": True, "id": yozuv["id"], "holat": "egasi tasdiqlashini kutadi"}


@app.get("/toifalar")
def toifalar():
    sanoq = Counter(h["toifa"] for h in BAZA.hujjat.values() if h["faol"])
    return [{"toifa": t, "hujjatlar": n} for t, n in sorted(sanoq.items())]


@app.get("/hujjatlar")
def hujjatlar(toifa: str = ""):
    return [{"id": i, **{k: h[k] for k in ("sarlavha", "toifa", "ishonch", "hudud", "til")}}
            for i, h in sorted(BAZA.hujjat.items()) if h["faol"] and (not toifa or h["toifa"] == toifa)]
