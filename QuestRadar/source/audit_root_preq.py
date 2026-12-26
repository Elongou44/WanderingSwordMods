import json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
kids = {}
for k, v in q.items():
    ow = int(v.get("owner") or 0)
    if ow: kids.setdefault(ow, []).append(int(k))
lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S)
for rid, b in blocks:
    nm = re.search(r'name = "([^"]*)"', b)
    for m in re.finditer(r'\{t="(PreQuest|NoQuest)", id=(\d+), num=([\d.]+)\}', b):
        t, qid, num = m.group(1), int(m.group(2)), float(m.group(3))
        row = q.get(str(qid), {})
        qn = row.get("name") or ""
        ow = int(row.get("owner") or 0)
        # root-level or main-story referenced
        if (qid in kids and ow == 0) and ("主线" in qn or qid >= 5000):
            print(f"rule[{rid}] {nm.group(1) if nm else ''}: {t} {qid} ({qn}) num={num:g} children={len(kids[qid])}")