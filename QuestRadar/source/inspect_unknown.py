import re, json
from collections import defaultdict

q = json.load(open('questdb.json', encoding='utf-8'))
rowmap = json.load(open('rowmap.json', encoding='utf-8'))
npc2map = json.load(open('npc2map.json', encoding='utf-8'))
mp = json.load(open('mapnames.json', encoding='utf-8'))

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

lua = open('questdata.lua', encoding='utf-8').read()
pat = re.compile(r'\{qid=(\d+), root=(\d+), npc=(\d+), name="([^"]*)", maps=\{([^}]*)\}\}')
for m in pat.finditer(lua):
    qid, root, npc, name, maps = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
    if '未知地图' not in maps:
        continue
    rm = set()
    for x in [str(qid), str(root)] + subtree(root):
        for r in rowmap.get(x, []):
            rm.add(mp.get(r, r))
    fs = set()
    for x in subtree(root):
        fs |= q2f.get(int(x), set())
    print('==', name, 'qid', qid, 'root', root, 'npc', npc)
    print('   rowmap:', sorted(rm), 'assets:', sorted(fs)[:4], 'npc2map:', npc2map.get(str(npc)))
    print('   desc:', q.get(str(root), {}).get('name', '')[:20], 'children:', len(children.get(str(root), [])))
