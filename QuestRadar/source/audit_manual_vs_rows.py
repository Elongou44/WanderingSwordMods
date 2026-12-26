"""Compare manual event-rule requirements with unpacked quest-row requirements."""
import collections, json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
kids = collections.defaultdict(list)
for k, v in q.items():
    ow = int(v.get("owner") or 0)
    if ow: kids[ow].append(int(k))
def chain(rid):
    out=[]; todo=[rid]; seen=set()
    while todo:
        c=todo.pop(0)
        if c in seen: continue
        seen.add(c); out.append(c); todo += kids.get(c,[])
    return out
def reqset(rows):
    out=set()
    for rid in rows:
        v=q.get(str(rid),{})
        for r in v.get("req") or []:
            out.add((r.get("type"), int(r.get("id") or 0), float(r.get("num") or 0)))
        for r in v.get("fin_req") or []:
            out.add((r.get("type"), int(r.get("id") or 0), float(r.get("num") or 0)))
    return out

lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S)
for rid_s, b in blocks:
    rid=int(rid_s)
    src=re.search(r'source = "([^"]+)"', b)
    if not src or src.group(1) != "wiki": continue
    nm=re.search(r'name = "([^"]*)"', b)
    cs=chain(rid)
    rs=reqset(cs)
    man=set()
    # collect conditions from requires / alternates
    for m in re.finditer(r'\{t="(PreQuest|NoQuest)", id=(\d+), num=([\d.]+)\}', b):
        man.add((m.group(1), int(m.group(2)), float(m.group(3))))
    # find manual PreQuest(num=4) whose target is a root/chapter and chain rows contain a leaf PreQuest under that root
    for t,qid,num in sorted(man):
        if t!="PreQuest": continue
        row=q.get(str(qid),{})
        isroot = int(row.get("owner") or 0)==0 and kids.get(qid)
        if not isroot: continue
        # descendants of qid
        desc=set(chain(qid))
        # direct chain reqs referencing a descendant leaf with PreQuest num=4
        leaf_pre=[(r[1], q.get(str(r[1]),{}).get("name"), r[2]) for r in rs if r[0]=="PreQuest" and r[1] in desc and r[1]!=qid and r[2]>=4]
        if leaf_pre:
            print(f"[{rid}] {nm.group(1) if nm else ''}: manual PreQuest {qid}({row.get('name')})#4; chain has leaf PreQuest {leaf_pre[:3]}")