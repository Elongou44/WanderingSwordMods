import collections, json, os, re, sys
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
lua = open(os.path.join(BASE, "event_rules.lua"), encoding="utf-8").read()
rules = dict(re.findall(r"\[(\d+)\]\s*=\s*\{(.*?)\n  \}", lua, re.S))
pre = sys.argv[1] if len(sys.argv) > 1 else ""
for k, v in sorted(q.items(), key=lambda kv: int(kv[0])):
    if not k.startswith(pre):
        continue
    man = manifest.get(k, {})
    maps = set()
    for f in man.get("folders", []):
        maps |= folder_names.get(f, set())
    mp = re.search(r'map = "([^"]+)"', rules.get(k, ""))
    print(k, (v.get("name") or "").replace("\n", " ")[:60], "| rule:", mp.group(1) if mp else "-", "| asset:", sorted(maps), "| desc:", (v.get("desc") or "").replace("\n", " ")[:100])