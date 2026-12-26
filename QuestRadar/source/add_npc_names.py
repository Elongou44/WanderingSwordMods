import re, json

q = json.load(open('questdb.json', encoding='utf-8'))
lua = open('questdata.lua', encoding='utf-8').read()

NPCLUA = r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\BagHighlight\Scripts\npcnames.lua"
npcs = {}
ns = open(NPCLUA, encoding='utf-8').read()
for m in re.finditer(r'\[(\d+)\]="([^"]*)"', ns):
    npcs[int(m.group(1))] = m.group(2)

def npc_label(npc):
    nm = npcs.get(npc, '')
    if not nm or len(nm) > 10 or '$@$' in nm or '。' in nm or '\n' in nm:
        return 'NPC%d' % npc
    return nm

pat = re.compile(r'\{qid=(\d+), root=(\d+), name="([^"]*)", maps=\{([^}]*)\}\}')
entries = []
for m in pat.finditer(lua):
    qid, root, name, maps = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
    req = q.get(str(qid), {}).get('req') or []
    npc = req[0] if req else 0
    label = name + '（' + npc_label(npc) + '）'
    entries.append((qid, root, npc, label, maps))

print('entries', len(entries))
print('sample:', [(e[0], e[3]) for e in entries[:5]])

lines = [
    '-- QuestRadar static data (auto-generated, do not edit)',
    '-- entries: qid = talk quest id, root = root side-quest id, npc = NPC id, name = display name (with NPC), maps = map display names',
    'return {',
]
for qid, root, npc, label, maps in entries:
    lines.append('  {qid=%d, root=%d, npc=%d, name="%s", maps={%s}},' % (qid, root, npc, label, maps))
lines.append('}')
open('questdata.lua', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('saved questdata.lua')
