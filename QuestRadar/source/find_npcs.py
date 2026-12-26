import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
npcs = json.load(open(os.path.join(BASE, "npc_table.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
n2m = idx["npc_to_maps"]
for kw in sys.argv[1:]:
    print("=" * 10, kw)
    for nid, v in npcs.items():
        if not isinstance(v, dict): continue
        nm = (v.get("Name") or "")
        if kw in nm:
            print(nid, nm, n2m.get(str(nid)), {k: v.get(k) for k in ("Map", "MapName", "Location") if k in v})