import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
npcs = json.load(open(os.path.join(BASE, "npc_table.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
n2m = idx["npc_to_maps"]
for k in sys.argv[1:]:
    v = q.get(k)
    if not v:
        print(k, "MISSING"); continue
    print(k, {kk: v.get(kk) for kk in ("name", "desc", "owner", "req_npc", "fin_npc", "map", "type")})
    for nid in (v.get("req_npc") or []) + (v.get("fin_npc") or []):
        n = npcs.get(str(nid), {})
        print("   npc", nid, n.get("Name") if isinstance(n, dict) else "", n2m.get(str(nid)))