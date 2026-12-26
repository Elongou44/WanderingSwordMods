import struct, re, json
import parse_maps as pm

names = pm.load_names('Maps.uasset')
e = open('Maps.uexp', 'rb').read()

def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

PROP_TYPES = {'IntProperty','FloatProperty','BoolProperty','NameProperty','StrProperty','TextProperty',
              'StructProperty','ArrayProperty','EnumProperty','ByteProperty','ObjectProperty','SoftObjectProperty'}

def is_prop(p):
    if p + 24 > len(e):
        return False
    ni, no = struct.unpack_from('<ii', e, p)
    ti, tn = struct.unpack_from('<ii', e, p + 8)
    if not (0 <= ni < len(names)) or not (0 <= ti < len(names)):
        return False
    return nm(ti) in PROP_TYPES

p = 0x6b
out = {}
while p + 8 <= len(e):
    ni, no = struct.unpack_from('<ii', e, p)
    rn = nm(ni)
    if not is_prop(p + 8):
        break
    p += 8
    props = {}
    while p + 24 <= len(e):
        ni2, no2 = struct.unpack_from('<ii', e, p)
        ti, tn = struct.unpack_from('<ii', e, p + 8)
        size, aidx = struct.unpack_from('<ii', e, p + 16)
        name, typ = nm(ni2), nm(ti)
        if name == 'None':
            p += 8
            break
        if size < 0 or size > 2000000 or not (0 <= ni2 < len(names)) or not (0 <= ti < len(names)):
            p = len(e)
            break
        p3 = p + 24
        extra = 1
        val = None
        if typ == 'StructProperty':
            extra = 8 + 16 + 1
        elif typ == 'BoolProperty':
            extra = 2
        elif typ in ('EnumProperty', 'ByteProperty', 'ArrayProperty'):
            extra = 9
        elif typ == 'FloatProperty':
            val = struct.unpack_from('<f', e, p3 + 1)[0]
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', e, p3 + 1)[0]
        elif typ == 'NameProperty':
            val = nm(struct.unpack_from('<i', e, p3 + 1)[0])
        props[name] = val
        p = p3 + extra + size
    lv = props.get('MapName')
    x, y = props.get('WorldMapPosX'), props.get('WorldMapPosY')
    if isinstance(lv, str) and lv.startswith('LV_') and isinstance(x, float) and isinstance(y, float):
        if x != 0 or y != 0:
            out[lv] = (round(x, 1), round(y, 1))

print('maps with position', len(out))
for k in ('LV_20_P', 'LV_26_P', 'LV_39_P', 'LV_World', 'LV_WuDang_P'):
    print(' ', k, out.get(k))
json.dump(out, open('mappos.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('saved mappos.json')
