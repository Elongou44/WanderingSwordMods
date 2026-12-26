import collections, json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
manifest = json.load(open(os.path.join(BASE, "quest_assets_manifest.json"), encoding="utf-8"))
q = json.load(open(os.path.join(BASE, "quest_full.json"), encoding="utf-8"))
paths = open(os.path.join(BASE, "..", "_chest", "paklist.txt"), encoding="utf-8").read().splitlines()
folder_names = collections.defaultdict(set)
for p in paths:
    m = re.match(r"Wandering_Sword/Content/JH/Maps/(.+?)/([^/]+)\.umap$", p)
    if m and m.group(2) in mapnames:
        folder_names[m.group(1)].add(mapnames[m.group(2)])

roots = [int(x) for x in __import__("sys").argv[1:]]
for root in roots:
    print("=" * 20, root)
    todo = [root]; seen = set()
    while todo:
        cur = todo.pop(0)
        if cur in seen: continue
        seen.add(cur)
        v = q.get(str(cur), {})
        man = manifest.get(str(cur), {})
        maps = set()
        for f in man.get("folders", []): maps |= folder_names.get(f, set())
        print(cur, (v.get("name") or "").replace("\n", " ")[:50], "maps=", sorted(maps), "folders=", man.get("folders"), "desc=", (v.get("desc") or "").replace("\n", " ")[:120])
        for k, x in q.items():
            if str(x.get("owner")) == str(cur):
                todo.append(int(k))