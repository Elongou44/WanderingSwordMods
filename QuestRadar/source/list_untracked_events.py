import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_event_rules as B
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
byid = {int(k): v for k, v in q.items()}
talk_roots = set(int(x) for x in json.load(open(os.path.join(BASE, "talk_roots.json"), encoding="utf-8")))
roots = {k: v for k, v in byid.items() if v.get("owner") == 0 and B.is_task_root(v)}
event_roots = {k: v for k, v in roots.items() if k not in talk_roots}
report = B.build()
rule_ids = {r["id"] for r in report["rules"]}
untracked = sorted(set(event_roots) - rule_ids)
idx = json.load(open(os.path.join(BASE, "quest_asset_index.json"), encoding="utf-8"))
print("untracked event roots:", len(untracked))
for rid in untracked:
    r = byid[rid]
    e = idx.get(str(rid), {})
    print(f"[{rid}] {r.get('name')} | lvs={e.get('lvs')} maps={e.get('maps')} folder={e.get('folder_maps')} | desc={r.get('desc')}")
    kids = [k for k, v in byid.items() if v.get("owner") == rid]
    for k in kids[:4]:
        c = byid[k]
        ce = idx.get(str(k), {})
        if c.get("name") or c.get("desc") or ce.get("maps"):
            print("    child", k, c.get("name"), "| lvs=", ce.get("lvs"), "maps=", ce.get("maps"), "folder=", ce.get("folder_maps"), "| desc=", (c.get("desc") or "")[:60])