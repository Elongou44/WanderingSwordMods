import re, json, struct, os, zlib
from collections import Counter, defaultdict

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

S = os.path.expandvars(r'%LOCALAPPDATA%\Wandering_Sword\Saved\76561199030075063\SaveGames')
raw = zlib.decompressobj().decompress(open(os.path.join(S, '0.sav'), 'rb').read()[12:])

def state_of(qid):
    pat = struct.pack('<i', qid)
    p = 0
    while True:
        k = raw.find(pat, p)
        if k < 0:
            return 0
        p = k + 1
        st = struct.unpack_from('<i', raw, k + 4)[0]
        if st in (1, 2, 4):
            return st
        if st == 0:
            return 0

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
            return [mp.get(r, r) for r in rm], 'questmap'
    for x in subtree(root):
        rm = rowmap.get(str(x))
        if rm:
            return [mp.get(r, r) for r in rm], 'submap'
    fs = set()
    for x in subtree(root):
        fs |= q2f.get(int(x), set())
    if fs:
        names = set()
        for f in fs:
            lv = main_lv(f)
            if lv:
                names.add(mp.get(lv, lv))
        if names:
            return sorted(names), 'asset'
    nm = npc2map.get(str(npc))
    if nm:
        return sorted(set(mp.get(x, x) for x in nm)), 'npc'
    return ['未知地图'], 'none'

side = [(npc, qid) for npc, qid in hits if state_of(qid) == 0 and q.get(root_of(qid), {}).get('name', '').startswith('【支线】')]
print('可接支线（state0 且根为支线）数量', len(side))
dist = Counter()
unk = 0
for npc, qid in side:
    r = root_of(qid)
    ms, src = resolve_map(npc, qid, r)
    if ms == ['未知地图']:
        unk += 1
    for m in ms:
        dist[m] += 1
print('未知', unk)
print('按地图:')
for m, c in dist.most_common(30):
    print('  ', m, c)
print('样例:')
for npc, qid in side[:25]:
    r = root_of(qid)
    ms, src = resolve_map(npc, qid, r)
    print('  ', npc, qid, q[r]['name'][:22], ms, src)
