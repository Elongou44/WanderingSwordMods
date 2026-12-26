"""Scan each unpacked Quest_<step>.uasset for LV_* map references.

Outputs quest_asset_index.json:
  step -> {"maps": {cn_map: count}, "lvs": {lv_code: count}, "folders": [...]}
Only .uasset files are read (small headers; the LV references live there).
Falls back to folder's primary LV list when no explicit LV ref is present.
"""
import collections
import json
import os
import re
import repak

BASE = os.path.dirname(os.path.abspath(__file__))
PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
OUT = os.path.join(BASE, "quest_asset_index.json")


def main():
    mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
    manifest = json.load(open(os.path.join(BASE, "quest_assets_manifest.json"), encoding="utf-8"))
    paths = open(os.path.join(BASE, "..", "_chest", "paklist.txt"), encoding="utf-8").read().splitlines()

    # Folder -> its primary persistent level codes (exclude streaming _S and map props).
    folder_primary = collections.defaultdict(set)
    for p in paths:
        m = re.match(r"Wandering_Sword/Content/JH/Maps/(.+?)/([^/]+)\.umap$", p)
        if not m:
            continue
        f, base = m.group(1), m.group(2)
        if base in mapnames and ("_P" in base or base.startswith("LV_F_")):
            folder_primary[f].add(base)

    reader = repak.PakBuilder().reader(PAK)
    tmp = os.path.join(BASE, "_qidx.bin")
    out = {}
    lv_re = re.compile(rb"LV_[A-Za-z0-9_]+")
    done = 0
    for sid, v in manifest.items():
        lvs = collections.Counter()
        for a in v.get("assets", []):
            if not a.endswith(".uasset") or "/Quest/" not in a:
                continue
            try:
                reader.read_file(a, tmp)
                b = open(tmp, "rb").read()
            except Exception:
                continue
            for m in lv_re.finditer(b):
                code = m.group(0).decode()
                if code in mapnames:
                    lvs[code] += 1
        maps = collections.Counter()
        for code, c in lvs.items():
            maps[mapnames[code]] += c
        fallback = set()
        for f in v.get("folders", []):
            fallback |= folder_primary.get(f, set())
        out[sid] = {
            "lvs": dict(lvs),
            "maps": dict(maps),
            "folder_lvs": sorted(fallback),
            "folder_maps": sorted({mapnames[x] for x in fallback}),
        }
        done += 1
        if done % 300 == 0:
            print(f"scanned {done}/{len(manifest)}", flush=True)

    if os.path.exists(tmp):
        os.remove(tmp)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    explicit = sum(1 for v in out.values() if v["maps"])
    print("steps:", len(out), "with explicit LV refs:", explicit,
          "with folder lvs:", sum(1 for v in out.values() if v["folder_lvs"]))


if __name__ == "__main__":
    main()