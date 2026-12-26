import struct
import re

d = open('Quests.uasset', 'rb').read()
off = 8
leg3, ue4, lic = struct.unpack_from('<iii', d, off)
off += 12
nc = struct.unpack_from('<i', d, off)[0]
off += 4 + nc * 20
total = struct.unpack_from('<i', d, off)[0]
off += 4
flen = struct.unpack_from('<i', d, off)[0]
off += 4 + flen
flags = struct.unpack_from('<I', d, off)[0]
off += 4
namecount, nameoff = struct.unpack_from('<ii', d, off)
p = nameoff
names = []
for i in range(namecount):
    l = struct.unpack_from('<i', d, p)[0]
    p += 4
    if l < 0:
        n = -l
        s = d[p:p + n * 2].decode('utf-16le', errors='replace').rstrip('\x00')
        p += n * 2
    else:
        s = d[p:p + l].decode('latin1').rstrip('\x00')
        p += l
    names.append(s)
    p += 4

e = open('Quests.uexp', 'rb').read()


def nm(i):
    return names[i] if 0 <= i < len(names) else '?%d' % i


def ftext(raw):
    # raw = FText serialized bytes; try to pull utf16 chinese and key
    key = ''
    m = re.search(rb'(\d+)\x00\x00\x00(1\d{4}_[A-Za-z0-9_]+)\x00', raw)
    if m:
        key = m.group(2).decode('latin1')
    # find longest utf-16le readable run
    best = ''
    for mm in re.finditer(rb'(?:[\x20-\x7e\x00]\x00|[\x00-\xff][\x4e-\x9f])+', raw):
        try:
            s = mm.group().decode('utf-16le', errors='ignore')
        except Exception:
            continue
        s = ''.join(ch for ch in s if ch.isprintable())
        if len(s) > len(best):
            best = s
    return key, best


def parse(pos, limit=8000):
    p = pos + 8
    end = pos + limit
    res = []
    while p < end:
        ni, no = struct.unpack_from('<ii', e, p)
        ti, tn = struct.unpack_from('<ii', e, p + 8)
        size, aidx = struct.unpack_from('<ii', e, p + 16)
        name = nm(ni)
        typ = nm(ti)
        if name == 'None':
            res.append(('__END__', hex(p)))
            break
        if size < 0 or size > 2000000 or not (0 <= ni < len(names)) or not (0 <= ti < len(names)):
            res.append(('__BAD__', hex(p), ni, ti, size))
            break
        p2 = p + 24
        extra = 1
        val = ''
        if typ == 'StructProperty':
            sn = nm(struct.unpack_from('<i', e, p2)[0])
            extra = 8 + 16 + 1
            val = 'struct=' + sn
        elif typ == 'BoolProperty':
            extra = 2
            val = bool(e[p2])
        elif typ in ('EnumProperty', 'ByteProperty'):
            en = nm(struct.unpack_from('<i', e, p2)[0])
            extra = 9
            val = 'enum=' + en
        elif typ == 'ArrayProperty':
            inn = nm(struct.unpack_from('<i', e, p2)[0])
            extra = 9
            val = 'inner=' + inn
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', e, p2 + 1)[0]
        elif typ == 'FloatProperty':
            val = round(struct.unpack_from('<f', e, p2 + 1)[0], 4)
        elif typ == 'NameProperty':
            val = nm(struct.unpack_from('<i', e, p2 + 1)[0])
        elif typ == 'StrProperty':
            l = struct.unpack_from('<i', e, p2 + 1)[0]
            val = e[p2 + 5:p2 + 5 + l].decode('latin1', errors='replace')
        elif typ == 'TextProperty':
            raw = e[p2 + 1:p2 + 1 + size]
            key, txt = ftext(raw)
            val = key + ' :: ' + txt[:60]
        else:
            val = '?'
        res.append((name, typ, size, val))
        p = p2 + extra + size
    return res


for qid, pos in [('11297', 0xb26a7f), ('11302', 0xb2e523), ('11303', 0xb2f923)]:
    print('=' * 25, qid, hex(pos))
    for r in parse(pos):
        print('  ', r)
