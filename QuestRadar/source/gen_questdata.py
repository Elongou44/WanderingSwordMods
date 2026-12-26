import re, json, struct, os, zlib
from collections import defaultdict

G = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\UE4SS.log"
log = open(G, encoding='utf-8', errors='replace').read()
hits = [tuple(map(int, x.split('='))) for x in re.search(r'\[QuestProbe\] HITS ([^\r\n]+)', log).group(1).split(',')]
q = json.load(open('questdb.json', encoding='utf-8'))
npc2map = json.load(open('npc2map.json', encoding='utf-8'))
mp = json.load(open('mapnames.json', encoding='utf-8'))
rowmap = json.load(open('rowmap.json', encoding='utf-8'))

pak = r"C:\D\software\Agent\workspace\workbuddy ai\mods\_chest\paklist.txt"
entries = [l.strip() for l in open(pak, errors='ignore')]
q2f = defaultdict(set)
for l in entries:
    m = re.search(r'Wandering_Sword/Content/JH/Maps/(.+?)/(?:Quest/)?(?:LS_CG-|Quest_)(\d+)\.uasset$', l)
    if m:
        f = m.group(1)
        if f.endswith('/Quest'):
            f = f[:-6]
        q2f[int(m.group(2))].add(f)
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

children = defaultdict(list)
for k, v in q.items():
    if v['owner']:
        children[str(v['owner'])].append(k)

def subtree(qid, d=0):
    if d > 6:
        return [qid]
    out = [qid]
    for c in children.get(qid, []):
        out += subtree(c, d + 1)
    return out

def root_of(qid):
    cur = str(qid)
    seen = set()
    while cur in q and cur not in seen:
        seen.add(cur)
        if q[cur]['owner'] == 0:
            return cur
        cur = str(q[cur]['owner'])
    return str(qid)

def resolve_map(npc, qid, root):
    for x in [str(qid), root]:
        rm = rowmap.get(x)
        if rm:
            return sorted(set(mp.get(r, '未知地图') for r in rm))
    for x in subtree(root):
        rm = rowmap.get(str(x))
        if rm:
            return sorted(set(mp.get(r, '未知地图') for r in rm))
    fs = set()
    for x in subtree(root):
        fs |= q2f.get(int(x), set())
    if fs:
        names = set()
        for f in fs:
            lv = main_lv(f)
            if lv:
                names.add(mp.get(lv, '未知地图'))
        if names:
            return sorted(names)
    nm = npc2map.get(str(npc))
    if nm:
        return sorted(set(mp.get(x, '未知地图') for x in nm))
    return ['未知地图']

raw = []
for npc, qid in hits:
    root = root_of(qid)
    rname = q.get(root, {}).get('name', '')
    if not rname.startswith('【支线】'):
        continue
    short = rname.replace('【支线】', '').strip()
    maps = resolve_map(npc, qid, root)
    raw.append((qid, int(root), short, maps))

# merge by root: union maps, drop 未知地图 if any known map exists
merged = {}
order = []
for qid, root, short, maps in raw:
    if root not in merged:
        merged[root] = {'qid': qid, 'root': root, 'name': short, 'maps': set(maps)}
        order.append(root)
    else:
        merged[root]['maps'].update(maps)
out = []
for root in order:
    m = merged[root]
    ms = set(m['maps'])
    known = sorted(x for x in ms if x != '未知地图')
    out.append((m['qid'], m['root'], m['name'], known if known else ['未知地图']))

print('entries', len(out))
from collections import Counter
c = Counter()
for _, _, _, ms in out:
    for m in ms:
        c[m] += 1
print('distinct maps', len(c), 'unknown', c.get('未知地图', 0))
print(c.most_common(12))

lines = []
lines.append('-- QuestRadar static data (auto-generated, do not edit)')
lines.append('-- entries: qid = talk quest id, root = root side-quest id, name = display name, maps = map display names')
lines.append('return {')
for qid, root, name, maps in sorted(out, key=lambda x: (x[2], x[0])):
    ms = ','.join('"%s"' % m for m in maps)
    lines.append('  {qid=%d, root=%d, name="%s", maps={%s}},' % (qid, root, name.replace('"', '\\"'), ms))
lines.append('}')
open('questdata.lua', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('saved questdata.lua')
