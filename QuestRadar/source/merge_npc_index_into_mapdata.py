"""Refresh mapdata.lua NPC/quest map tables from unpacked game data.

Sources:
  map_npc_index.json   : actual BP_SceneNPC actor placement (built by build_map_index.py)
  npc2map.json         : legacy manual/inferred NPC->map candidates (kept as extra hints)
  quest_asset_maps.lua : exact map folders of Quest_<step> blueprint assets

Tables rewritten:
  npcPlaced : only maps where an NPC is actually placed as a scene actor
  npcMaps   : npc2map candidates + actual placement (union, deduped)
  questMaps : existing table overlaid with exact quest_asset_maps entries
Other tables (maps, npcNames, aliases, mapPos) are preserved.
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))


def lua_list(vals):
    return "{" + ",".join('"%s"' % v for v in sorted(vals)) + "}"


def replace_block(text, key, lines):
    block = "\n  %s = {\n%s\n  }," % (key, "\n".join(lines))
    pat = re.compile(r"\n  " + key + r" = \{.*?\n  \},", re.S)
    if pat.search(text):
        return pat.sub(lambda _m: block, text, count=1)
    # insert before the final closing table brace
    idx = text.rstrip().rfind("}")
    return text[:idx] + block.lstrip("\n") + "\n" + text[idx:]


def parse_lua_map_list(text, block_key):
    m = re.search(r"\n  " + block_key + r" = \{\n(.*?)\n  \},", text, re.S)
    out = {}
    if not m:
        return out
    for mm in re.finditer(r"\[(\d+)\]\s*=\s*\{([^}]*)\}", m.group(1)):
        out[int(mm.group(1))] = re.findall(r'"([^"]*)"', mm.group(2))
    return out


def main():
    mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
    index = json.load(open(os.path.join(BASE, "map_npc_index.json"), encoding="utf-8"))
    manual = json.load(open(os.path.join(BASE, "npc2map.json"), encoding="utf-8"))
    path = os.path.join(BASE, "mapdata.lua")
    text = open(path, encoding="utf-8").read()

    # display map name -> canonical LV code (prefer persistent *_P)
    name_to_lv = {}
    for lv, name in mapnames.items():
        nm = (name or "").strip()
        if not nm:
            continue
        old = name_to_lv.get(nm)
        if old is None:
            name_to_lv[nm] = lv
        elif lv.endswith("_P") and not old.endswith("_P"):
            name_to_lv[nm] = lv
        elif lv.endswith("_P") == old.endswith("_P") and len(lv) < len(old):
            name_to_lv[nm] = lv

    placed = {}
    for nid, cn_maps in (index.get("npc_to_maps") or {}).items():
        lvs = set()
        for cn in cn_maps:
            lv = name_to_lv.get(cn.strip())
            if lv:
                lvs.add(lv)
        if lvs:
            placed[str(nid)] = lvs

    # npcMaps = legacy candidates + actual scene placements.
    npc_maps = {}
    for nid, lvs in manual.items():
        if lvs:
            npc_maps[str(nid)] = set(lvs)
    for nid, lvs in placed.items():
        npc_maps.setdefault(nid, set()).update(lvs)

    npc_lines = []
    for nid in sorted(npc_maps, key=int):
        if npc_maps[nid]:
            npc_lines.append("    [%d]=%s," % (int(nid), lua_list(npc_maps[nid])))

    placed_lines = []
    for nid in sorted(placed, key=int):
        placed_lines.append("    [%d]=%s," % (int(nid), lua_list(placed[nid])))

    # Existing questMaps (broad fallback) overlaid with exact blueprint asset maps.
    quest_maps = parse_lua_map_list(text, "questMaps")
    exact_path = os.path.join(BASE, "quest_asset_maps.lua")
    exact = {}
    if os.path.exists(exact_path):
        et = open(exact_path, encoding="utf-8").read()
        for mm in re.finditer(r"\[(\d+)\]\s*=\s*\{([^}]*)\}", et):
            vals = re.findall(r'"([^"]*)"', mm.group(2))
            if vals:
                exact[int(mm.group(1))] = vals
    quest_maps.update(exact)
    q_lines = []
    for qid in sorted(quest_maps):
        if quest_maps[qid]:
            q_lines.append("    [%d]=%s," % (qid, lua_list(quest_maps[qid])))

    text = replace_block(text, "npcMaps", npc_lines)
    text = replace_block(text, "npcPlaced", placed_lines)
    text = replace_block(text, "questMaps", q_lines)
    open(path, "w", encoding="utf-8").write(text)
    print("npcPlaced entries:", len(placed))
    print("npcMaps entries:", len(npc_maps))
    print("questMaps entries:", len(quest_maps), "(exact overlay:", len(exact), ")")
    for k in ("10201", "10202", "16017", "7500"):
        print("  npc", k, "placed=", sorted(placed.get(k, [])), "maps=", sorted(npc_maps.get(k, [])))
    for k in (11305, 11316, 12001):
        print("  quest", k, "=", quest_maps.get(k))


if __name__ == "__main__":
    main()