import struct, re, json
from collections import Counter

exec(open('parse_quests_full.py', encoding='utf-8').read().split("print('rows parsed'")[0])

def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

rows_by = {r['row']: r for r in rows}

def parse_fields(p, end, depth=0):
    out = {}
    while p + 24 <= end:
        ni, no = struct.unpack_from('<ii', e, p)
        ti, tn = struct.unpack_from('<ii', e, p + 8)
        size, aidx = struct.unpack_from('<ii', e, p + 16)
        name, typ = nm(ni), nm(ti)
        if name == 'None':
            return out, p + 8
        if size < 0 or size > 200000 or not (0 <= ni < len(names)) or not (0 <= ti < len(names)):
            return out, end
        p2 = p + 24
        extra = 1
        val = None
        if typ == 'StructProperty':
            sname = nm(struct.unpack_from('<i', e, p2)[0])
            val, _ = parse_fields(p2 + 25, p2 + size, depth + 1)
            extra = 8 + 16 + 1
            val = {'struct': sname, 'fields': val}
        elif typ == 'BoolProperty':
            extra = 2; val = bool(e[p2])
        elif typ in ('EnumProperty', 'ByteProperty'):
            en = nm(struct.unpack_from('<i', e, p2)[0]); extra = 9
            val = nm(struct.unpack_from('<i', e, p2 + 9)[0])
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', e, p2 + 1)[0]
        elif typ == 'FloatProperty':
            val = round(struct.unpack_from('<f', e, p2 + 1)[0], 3)
        elif typ == 'NameProperty':
            val = nm(struct.unpack_from('<i', e, p2 + 1)[0])
        out[name] = (typ, val)
        p = p2 + extra + size
    return out, p

def reqs_of(qid):
    r = rows_by.get(str(qid))
    if not r: return []
    pr = r['props']
    if 'RequestRequirements' not in pr: return []
    typ, val, size, off = pr['RequestRequirements']
    cnt = struct.unpack_from('<i', e, off)[0]
    p = off + 4
    res = []
    for _ in range(min(cnt, 8)):
        props, p = parse_fields(p, off + size)
        inner = props.get('RequestRequirements')
        if not inner: continue
        fields = inner[1]['fields']
        t = fields.get('Type', (None, ''))[1]
        i = fields.get('Id', (None, 0))[1]
        n = fields.get('Num', (None, 0))[1]
        res.append([str(t).split('::')[-1], i, n])
        if p >= off + size: break
    return res

lua = open('questdata.lua', encoding='utf-8').read()
qids = [int(m.group(1)) for m in re.finditer(r'\{qid=(\d+)', lua)]
allreq = {}
for qid in qids:
    allreq[qid] = reqs_of(qid)

c = Counter()
for rs in allreq.values():
    for t, i, n in rs: c[t] += 1
print('requirement types:', c)
print('quests with reqs:', sum(1 for v in allreq.values() if v), '/', len(allreq))
for qid in (12091, 11298, 12376, 11601, 12090):
    print(qid, allreq.get(qid))
json.dump(allreq, open('questreqs.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('saved questreqs.json')
