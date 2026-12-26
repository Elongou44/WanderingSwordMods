"""Audit event_rules maps using exact LV refs from Quest_<step>.uasset (fallback folder maps)."""
import collections, json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(BASE, "quest_asset_index.json"), encoding="utf-8"))
kids = collections.defaultdict(list)
for k, v in q.items():
    if int(v.get("owner") or 0):
        kids[int(v["owner"])].append(int(k))

def chain(root):
    todo=[root]; seen=set(); out=[]
    while todo:
        c=todo.pop(0)
        if c in seen: continue
        seen.add(c); out.append(c); todo += kids.get(c, [])
    return out

lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S)
issues=[]; ok=0; no_ev=0; folder_only=0
for rid_s, body in blocks:
    rid=int(rid_s)
    mp=re.search(r'map = "([^"]+)"', body)
    if not mp: continue
    mmap=mp.group(1)
    src=re.search(r'source = "([^"]+)"', body)
    nm=re.search(r'name = "([^"]*)"', body)
    cs=chain(rid)
    ex_maps=set(); f_maps=set(); detail=[]
    for c in cs:
        e=idx.get(str(c))
        if not e: continue
        m=set(e.get("maps") or {})
        f=set(e.get("folder_maps") or {})
        if m:
            ex_maps |= m
            detail.append((c, sorted(m), sorted(f)))
        else:
            f_maps |= f
    allmaps = ex_maps or f_maps
    if not allmaps:
        no_ev += 1; continue
    if not ex_maps: folder_only += 1
    if mmap in allmaps:
        ok += 1
    else:
        issues.append((rid, nm.group(1) if nm else "", mmap, src.group(1) if src else "?", sorted(ex_maps), sorted(f_maps), detail))

print("checked:", len(blocks), "ok:", ok, "no-evidence:", no_ev, "folder-only:", folder_only, "mismatch:", len(issues))
for rid,name,mmap,src,ex,fm,detail in issues:
    print(f"[{rid}] {name} rule={mmap} src={src} explicit={ex} folder={fm}")
    for d in detail[:6]:
        print("    step", d)