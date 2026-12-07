"""Aida'ni haqiqiy agent tsiklida sinaydi: tizim prompti + temir yo'l asboblari, Gemma (:8000).

  scripts/kb/run.sh agent_sinov.py              savollar ro'yxati bo'yicha
  scripts/kb/run.sh agent_sinov.py "savol"      bitta savol

Ko'rsatadi: qaysi asbob qanday chaqirildi va yakuniy javob. Uslubni odam baholaydi; avtomatik tekshiruv faqat
asbob chaqirilganini va "bot iboralari" yo'qligini ko'radi. Tuzatish asbobi sinovda saqlamaydi (quruq rejim).
"""
import datetime
import json
import os
import sys
import time
import types
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
LLM = os.environ.get("AIDA_URL", "http://127.0.0.1:8000/v1/chat/completions")
MODEL = os.environ.get("AIDA_MODEL", "gemma-4-26b")

mod = types.ModuleType("bilim")
exec(open(f"{ROOT}/apps/webui/tools/bilim.py", encoding="utf-8").read(), mod.__dict__)
T = mod.Tools()
QURUQ = []


def tuzatish_quruq(savol, togri_javob, manba="", izoh=""):
    QURUQ.append({"savol": savol, "javob": togri_javob, "manba": manba})
    return json.dumps({"saqlandi": True, "id": 0, "holat": "egasi tasdiqlashini kutadi (sinov: saqlanmadi)"})


FUNKS = {"temir_yol_bilimi": T.temir_yol_bilimi, "kod_izohla": T.kod_izohla, "tuzatish_taklif": tuzatish_quruq}
TOOLS = [
    {"type": "function", "function": {"name": "temir_yol_bilimi", "description": T.temir_yol_bilimi.__doc__.split(":param")[0].strip(),
     "parameters": {"type": "object", "properties": {"savol": {"type": "string"}, "toifa": {"type": "string"}}, "required": ["savol"]}}},
    {"type": "function", "function": {"name": "kod_izohla", "description": T.kod_izohla.__doc__.split(":param")[0].strip(),
     "parameters": {"type": "object", "properties": {"matn": {"type": "string"}}, "required": ["matn"]}}},
    {"type": "function", "function": {"name": "tuzatish_taklif", "description": T.tuzatish_taklif.__doc__.split(":param")[0].strip(),
     "parameters": {"type": "object", "properties": {"savol": {"type": "string"}, "togri_javob": {"type": "string"},
                    "manba": {"type": "string"}, "izoh": {"type": "string"}}, "required": ["savol", "togri_javob"]}}},
    {"type": "function", "function": {"name": "internetdan_qidirish", "description": "Internetdan qidiradi (joriy ma'lumot uchun).",
     "parameters": {"type": "object", "properties": {"sorov": {"type": "string"}}, "required": ["sorov"]}}},
]
FUNKS["internetdan_qidirish"] = lambda sorov: json.dumps({"natija": "(sinov: internet o'chirilgan)"})


def execute_code(code: str) -> str:
    """Kodni Jupyter konteynerida bajaradi (Open WebUI'dagi kod bajarish o'rniga). Faqat hostda ishlaydi (docker kerak)."""
    import subprocess, uuid
    ws = os.environ.get("AIDA_WORKSPACE", os.path.expanduser("~/aida/data/workspace"))
    nom = f"_sinov_{uuid.uuid4().hex[:8]}.py"
    open(f"{ws}/{nom}", "w", encoding="utf-8").write(code)
    try:
        p = subprocess.run(["docker", "exec", "-w", "/workspace", "aida-jupyter", "python3", f"/workspace/{nom}"],
                           capture_output=True, text=True, timeout=180)
        return (p.stdout + ("\nXATO: " + p.stderr[-1500:] if p.returncode else ""))[-4000:] or "(chiqish yo'q)"
    finally:
        os.remove(f"{ws}/{nom}")


def excel_korish(fayl_nomi):
    yol = os.path.join(os.path.expanduser("~/aida/data/workspace/fayllar/.korish"), os.path.basename(fayl_nomi) + ".html")
    return json.dumps({"natija": f"{fayl_nomi} chatda ko'rsatildi" if os.path.exists(yol) else f"{fayl_nomi} uchun ko'rinish topilmadi"},
                      ensure_ascii=False)


if os.path.exists("/var/run/docker.sock") and not os.path.exists("/.dockerenv"):
    FUNKS["excel_korish"] = lambda fayl_nomi: excel_korish(fayl_nomi)
    TOOLS.append({"type": "function", "function": {"name": "excel_korish",
                  "description": "Excel faylini chat ichida jadval ko'rinishida ochadi. Har o'zgarishdan keyin chaqir.",
                  "parameters": {"type": "object", "properties": {"fayl_nomi": {"type": "string"}}, "required": ["fayl_nomi"]}}})
    FUNKS["execute_code"] = lambda code: execute_code(code)
    TOOLS.append({"type": "function", "function": {"name": "execute_code",
                  "description": "Python kodini Jupyter'da bajaradi (pandas, matplotlib, aida_grafik). Natija: stdout.",
                  "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]}}})

SAVOLLAR = [
    ["PCh-7 nima va qayerda joylashgan?"],
    ["Yarim vagon nima?"],
    ["44499408 raqamli vagon qanaqa vagon?"],
    ["ДСП bilan ДНЦ ning farqi nima?"],
    ["Temir yo'l kesishmasida avtomobil haydovchisi nimalarga rioya qilishi kerak?"],
    ["Tizimdan shunday ma'lumot keldi: {\"vagon\": \"62145784\", \"stansiya\": \"730002\", \"masofa\": \"ПЧ-10\"}. Buni tushuntirib ber."],
    ["Elektr ta'minoti masofasi ECh-6 qayerda?"],
    ["PCh-7 qayerda?", "Yo'q, bu xato. Yangi buyruq bo'yicha PCh-7 Namangan temir yo'l masofasi bo'lgan, 2026-yil 15-noyabrdagi 512-son buyruq."],
]
BOT = ("albatta", "ajoyib savol", "umid qilaman", "yordam bera olsam", "savolingiz uchun rahmat")


def soro(msgs):
    body = {"model": MODEL, "messages": msgs, "tools": TOOLS, "temperature": 0.3, "max_tokens": 1500}
    if os.environ.get("AIDA_THINK", "1") == "1":   # Open WebUI'dagi "aida" modeli kabi: o'ylash yoqiq
        body["chat_template_kwargs"] = {"enable_thinking": True}
        body["max_tokens"] = 4000
        if os.environ.get("BUDGET"):  # Open WebUI filtridagi o'ylash chegarasini taqlid qilish
            body["thinking_token_budget"] = int(os.environ["BUDGET"])
            body["max_tokens"] = int(os.environ["BUDGET"]) + 2048
    req = urllib.request.Request(LLM, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["choices"][0]["message"]


def main():
    prompt = open(f"{ROOT}/apps/webui/prompts/aida.md", encoding="utf-8").read() \
        .replace("{{CURRENT_DATE}}", str(datetime.date.today())).replace("{{CURRENT_WEEKDAY}}", datetime.date.today().strftime("%A"))
    toplam = [[sys.argv[1]]] if len(sys.argv) > 1 else SAVOLLAR
    for navbat in toplam:
        msgs = [{"role": "system", "content": prompt}]
        for savol in navbat:
            msgs.append({"role": "user", "content": savol})
            boshi, chaqiruv = time.monotonic(), []
            for _ in range(int(os.environ.get('QADAM', 8))):
                m = soro(msgs)
                tc = m.get("tool_calls") or []
                msgs.append({k: v for k, v in m.items() if k in ("role", "content", "tool_calls") and v is not None})
                if not tc:
                    break
                for t in tc:
                    nom, args = t["function"]["name"], json.loads(t["function"]["arguments"] or "{}")
                    chaqiruv.append(f"{nom}({', '.join(f'{k}={v!r}'[:70] for k, v in args.items())})")
                    natija = FUNKS.get(nom, lambda **k: '{"xato": "asbob yo\'q"}')(**args)
                    msgs.append({"role": "tool", "tool_call_id": t["id"], "content": natija})
            javob = (m.get("content") or "").strip()
            bot = [b for b in BOT if b in javob.casefold()]
            print("=" * 100)
            print(f"SAVOL: {savol}   ({time.monotonic() - boshi:.1f}s)")
            print("ASBOB: " + ("; ".join(chaqiruv) if chaqiruv else "— (asbob chaqirilmadi)"))
            if bot:
                print("BOT IBORALARI: " + ", ".join(bot))
            print(javob)
    if QURUQ:
        print("=" * 100 + "\nSaqlanishi kerak bo'lgan tuzatish (sinov):", json.dumps(QURUQ, ensure_ascii=False))


if __name__ == "__main__":
    main()
