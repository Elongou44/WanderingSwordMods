import struct
exec(open('parse_quests_full.py', encoding='utf-8').read().split("print('rows parsed'")[0])

def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i

rows_by = {r['row']: r for r in rows}

def read_ftext(p):
    p += 4
    h = e[p]; p += 1
    if h != 0:
        return ''
    def rf(p):
        l = struct.unpack_from('<i', e, p)[0]; p += 4
        if l == 0: return '', p
        if l < 0:
            n = -l
            return e[p:p+n*2].decode('utf-16le', 'replace').rstrip('\x00'), p + n*2
        return e[p:p+l].decode('latin1').rstrip('\x00'), p + l
    a, p = rf(p); b, p = rf(p); c, p = rf(p)
    return c

def parse_props(p, end, depth=0):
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
            val_start = p2 + 8 + 16 + 1
            val, _ = parse_props(val_start, p2 + size, depth + 1)
            extra = 8 + 16 + 1
            val = {'struct': sname, 'fields': val}
        elif typ == 'BoolProperty':
            extra = 2; val = bool(e[p2])
        elif typ in ('EnumProperty', 'ByteProperty'):
            en = nm(struct.unpack_from('<i', e, p2)[0]); extra = 9
            val = (en, nm(struct.unpack_from('<i', e, p2 + 8)[0]))
        elif typ == 'ArrayProperty':
            inn = nm(struct.unpack_from('<i', e, p2)[0]); extra = 9
            cnt = struct.unpack_from('<i', e, p2 + 9)[0]
            arr = []
            ap = p2 + 9 + 4
            for _ in range(min(cnt, 5)):
                if ap + 24 > p2 + size: break
                sub, np_ = parse_props(ap, p2 + size, depth + 1)
                arr.append(sub)
                if np_ <= ap: break
                ap = np_
            val = (inn, arr)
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
            val = read_ftext(p2 + 1)
        out[name] = (typ, val)
        p = p2 + extra + size
    return out, p

for qid in ('12091', '11601', '11298', '12376'):
    r = rows_by[qid]
    pr = r['props']
    print('==', qid, pr.get('Name', (None, {}))[1].get('src', '')[:20])
    for key in ('RequestRequirements', 'FinishingRequirements'):
        if key not in pr: continue
        typ, val, size, off = pr[key]
        cnt = struct.unpack_from('<i', e, off)[0]
        print(' ', key, 'size', size, 'count', cnt)
        p = off + 4
        for i in range(min(cnt, 3)):
            props, p = parse_props(p, off + size)
            print('   item', i, props)
