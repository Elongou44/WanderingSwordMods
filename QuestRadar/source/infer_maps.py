import re, json

q = json.load(open('questdb.json', encoding='utf-8'))
mp = json.load(open('mapnames.json', encoding='utf-8'))
npc2map = json.load(open('npc2map.json', encoding='utf-8'))
NPCLUA = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\BagHighlight\Scripts\npcnames.lua"
npcs = {}
for m in re.finditer(r'\[(\d+)\]="([^"]*)"', open(NPCLUA, encoding='utf-8').read()):
    npcs[int(m.group(1))] = m.group(2)

# display name -> first LV id
lv_of = {}
for lv, name in mp.items():
    lv_of.setdefault(name, lv)

names = sorted(set(v for v in mp.values() if len(v) >= 2), key=lambda x: -len(x))
ALIAS = {'天龙帮': '天龙帮暗道', '少林': '少林寺'}
for a, b in ALIAS.items():
    if b in lv_of:
        names.append(a)

lua = open('questdata.lua', encoding='utf-8').read()
pat = re.compile(r'\{qid=(\d+), root=(\d+), npc=(\d+), name="([^"]*)", maps=\{([^}]*)\}\}')

def infer(desc, npc):
    hits = []
    for n in names:
        start = 0
        while True:
            i = desc.find(n, start)
            if i < 0:
                break
            hits.append((i, -len(n), n))
            start = i + 1
    if not hits:
        return None
    nm = npcs.get(npc, '')
    npos = desc.find(nm) if nm else -1
    if npos > 0:
        near = [h for h in hits if npos - 14 <= h[0] <= npos]
        if near:
            near.sort()
            return ALIAS.get(near[0][2], near[0][2])
    hits.sort()
    return ALIAS.get(hits[0][2], hits[0][2])

fixed = []
still = []
def repl(m):
    qid, root, npc, name, maps = int(m.group(1)), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5)
    if '未知地图' not in maps:
        return m.group(0)
    desc = re.sub(r'<[^>]+>', '', q.get(str(root), {}).get('desc') or '')
    guess = infer(desc, npc)
    if guess:
        fixed.append((name, guess))
        npc2map.setdefault(str(npc), [])
        if guess in lv_of and lv_of[guess] not in npc2map[str(npc)]:
            npc2map[str(npc)].append(lv_of[guess])
        return m.group(0).replace('maps={"未知地图"}', 'maps={"' + guess + '"}')
    still.append(name)
    return m.group(0)

new = pat.sub(repl, lua)
open('questdata.lua', 'w', encoding='utf-8').write(new)
json.dump(npc2map, open('npc2map.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('fixed', len(fixed), 'still unknown', len(still))
for n, g in fixed:
    print('  ', n, '->', g)
print('still:', still)
