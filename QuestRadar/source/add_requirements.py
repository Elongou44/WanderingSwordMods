import re, json

reqs = json.load(open('questreqs.json', encoding='utf-8'))
p = 'questdata.lua'
s = open(p, encoding='utf-8').read()
pat = re.compile(r'\{qid=(\d+), root=(\d+), npc=(\d+), name="([^"]*)", desc="([^"]*)"\}')

def repl(m):
    qid = int(m.group(1))
    rs = reqs.get(str(qid), [])
    parts = []
    for t, i, n in rs:
        parts.append('{t="%s",id=%s,n=%s}' % (t, i, n))
    return m.group(0)[:-1] + ', reqs={' + ','.join(parts) + '}}'

new, cnt = pat.subn(repl, s)
print('entries with reqs injected:', cnt)
open(p, 'w', encoding='utf-8').write(new)
print('sample:', new.splitlines()[2][:220])
