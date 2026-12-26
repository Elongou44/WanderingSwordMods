import struct, re
import parse_maps as pm

names = pm.load_names('Maps.uasset')
e = open('Maps.uexp', 'rb').read()

def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

def read_ftext(p):
    # flags(4) + hist(1) + namespace/key/source (Base history)
    flags = struct.unpack_from('<i', e, p)[0]; p += 4
    hist = e[p]; p += 1
    if hist != 0:
        return '', '', '', p
    def rf(p):
        l = struct.unpack_from('<i', e, p)[0]; p += 4
        if l == 0:
            return '', p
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
            try:
                ns, key, src, _ = read_ftext(p3 + 1)
            except Exception:
                ns, key, src = '', '', ''
            val = {'ns': ns, 'key': key, 'src': src}
        elif typ in ('ObjectProperty', 'SoftObjectProperty'):
            val = 'obj'
        else:
            val = '?'
        cur['props'][name] = (typ, val)
        p = p3 + extra + size
    rows.append(cur)

print('rows parsed', len(rows))
print('first rows:', [(r['row'], r['props'].get('MapName'), r['props'].get('ViewName')) for r in rows[:8]])
# 输出 MapName(LV_xx) -> ViewName source
mp = {}
for r in rows:
    pr = r['props']
    mn = pr.get('MapName')
    vn = pr.get('ViewName')
    if mn and vn and isinstance(vn[1], dict):
        lv = mn[1]
        if isinstance(lv, str) and lv.startswith('LV_'):
            mp[lv] = vn[1]['src']
# P7 is the interior stage of 少林寺后殿; the table's short ViewName 少林后殿
# would otherwise split the same location into two overlay groups.
mp['LV_ShaoLinSi_P7'] = '少林寺后殿'
print('map count', len(mp))
for k in ['LV_20_P', 'LV_WuDang_P', 'LV_World', 'LV_00_P', 'LV_LinChang_P', 'LV_25_P']:
    print(' ', k, '->', mp.get(k))
import json
json.dump(mp, open('mapnames.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('saved mapnames.json')
