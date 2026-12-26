"""List rules lacking Quest asset evidence, then score them by NPC placement."""
import collections, json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
manifest = json.load(open(os.path.join(BASE, "quest_assets_manifest.json"), encoding="utf-8"))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
npcs = json.load(open(os.path.join(BASE, "npc_table.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
n2m = idx["npc_to_maps"]
paths = open(os.path.join(BASE, "..", "_chest", "paklist.txt"), encoding="utf-8").read().splitlines()
folder_names = collections.defaultdict(set)
for p in paths:
    m = re.match(r"Wandering_Sword/Content/JH/Maps/(.+?)/([^/]+)\.umap$", p)
    if m and m.group(2) in mapnames:
        folder_names[m.group(1)].add(mapnames[m.group(2)])
step_maps = {}
for sid, v in manifest.items():
    names = set()
    for f in v.get("folders", []): names |= folder_names.get(f, set())
    if names: step_maps[int(sid)] = names
kids = collections.defaultdict(list)
for k, v in q.items():
    if int(v.get("owner") or 0): kids[int(v["owner"])].append(int(k))
def chain(root):
    todo=[root]; seen=set(); out=[]
    while todo:
        c=todo.pop(0)
        if c in seen: continue
        seen.add(c); out.append(c); todo += kids.get(c, [])
    return out
lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S)
for rid_s, body in blocks:
    rid=int(rid_s)
    mp=re.search(r'map = "([^"]+)"', body)
    if not mp: continue
    mmap=mp.group(1)
    cs=chain(rid)
    maps=set()
    for c in cs: maps |= step_maps.get(c,set())
    if maps: continue
    src=re.search(r'source = "([^"]+)"', body)
    nm=re.search(r'name = "([^"]*)"', body)
    ev=set()
    for c in cs:
        r=q.get(str(c),{})
        for nid in (r.get("req_npc") or [])+(r.get("fin_npc") or []):
            if str(nid)!="0": ev.add(str(nid))
    evm={}
    for nid in ev:
        for m,c in (n2m.get(nid) or {}).items(): evm[m]=evm.get(m,0)+c
    v=q.get(str(rid),{})
    print(f"[{rid}] {nm.group(1) if nm else ''} rule={mmap} src={src.group(1) if src else '?'} npc={evm} desc={(v.get('desc') or '').replace(chr(10),' ')[:60]}")