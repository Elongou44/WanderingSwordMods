import struct, re, sys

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

def parse_table(uasset, uexp, row_prefix=None):
    names = load_names(uasset)
    e = open(uexp, 'rb').read()
    def nm(i):
        return names[i] if 0 <= i < len(names) else '?%d' % i
    p = 0
    rows = []
    n = len(e)
    while p + 8 <= n:
        ni, num = struct.unpack_from('<ii', e, p)
        rn = nm(ni)
        if row_prefix and not rn.startswith(row_prefix):
            print('stop at', hex(p), repr(rn)); break
        cur = {'row': rn, 'props': {}}
        p += 8
        while p + 24 <= n:
            ni2, no2 = struct.unpack_from('<ii', e, p)
            ti, tn = struct.unpack_from('<ii', e, p + 8)
            size, aidx = struct.unpack_from('<ii', e, p + 16)
            name = nm(ni2); typ = nm(ti)
            if name == 'None':
                p += 8
                break
            if size < 0 or size > 2000000 or not (0 <= ni2 < len(names)) or not (0 <= ti < len(names)):
                print('bad prop at', hex(p), repr(name), repr(typ), size)
                return rows, names
            p2 = p + 24
            extra = 1; val = None
            if typ == 'StructProperty':
                sn = nm(struct.unpack_from('<i', e, p2)[0]); extra = 8 + 16 + 1; val = 'struct=' + sn
            elif typ == 'BoolProperty':
                extra = 2; val = bool(e[p2])
            elif typ in ('EnumProperty', 'ByteProperty'):
                en = nm(struct.unpack_from('<i', e, p2)[0]); extra = 9; val = 'enum=' + en
            elif typ == 'ArrayProperty':
                inn = nm(struct.unpack_from('<i', e, p2)[0]); extra = 9; val = 'inner=' + inn
            elif typ == 'IntProperty':
                val = struct.unpack_from('<i', e, p2 + 1)[0]
            elif typ == 'FloatProperty':
                val = round(struct.unpack_from('<f', e, p2 + 1)[0], 3)
            elif typ == 'NameProperty':
                val = nm(struct.unpack_from('<i', e, p2 + 1)[0])
            elif typ == 'StrProperty':
                l = struct.unpack_from('<i', e, p2 + 1)[0]
                val = e[p2 + 5:p2 + 5 + l].decode('latin1', 'replace')
            elif typ == 'TextProperty':
                raw = e[p2 + 1:p2 + 1 + size]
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
            p = p2 + extra + size
        rows.append(cur)
    return rows, names

if __name__ == '__main__':
    rows, names = parse_table('Maps.uasset', 'Maps.uexp', 'LV_')
    print('rows', len(rows))
    for r in rows:
        pr = r['props']
        if r['row'] in ('LV_20_P', 'LV_WuDang_P', 'LV_World', 'LV_00_P', 'LV_LinChang_P'):
            print('FOUND', r['row'], {k: pr.get(k) for k in ('MapId', 'MapName', 'ViewName', 'WorldMapType')})
    print('--- first 5 rows ---')
    for r in rows[:5]:
        print(r['row'], {k: v for k, v in r['props'].items()})
