"""Extract all non-main quest step blueprints (Quest_*.uasset/uexp) and LFS sequences,
then build a machine-readable manifest:
  - step id -> pak map folder
  - referenced LFS / sequence assets, NPC ids or blueprint classes found in imports
  - side-quest / event-root coverage statistics
"""
import os, re, json, collections
import repak

BASE = os.path.dirname(os.path.abspath(__file__))
PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
PAKLIST = os.path.join(BASE, "..", "_chest", "paklist.txt")
OUT = os.path.join(BASE, "_quest_unpack")
os.makedirs(OUT, exist_ok=True)

paths = open(PAKLIST, encoding="utf-8").read().splitlines()
quest_paths = [p for p in paths if re.search(r"/Quest/Quest_\d+\.(uasset|uexp)$", p)]
lfs_paths = [p for p in paths if re.search(r"/LFS_[^/]*Q\d+\.(uasset|uexp)$", p)]
all_paths = quest_paths + lfs_paths

r = repak.PakBuilder().reader(PAK)
done = 0
for p in all_paths:
    dest = os.path.join(OUT, os.path.basename(p))
    if not (os.path.exists(dest) and os.path.getsize(dest) > 0):
        r.read_file(p, dest)
    done += 1
print("extracted", done, "files; quest files", len(quest_paths), "lfs files", len(lfs_paths))

# Build manifest
by_step = collections.defaultdict(lambda: {"folders": set(), "files": [], "lfs": set()})
for p in quest_paths:
    m = re.search(r"/Maps/(.+?)/Quest/Quest_(\d+)\.(uasset|uexp)$", p)
    if not m: continue
    folder, sid, ext = m.groups()
    e = by_step[int(sid)]
    e["folders"].add(folder)
    e["files"].append(p)
    if ext == "uasset":
        dest = os.path.join(OUT, os.path.basename(p))
        if os.path.exists(dest):
            txt = open(dest, "rb").read().decode("latin1", "ignore")
            for mm in re.finditer(r"LFS_[A-Za-z0-9_]+", txt):
                e["lfs"].add(mm.group())
for p in lfs_paths:
    m = re.search(r"Q(\d+)\.(uasset|uexp)$", p)
    if not m: continue
    sid = int(m.group(1))
    if sid in by_step:
        by_step[sid]["files"].append(p)

out = {}
for sid, e in sorted(by_step.items()):
    out[str(sid)] = {
        "folders": sorted(e["folders"]),
        "assets": sorted(e["files"]),
        "lfs": sorted(e["lfs"]),
    }
json.dump(out, open(os.path.join(BASE, "quest_assets_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("steps with Quest_* assets:", len(out))
print("steps with LFS sequence refs:", sum(1 for v in out.values() if v["lfs"]))
print("multi-folder steps:", sum(1 for v in out.values() if len(v["folders"]) > 1))
folders = collections.Counter(v["folders"][0] for v in out.values() if v["folders"])
print("top folders:", folders.most_common(8))