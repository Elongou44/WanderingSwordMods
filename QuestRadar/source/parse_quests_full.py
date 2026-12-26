import struct, re, json

def load_names(fn):
    d = open(fn, 'rb').read()
    off = 8
    leg3, ue4, lic = struct.unpack_from('<iii', d, off); off += 12
    nc = struct.unpack_from('<i', d, off)[0]; off += 4 + nc * 20
    total = struct.unpack_from('<i', d, off)[0]; off += 4
    flen = struct.unpack_from('<i', d, off)[0]; off += 4 + flen
    flags = struct.unpack_from('<I', d, off)[0]; off += 4
    namecount, nameoff = struct.unpack_from('<ii', d, off)
    p = nameoff
    names = []
    for i in range(namecount):
        l = struct.unpack_from('<i', d, p)[0]; p += 4
        if l < 0:
            n = -l
            s = d[p:p + n * 2].decode('utf-16le', errors='replace').rstrip('\x00')
            p += n * 2
        else:
            s = d[p:p + l].decode('latin1').rstrip('\x00')
            p += l
        names.append(s); p += 4
    return names

names = load_names('Quests.uasset')
e = open('Quests.uexp', 'rb').read()
def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

PROP_TYPES = {'IntProperty','FloatProperty','BoolProperty','NameProperty','StrProperty','TextProperty',
              'StructProperty','ArrayProperty','EnumProperty','ByteProperty','ObjectProperty','SoftObjectProperty',
              'MapProperty','SetProperty'}

def is_prop(p):
    if p + 24 > len(e): return False
    ni, no = struct.unpack_from('<ii', e, p)
    ti, tn = struct.unpack_from('<ii', e, p + 8)
    if not (0 <= ni < len(names)) or not (0 <= ti < len(names)):
        return False
    return nm(ti) in PROP_TYPES

def read_ftext(p):
    flags = struct.unpack_from('<i', e, p)[0]; p += 4
    hist = e[p]; p += 1
    if hist != 0:
        return '', '', '', p
    def rf(p):
        l = struct.unpack_from('<i', e, p)[0]; p += 4
        if l == 0: return '', p
        if l < 0:
            n = -l
            s = e[p:p + n * 2].decode('utf-16le', 'replace').rstrip('\x00')
            p += n * 2
        else:
            s = e[p:p + l].decode('latin1').rstrip('\x00')
            p += l
        return s, p
    ns, p = rf(p)
    key, p = rf(p)
    src, p = rf(p)
    return ns, key, src, p

# 找第一个行起点：row FName 是数字字符串，后接合法属性标签
start = None
for k in range(0, min(len(e), 200000)):
    ni, no = struct.unpack_from('<ii', e, k)
    if 0 <= ni < len(names) and re.fullmatch(r'\d{4,5}', names[ni]) and is_prop(k + 8):
        start = k
        print('first row at', hex(k), 'row name', names[ni])
        break
if start is None:
    raise SystemExit('no row start found')

p = start
rows = []
errors = 0
while p + 8 <= len(e):
    ni, no = struct.unpack_from('<ii', e, p)
    rn = nm(ni)
    if not is_prop(p + 8):
        print('stop at', hex(p), 'row name', repr(rn))
        break
    cur = {'row': rn, 'props': {}}
    p += 8
    while p + 24 <= len(e):
        ni2, no2 = struct.unpack_from('<ii', e, p)
        ti, tn = struct.unpack_from('<ii', e, p + 8)
        size, aidx = struct.unpack_from('<ii', e, p + 16)
        name = nm(ni2); typ = nm(ti)
        if name == 'None':
            p += 8
            break
        if size < 0 or size > 4000000 or not (0 <= ni2 < len(names)) or not (0 <= ti < len(names)):
            print('bad prop at', hex(p), name, typ, size, 'row', rn)
            errors += 1
            p = len(e)
            break
        p3 = p + 24
        extra = 1; val = None
        if typ == 'StructProperty':
            sn = nm(struct.unpack_from('<i', e, p3)[0]); extra = 8 + 16 + 1; val = sn
        elif typ == 'BoolProperty':
            extra = 2; val = bool(e[p3])
        elif typ in ('EnumProperty', 'ByteProperty'):
            en = nm(struct.unpack_from('<i', e, p3)[0]); extra = 9
            # 枚举值 FName 在 p3+8
            val = (en, nm(struct.unpack_from('<i', e, p3 + 8)[0]))
        elif typ == 'ArrayProperty':
            inn = nm(struct.unpack_from('<i', e, p3)[0]); extra = 9
            val = (inn, size)
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', e, p3 + 1)[0]
        elif typ == 'FloatProperty':
            val = round(struct.unpack_from('<f', e, p3 + 1)[0], 4)
        elif typ == 'NameProperty':
            val = nm(struct.unpack_from('<i', e, p3 + 1)[0])
        elif typ == 'StrProperty':
            l = struct.unpack_from('<i', e, p3 + 1)[0]
            val = e[p3 + 5:p3 + 5 + l].decode('latin1', 'replace')
        elif typ == 'TextProperty':
            try:
                ns, key, src, _ = read_ftext(p3 + 1)
            except Exception:
                ns, key, src = '', '', ''
            val = {'ns': ns, 'key': key, 'src': src}
        elif typ in ('ObjectProperty', 'SoftObjectProperty'):
            val = 'obj'
        else:
            val = '?'
        cur['props'][name] = (typ, val, size, p3 + extra)
        p = p3 + extra + size
    rows.append(cur)

print('rows parsed', len(rows), 'errors', errors)
# 解析数组值：count + ints
def read_int_array(data_off, size):
    cnt = struct.unpack_from('<i', e, data_off)[0]
    if cnt <= 0 or cnt * 4 + 4 > size:
        return []
    return list(struct.unpack_from('<%di' % cnt, e, data_off + 4))

out = {}
for r in rows:
    pr = r['props']
    qid = pr.get('QuestId', (None, None))[1]
    if not isinstance(qid, int):
        continue
    owner = pr.get('OwnerQuestId', (None, 0))[1]
    nmv = pr.get('MapName', (None, None))[1]
    cf = pr.get('ClassFlag', (None, (None, None)))[1]
    cfval = cf[1] if isinstance(cf, tuple) else None
    name = pr.get('Name', (None, None))[1]
    nametxt = name['src'] if isinstance(name, dict) else ''
    namekey = name['key'] if isinstance(name, dict) else ''
    req = pr.get('RequestNPCIds')
    reqids = []
    if req:
        try:
            reqids = read_int_array(req[3], req[2])
        except Exception:
            reqids = []
    dv = pr.get('Descript', (None, None))[1]
    desc = dv['src'] if isinstance(dv, dict) else ''
    out[qid] = {
        'row': r['row'], 'owner': owner, 'map': nmv, 'class': cfval,
        'name': nametxt, 'namekey': namekey, 'desc': desc, 'req': reqids,
    }

print('quests', len(out))
for q in (11297, 11302, 11303, 12091, 12282):
    print(q, out.get(q))
json.dump(out, open('questdb.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('saved questdb.json')
