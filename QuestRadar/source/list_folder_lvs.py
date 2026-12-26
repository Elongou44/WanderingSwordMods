import json, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
paths = open(os.path.join(BASE, "..", "_chest", "paklist.txt"), encoding="utf-8").read().splitlines()
for p in paths:
    if "DongHaiXianZong" in p and p.endswith(".umap"):
        base = p.rsplit("/", 1)[-1][:-5]
        print(p, "->", mapnames.get(base))