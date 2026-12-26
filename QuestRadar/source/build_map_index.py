"""Scan unpacked map assets to build NPC/quest -> map ownership indexes.

Outputs map_npc_index.json:
  npc_to_maps:          NPC id -> { map_name: count } (actual BP_SceneNPC actor placement,
                        read from the actor's NPCId property; embedded NPC dialogue/data
                        tables inside sublevels are NOT treated as placement)
  scene_quest_to_maps:  quest id -> { map_name: count } (BP_SceneNPC_<id>)
  asset_quest_to_maps:  quest id -> { map_name: count } (Quest_*.uasset / LS_CG-* files)
"""
import json
import os
import re
import struct
import time
import repak

BASE = os.path.dirname(os.path.abspath(__file__))
PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
OUT = os.path.join(BASE, "map_npc_index.json")
NPC_TABLE = os.path.join(BASE, "npc_table.json")


def load_names(fn):
    """Read the FName table from a UE4 package header."""
    d = open(fn, "rb").read()
    off = 8
    leg3, ue4, lic = struct.unpack_from("<iii", d, off)
    off += 12
    nc = struct.unpack_from("<i", d, off)[0]
    off += 4 + nc * 20
    total = struct.unpack_from("<i", d, off)[0]
    off += 4
    flen = struct.unpack_from("<i", d, off)[0]
    off += 4 + flen
    flags = struct.unpack_from("<I", d, off)[0]
    off += 4
    namecount, nameoff = struct.unpack_from("<ii", d, off)
    p = nameoff
    names = []
    for _ in range(namecount):
        l = struct.unpack_from("<i", d, p)[0]
        p += 4
        if l < 0:
            n = -l
            s = d[p:p + n * 2].decode("utf-16le", errors="replace").rstrip("\x00")
            p += n * 2
        else:
            s = d[p:p + l].decode("latin1").rstrip("\x00")
            p += l
        names.append(s)
        p += 4
    return names


def extract_placed_npcs(umap_path, uexp_path, valid_npcs):
    """Extract NPC ids from BP_SceneNPC actor properties.

    A UE4 IntProperty tag is:
      FName NameIndex/NameNumber (8), FName TypeIndex/TypeNumber (8),
      int32 Size, int32 ArrayIndex (8), uint8 HasPropertyGuid (1), int32 Value (4)
    We locate the NPCId/IntProperty tag in the export stream and read the value.
    """
    names = load_names(umap_path)
    if "NPCId" not in names or "IntProperty" not in names:
        return []
    ni = names.index("NPCId")
    ti = names.index("IntProperty")
    pat = struct.pack("<iiiiii", ni, 0, ti, 0, 4, 0)
    e = open(uexp_path, "rb").read()
    out = []
    start = 0
    while True:
        p = e.find(pat, start)
        if p < 0:
            break
        start = p + 1
        if p + 29 > len(e):
            break
        flag = e[p + 24]
        if flag not in (0, 1):
            continue
        nid = struct.unpack_from("<i", e, p + 25)[0]
        if nid in valid_npcs:
            out.append(nid)
    return out


def main():
    mapnames = json.load(open(os.path.join(BASE, "mapnames.json"), encoding="utf-8"))
    try:
        valid_npcs = set(int(k) for k in json.load(open(NPC_TABLE, encoding="utf-8")).keys())
    except Exception:
        valid_npcs = set()
    reader = repak.PakBuilder().reader(PAK)
    names = list(reader.files())
    maps = [n for n in names if "/Maps/" in n and n.endswith((".umap", ".uexp"))]

    by_dir = {}
    for n in maps:
        if not n.endswith(".umap"):
            continue
        d = n.rsplit("/", 1)[0]
        base = n.rsplit("/", 1)[-1][:-5]
        by_dir.setdefault(d, []).append(base)

    dir_to_map = {}
    for d, bases in by_dir.items():
        picked = None
        for b in bases:
            if b in mapnames and (b.endswith("_P") or b == os.path.basename(d)):
                picked = mapnames[b]
                break
        if not picked:
            for b in bases:
                if b in mapnames:
                    picked = mapnames[b]
                    break
        if picked:
            dir_to_map[d] = picked

    # Resolve streamed sublevels to the persistent level that references them.
    sub_to_map = {}
    for d, bases in by_dir.items():
        umaps = [b for b in bases if b.lower().startswith(("lv_", "lv_f_"))]
        for p in umaps:
            ppath = f"{d}/{p}.umap"
            pmap = mapnames.get(p)
            if not pmap:
                continue
            try:
                reader.read_file(ppath, "_mapscan_umap.bin")
                pb = open("_mapscan_umap.bin", "rb").read()
            except Exception:
                continue
            for q in umaps:
                if q != p and q.encode() in pb:
                    sub_to_map.setdefault(q, {})
                    sub_to_map[q][pmap] = sub_to_map[q].get(pmap, 0) + 1

    npc_to_maps = {}
    scene_to_maps = {}
    asset_to_maps = {}
    tmp = os.path.join(BASE, "_mapscan.bin")
    tmpu = os.path.join(BASE, "_mapscan.umap")
    t0 = time.time()
    done = 0
    for n in maps:
        d = n.rsplit("/", 1)[0]
        base_no_ext = n.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if base_no_ext in mapnames:
            mapname = mapnames[base_no_ext]
        elif base_no_ext in sub_to_map:
            mapname = max(sub_to_map[base_no_ext].items(), key=lambda kv: kv[1])[0]
        else:
            mapname = dir_to_map.get(d)
        if not mapname:
            continue
        base = n.rsplit("/", 1)[-1]
        if "/Quest/" in n:
            m = re.search(r"(?:Quest_|LS_CG-)(\d+)\.(?:uasset|uexp)$", base)
            if m:
                asset_to_maps.setdefault(m.group(1), {})
                asset_to_maps[m.group(1)][mapname] = asset_to_maps[m.group(1)].get(mapname, 0) + 1
            continue
        if n.endswith(".umap"):
            try:
                reader.read_file(n, tmp)
                b = open(tmp, "rb").read()
            except Exception:
                continue
            for m in re.finditer(rb"BP_SceneNPC_(\d+)", b):
                sid = m.group(1).decode()
                scene_to_maps.setdefault(sid, {})
                scene_to_maps[sid][mapname] = scene_to_maps[sid].get(mapname, 0) + 1
        else:
            # Only read the sibling .umap FName table and the actor NPCId properties.
            upath = d + "/" + base[:-4] + "umap"
            try:
                reader.read_file(upath, tmpu)
                reader.read_file(n, tmp)
                placed = extract_placed_npcs(tmpu, tmp, valid_npcs)
            except Exception:
                placed = []
            for nid in placed:
                k = str(nid)
                npc_to_maps.setdefault(k, {})
                npc_to_maps[k][mapname] = npc_to_maps[k].get(mapname, 0) + 1
        done += 1
        if done % 500 == 0:
            print(f"scanned {done}/{len(maps)} ({time.time()-t0:.1f}s)", flush=True)

    for f in (tmp, tmpu, "_mapscan_umap.bin"):
        if os.path.exists(f):
            os.remove(f)
    json.dump({
        "npc_to_maps": npc_to_maps,
        "scene_quest_to_maps": scene_to_maps,
        "asset_quest_to_maps": asset_to_maps,
    }, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("dirs:", len(dir_to_map), "sublevels:", len(sub_to_map),
          "npcs:", len(npc_to_maps), "scene quests:", len(scene_to_maps),
          "asset quests:", len(asset_to_maps), "elapsed:", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()