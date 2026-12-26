import struct, re
import parse_maps as pm

names = pm.load_names('Maps.uasset')
e = open('Maps.uexp', 'rb').read()
NONE = [i for i, n in enumerate(names) if n == 'None'][0]

def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

def is_prop(p):
    if p + 24 > len(e):
        return False
    ni, no = struct.unpack_from('<ii', e, p)
    ti, tn = struct.unpack_from('<ii', e, p + 8)
    size, aidx = struct.unpack_from('<ii', e, p + 16)
    if not (0 <= ni < len(names)) or not (0 <= ti < len(names)):
        return False
    typ = nm(ti)
    return typ in ('IntProperty', 'FloatProperty', 'BoolProperty', 'NameProperty', 'StrProperty',
                   'TextProperty', 'StructProperty', 'ArrayProperty', 'EnumProperty', 'ByteProperty',
                   'ObjectProperty', 'SoftObjectProperty', 'MapProperty', 'SetProperty')

p = 0x6b
rows = []
while p + 8 <= len(e):
    ni, num = struct.unpack_from('<ii', e, p)
    rn = nm(ni)
    p2 = p + 8
    if not is_prop(p2):
        print('stop at', hex(p), 'row?', repr(rn))
        break
    cur = {'row': rn, 'props': {}}
    p = p2
    while p + 24 <= len(e):
        ni2, no2 = struct.unpack_from('<ii', e, p)
        ti, tn = struct.unpack_from('<ii', e, p + 8)
        size, aidx = struct.unpack_from('<ii', e, p + 16)
        name = nm(ni2); typ = nm(ti)
        if name == 'None':
            p += 8
            break
        if size < 0 or size > 2000000 or not (0 <= ni2 < len(names)) or not (0 <= ti < len(names)):
            print('bad prop', hex(p), name, typ, size)
            p = len(e)
            break
        p3 = p + 24
        extra = 1; val = None
        if typ == 'StructProperty':
            sn = nm(struct.unpack_from('<i', e, p3)[0]); extra = 8 + 16 + 1; val = 'struct=' + sn
        elif typ == 'BoolProperty':
            extra = 2; val = bool(e[p3])
        elif typ in ('EnumProperty', 'ByteProperty'):
            en = nm(struct.unpack_from('<i', e, p3)[0]); extra = 9; val = 'enum=' + en
        elif typ == 'ArrayProperty':
            inn = nm(struct.unpack_from('<i', e, p3)[0]); extra = 9; val = 'inner=' + inn
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', e, p3 + 1)[0]
        elif typ == 'FloatProperty':
            val = round(struct.unpack_from('<f', e, p3 + 1)[0], 3)
        elif typ == 'NameProperty':
            val = nm(struct.unpack_from('<i', e, p3 + 1)[0])
        elif typ == 'StrProperty':
            l = struct.unpack_from('<i', e, p3 + 1)[0]
            val = e[p3 + 5:p3 + 5 + l].decode('latin1', 'replace')
        elif typ == 'TextProperty':
            raw = e[p3 + 1:p3 + 1 + size]
            best = ''
            for mm in re.finditer(rb'(?:[\x20-\x7e]\x00|[\x00-\xff][\x4e-\x9f])+', raw):
                try:
                    s = mm.group().decode('utf-16le', 'ignore')
                except Exception:
                    continue
                s = ''.join(ch for ch in s if ch.isprintable())
                if len(s) > len(best):
                    best = s
            val = best
        elif typ in ('ObjectProperty', 'SoftObjectProperty'):
            val = 'obj'
        else:
            val = '?'
        cur['props'][name] = (typ, val)
        p = p3 + extra + size
    rows.append(cur)

print('rows parsed', len(rows))
print('row name sample', [r['row'] for r in rows[:10]])
print('row name sample tail', [r['row'] for r in rows[-10:]])
lv = [r for r in rows if r['row'].startswith('LV_')]
print('LV rows', len(lv))
for r in rows:
    if r['row'] in ('LV_20_P', 'LV_WuDang_P', 'LV_World', 'LV_00_P', 'LV_LinChang_P', '9'):
        pr = r['props']
        print('FOUND', r['row'], {k: pr.get(k) for k in ('MapId', 'MapName', 'ViewName', 'WorldMapType', 'GHDesc')})
