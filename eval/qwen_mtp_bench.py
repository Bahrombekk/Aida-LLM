"""Qwen (Sarob Pro) tezligi: har xil matn turida tok/s va MTP taxminlarining qabul qilinishi."""
import json, time, urllib.request
URL = "http://127.0.0.1:8001"
QS = [("o'zbekcha", "Kichik do'kon uchun oylik foyda-zarar hisobotini Excelda qanday tuzish kerak? Ustunlar va formulalarni batafsil ayt."),
      ("o'zbekcha2", "O'zbekistonda kichik biznes ochish bosqichlarini tartib bilan, har birini 2-3 jumlada tushuntir."),
      ("inglizcha", "Explain how a relational database index works and when it hurts performance. Be detailed."),
      ("kod", "Write a Python script that reads an Excel file with pandas, groups sales by month and saves a bar chart. Include comments.")]
def metrics():
    m = {}
    for l in urllib.request.urlopen(URL + "/metrics", timeout=10).read().decode().splitlines():
        for k in ("num_drafts_total", "num_draft_tokens_total", "num_accepted_tokens_total"):
            if l.startswith("vllm:spec_decode_" + k + "{"): m[k] = float(l.split()[-1])
    return m
def run(q):
    body = {"model": "qwen3.8-27b", "messages": [{"role": "user", "content": q}], "max_tokens": 600, "temperature": 0.3, "seed": 7,
            "stream": True, "stream_options": {"include_usage": True}}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time(); first = None; usage = None
    with urllib.request.urlopen(req, timeout=600) as r:
        for line in r:
            line = line.decode().strip()
            if not line.startswith("data: ") or line.endswith("[DONE]"): continue
            d = json.loads(line[6:]); usage = d.get("usage") or usage
            for ch in d.get("choices", []):
                dl = ch.get("delta", {})
                if first is None and (dl.get("content") or dl.get("reasoning_content") or dl.get("reasoning")): first = time.time()
    return usage["completion_tokens"], time.time() - first
run("salom")  # isitish
tot_n = tot_t = 0
for name, q in QS:
    a = metrics(); n, t = run(q); b = metrics()
    dr = b["num_drafts_total"] - a["num_drafts_total"]; acc = b["num_accepted_tokens_total"] - a["num_accepted_tokens_total"]; dt = b["num_draft_tokens_total"] - a["num_draft_tokens_total"]
    print(f"{name:11s} tok/s={n/t:5.1f}  qadamiga qabul={acc/dr if dr else 0:4.2f}  taxminlar qabul qilindi={100*acc/dt if dt else 0:4.1f}%")
    tot_n += n; tot_t += t
print(f"{'O`RTACHA':11s} tok/s={tot_n/tot_t:5.1f}")
