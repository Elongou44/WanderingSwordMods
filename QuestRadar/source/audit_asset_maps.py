"""Audit every event_rules map against unpacked Quest_<step> asset folders."""
import collections
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
    manifest = json.load(open(os.path.join(BASE, "quest_assets_manifest.json"), encoding="utf-8"))
    q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
    paths = open(os.path.join(BASE, "..", "_chest", "paklist.txt"), encoding="utf-8").read().splitlines()

    folder_names = collections.defaultdict(set)
    for p in paths:
        m = re.match(r"Wandering_Sword/Content/JH/Maps/(.+?)/([^/]+)\.umap$", p)
        if m and m.group(2) in mapnames:
            folder_names[m.group(1)].add(mapnames[m.group(2)])

    step_maps = {}
    step_folders = {}
    for sid, v in manifest.items():
        names = set()
        for f in v.get("folders", []):
            names |= folder_names.get(f, set())
        step_folders[int(sid)] = v.get("folders", [])
        if names:
            step_maps[int(sid)] = names

    kids = collections.defaultdict(list)
    for k, v in q.items():
        ow = int(v.get("owner") or 0)
        if ow:
            kids[ow].append(int(k))

    def chain_maps(root):
        """Union of asset maps from the root and all descendants."""
        todo = [root]
        seen = set()
        maps = set()
        while todo:
            cur = todo.pop()
            if cur in seen:
                continue
            seen.add(cur)
            maps |= step_maps.get(cur, set())
            for c in kids.get(cur, []):
                todo.append(c)
        return maps

    lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
    blocks = re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S)
    issues = []
    unsupported = []
    ok = 0
    no_asset = 0
    for rid_s, body in blocks:
        rid = int(rid_s)
        mp = re.search(r'map = "([^"]+)"', body)
        src = re.search(r'source = "([^"]+)"', body)
        nm = re.search(r'name = "([^"]*)"', body)
        if not mp:
            continue
        mmap = mp.group(1)
        source = src.group(1) if src else "?"
        own = step_maps.get(rid, set())
        cm = chain_maps(rid)
        if not cm:
            no_asset += 1
            continue
        if mmap in cm:
            ok += 1
        elif own and mmap not in own:
            # Root itself is placed elsewhere; distinguish chain-only mismatch.
            issues.append((rid, nm.group(1) if nm else "", mmap, source, sorted(own), sorted(cm), "ROOT_ASSET"))
        else:
            issues.append((rid, nm.group(1) if nm else "", mmap, source, sorted(own), sorted(cm), "CHAIN_ASSET"))

    print("rules checked:", len(blocks), "match chain asset:", ok,
          "no asset mapping:", no_asset, "mismatch:", len(issues))
    for row in sorted(issues, key=lambda r: (r[6] != "ROOT_ASSET", r[0])):
        rid, name, mmap, source, own, cm, kind = row
        print(f"[{kind}] [{rid}] {name} rule={mmap} source={source} own={own} chain={cm}")

    # Also report mapped steps whose root-level event rule is missing (possible missing events).
    return issues


if __name__ == "__main__":
    main()