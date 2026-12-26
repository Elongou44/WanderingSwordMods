import json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
roots = [11431, 11427, 11441, 11447, 13404, 13200, 13500, 18000, 11685, 18050, 11695, 11655, 11700]
def fmt(reqs):
    return [(r.get("type"), r.get("id"), r.get("num")) for r in (reqs or [])]
for rid in roots:
    print("=" * 12, rid)
    r = q.get(str(rid), {})
    print("root", r.get("name"), "req", fmt(r.get("req")))
    kids = [(k, v) for k, v in q.items() if int(v.get("owner") or 0) == rid]
    for k, v in sorted(kids, key=lambda kv: int(kv[0])):
        if v.get("req_npc") or v.get("fin_npc") or v.get("req"):
            print(" child", k, v.get("name"), "npc", v.get("req_npc"), "fin", v.get("fin_npc"), "req", fmt(v.get("req")), "fin_req", fmt(v.get("fin_req")), "desc", (v.get("desc") or "")[:50])