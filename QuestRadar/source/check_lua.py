import re, sys
paths = [
    r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts\main.lua",
    r"D:\Game\SteamLibrary\steamapps\common\Wandering Sword\Wandering_Sword\Binaries\Win64\ue4ss\Mods\QuestRadar\Scripts\questdata.lua",
]
for p in paths:
    s = open(p, encoding='utf-8').read()
    t = re.sub(r'--.*', '', s)
    t = re.sub(r'"(\\.|[^"\\])*"', '""', t)
    ok = True
    for a, b in [('(', ')'), ('{', '}'), ('[', ']')]:
        if t.count(a) != t.count(b):
            ok = False
            print(p, 'MISMATCH', a, t.count(a), b, t.count(b))
    name = p.replace('\\', '/').split('/')[-1]
    print(name, 'lines', s.count('\n'), 'brackets', 'OK' if ok else 'BAD')
