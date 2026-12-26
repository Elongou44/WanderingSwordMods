"""Audit hand-written wiki map rules against asset-derived NPC placement evidence.

Heuristic for ownership:
  - giver NPC (req_npc/fin_npc) placement: strongest (10)
  - unambiguous NPC name mentioned in chain text: strongest (10)
  - explicit map-name mention: medium (6)
Print entries where manual map has no NPC/text support but another map has strong NPC support.
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
    npcs = json.load(open(os.path.join(BASE, "npc_table.json"), encoding="utf-8"))
    idx = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
    npc_to_maps = idx["npc_to_maps"]
    mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
    all_maps = sorted(set(v for v in mapnames.values() if len(v) >= 2 and v != "客房"))

    # aliases: full map name + short form (strip suffix)
    aliases = {}
    for m in all_maps:
        aset = {m}
        for suf in ("城", "派", "门", "村", "堡", "镇", "山", "湖", "林", "谷", "岛", "殿", "寺", "宫"):
            if m.endswith(suf) and len(m) >= 3:
                aset.add(m[:-len(suf)])
        aliases[m] = aset

    name_to_maps = {}
    for nid, v in npcs.items():
        if not isinstance(v, dict):
            continue
        name = (v.get("Name") or "").strip()
        if not name:
            continue
        ms = npc_to_maps.get(str(nid)) or {}
        for m in ms:
            name_to_maps.setdefault(name, {})
            name_to_maps[name][m] = name_to_maps[name].get(m, 0) + 1

    lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
    blocks = list(re.finditer(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S))
    issues = []
    for m in blocks:
        rid = m.group(1)
        body = m.group(2)
        if 'source = "wiki"' not in body:
            continue
        name_m = re.search(r'name = "([^"]*)"', body)
        map_m = re.search(r'map = "([^"]*)"', body)
        if not map_m:
            continue
        name, mmap = name_m.group(1) if name_m else "", map_m.group(1)

        rows, todo, seen = [], [rid], set()
        while todo:
            cur = todo.pop()
            if cur in seen or cur not in q:
                continue
            seen.add(cur)
            rows.append(q[cur])
            for k, v in q.items():
                if str(v.get("owner")) == str(cur):
                    todo.append(k)
        text = " ".join((r.get("name") or "") + " " + (r.get("desc") or "") for r in rows)
        giver_ids = set()
        for r in rows:
            for nid in (r.get("req_npc") or []) + (r.get("fin_npc") or []):
                if nid and str(nid) != "0":
                    giver_ids.add(str(nid))

        npc_score, text_score, why = {}, {}, {}
        for nid in giver_ids:
            for m2, c in (npc_to_maps.get(nid) or {}).items():
                npc_score[m2] = npc_score.get(m2, 0) + 10 * c
                why.setdefault(m2, []).append(f"giver{nid}")
        for nm, ms in name_to_maps.items():
            if nm and len(nm) >= 2 and nm in text and len(ms) == 1:
                for m2, c in ms.items():
                    npc_score[m2] = npc_score.get(m2, 0) + 10
                    why.setdefault(m2, []).append(f"npc:{nm}")
        for am, vas in aliases.items():
            if any(a and a in text for a in vas):
                text_score[am] = 6
        total = {}
        for m2 in set(npc_score) | set(text_score):
            total[m2] = npc_score.get(m2, 0) + text_score.get(m2, 0)
        if mmap not in total and npc_score:
            best = sorted(npc_score.items(), key=lambda kv: -kv[1])[:2]
            if best[0][1] >= 10:
                issues.append((rid, name, mmap, best, why.get(best[0][0]), text[:100]))
    print("potential mismatches (manual map has no support, strong NPC evidence elsewhere):", len(issues))
    for rid, name, mmap, best, w, text in issues:
        print(f"[{rid}] {name}: wiki={mmap} -> asset={best} {w} | {text}")


if __name__ == "__main__":
    main()