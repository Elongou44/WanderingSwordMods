import json, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(BASE, "quest_asset_index.json"), encoding="utf-8"))
npcs = json.load(open(os.path.join(BASE, "npc_table.json"), encoding="utf-8"))
midx = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
n2m = midx["npc_to_maps"]
for kw in sys.argv[1:]:
    print("=" * 10, kw)
    for k, v in q.items():
        if kw in (v.get("name") or ""):
            e = idx.get(k, {})
            ev = {}
            for nid in (v.get("req_npc") or []) + (v.get("fin_npc") or []):
                nm = npcs.get(str(nid), {})
                print("   npc", nid, nm.get("Name") if isinstance(nm, dict) else "", n2m.get(str(nid)))
            print(k, "owner", v.get("owner"), v.get("name"), "| lvs:", e.get("lvs"), "| maps:", e.get("maps"), "| folder:", e.get("folder_maps"), "| desc:", v.get("desc"))