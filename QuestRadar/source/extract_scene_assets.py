"""Extract map/LevelSequence assets needed for scene-event analysis.

Usage: python extract_scene_assets.py [map_folder_keyword ...]
Default target: MinJianShanZhuang (冷鹰丢玉佩场景所在区域).
"""
import os
import sys
import repak

PAK = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Content\Paks\Wandering_Sword-WindowsNoEditor.pak"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_scene_tmp")

def main():
    keys = sys.argv[1:] or ["MinJianShanZhuang"]
    os.makedirs(OUT, exist_ok=True)
    reader = repak.PakBuilder().reader(PAK)
    files = list(reader.files())
    wanted = []
    for f in files:
        if not any(k in f for k in keys):
            continue
        if not f.endswith((".umap", ".uexp", ".uasset")):
            continue
        if "/UI/" in f or "/UI_Console/" in f or "/Icon/" in f:
            continue
        wanted.append(f)
    for f in wanted:
        dest = os.path.join(OUT, os.path.basename(f))
        reader.read_file(f, dest)
    print(f"extracted={len(wanted)} out={OUT}")
    for f in wanted:
        print(os.path.basename(f), os.path.getsize(os.path.join(OUT, os.path.basename(f))))

if __name__ == "__main__":
    main()