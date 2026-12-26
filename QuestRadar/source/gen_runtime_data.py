import re, json
from collections import defaultdict

q = json.load(open('questdb.json', encoding='utf-8'))
mp = json.load(open('mapnames.json', encoding='utf-8'))
npc2map = json.load(open('npc2map.json', encoding='utf-8'))
npc2map.pop('11101', None)  # remove manual override: generic resolver must handle it via description

NPCLUA = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\BagHighlight\Scripts\npcnames.lua"
npcnames = {}
for m in re.finditer(r'\[(\d+)\]="([^"]*)"', open(NPCLUA, encoding='utf-8').read()):
    npcnames[int(m.group(1))] = m.group(2)

pak = r"C:\D\software\Agent\workspace\workbuddy ai\mods\_chest\paklist.txt"
entries = [l.strip() for l in open(pak, errors='ignore')]
folder_lv = defaultdict(list)
for l in entries:
    m = re.search(r'Wandering_Sword/Content/JH/Maps/(.+)/([^/]+)\.umap$', l)
    if m:
        folder_lv[m.group(1)].append(m.group(2))

def main_lv(f):
    lvs = folder_lv.get(f, [])
    c = [x for x in lvs if re.fullmatch(r'LV_[A-Za-z0-9]+_P', x)]
    if c:
        return sorted(c)[0]
    c = [x for x in lvs if x.startswith('LV_') and not x.startswith('LV_F_')]
    return sorted(c)[0] if c else (sorted(lvs)[0] if lvs else None)

quest_maps = defaultdict(set)
for l in entries:
    m = re.search(r'Wandering_Sword/Content/JH/Maps/(.+?)/(?:Quest/)?(?:LS_CG-|Quest_)(\d+)\.uasset$', l)
    if m:
        lv = main_lv(m.group(1))
        if lv:
            quest_maps[int(m.group(2))].add(lv)
rowmap = json.load(open('rowmap.json', encoding='utf-8'))
for k, lvs in rowmap.items():
    if k.isdigit():
        for lv in lvs:
            quest_maps[int(k)].add(lv)

# ---- questdata: no hardcoded maps, carries description for generic inference ----
lua = open('questdata.lua', encoding='utf-8').read()
pat = re.compile(r'\{qid=(\d+), root=(\d+), npc=(\d+), name="([^"]*)", maps=\{([^}]*)\}\}')
out = []
def clean(s):
    return re.sub(r'<[^>]+>', '', s or '').replace('"', '').replace('\n', ' ')
for m in pat.finditer(lua):
    qid, root, npc, name = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4)
    desc = clean(q.get(str(root), {}).get('desc') or '')
    out.append((qid, root, npc, name, desc))

lines = [
    '-- QuestRadar static data (auto-generated, do not edit)',
    '-- entries: qid, root, npc, name, desc. Maps are resolved generically at runtime via mapdata.lua.',
    'return {',
]
for qid, root, npc, name, desc in out:
    lines.append('  {qid=%d, root=%d, npc=%d, name="%s", desc="%s"},' % (qid, root, npc, name, desc))
lines.append('}')
open('questdata.lua', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('questdata entries', len(out))

# ---- mapdata: generic dictionaries ----
def lua_list(vals):
    return '{' + ','.join('"%s"' % v for v in sorted(vals)) + '}'

mlines = [
    '-- QuestRadar generic map dictionaries (auto-generated, do not edit)',
    'return {',
    '  maps = {',
]
for lv, name in sorted(mp.items()):
    mlines.append('    ["%s"]="%s",' % (lv, name.replace('"', '')))
mlines.append('  },')
mlines.append('  npcMaps = {')
for npc, lvs in sorted(npc2map.items(), key=lambda x: int(x[0])):
    if lvs:
        mlines.append('    [%d]=%s,' % (int(npc), lua_list(lvs)))
mlines.append('  },')
mlines.append('  questMaps = {')
for qid, lvs in sorted(quest_maps.items()):
    mlines.append('    [%d]=%s,' % (qid, lua_list(lvs)))
mlines.append('  },')
mlines.append('  npcNames = {')
for npc, nm in sorted(npcnames.items()):
    nm = nm.replace('"', '')
    if nm and len(nm) <= 10 and '$@$' not in nm and '。' not in nm:
        mlines.append('    [%d]="%s",' % (npc, nm))
mlines.append('  },')
mlines.append('  aliases = {["少林"]="少林寺", ["天龙帮"]="天龙帮暗道"},')
mlines.append('}')
open('mapdata.lua', 'w', encoding='utf-8').write('\n'.join(mlines) + '\n')
print('mapdata: maps', len(mp), 'npcMaps', len(npc2map), 'questMaps', len(quest_maps))
