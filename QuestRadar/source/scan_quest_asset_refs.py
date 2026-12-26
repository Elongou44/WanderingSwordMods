import json, os, re, repak
BASE = os.path.dirname(os.path.abspath(__file__))
PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
man = json.load(open(os.path.join(BASE, "quest_assets_manifest.json"), encoding="utf-8"))
reader = repak.PakBuilder().reader(PAK)
for sid in ("28776", "28777", "28778", "28779", "28775", "28781"):
    v = man.get(sid)
    print("=" * 20, sid, v and v.get("folders"))
    if not v: continue
    for a in v.get("assets", []):
        if not a.endswith((".uasset", ".uexp")): continue
        try:
            reader.read_file(a, "_qscan.bin")
            b = open("_qscan.bin", "rb").read()
        except Exception as e:
            print("  ERR", a, e); continue
        ss = sorted(set(m.group(0).decode("ascii", "ignore") for m in re.finditer(rb"[A-Za-z0-9_/{}\-]{6,}", b)))
        hits = [s for s in ss if any(k in s for k in ("LV_", "YXD", "YouXian", "Huangdao", "HD_P", "Quest_", "BP_"))]
        print("  ", os.path.basename(a), len(b), hits[:40])