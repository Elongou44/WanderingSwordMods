import struct
import re

d = open('save0_raw.bin', 'rb').read()
print('magic', d[:4], 'len', len(d))
off = 4
savever = struct.unpack_from('<i', d, off)[0]; off += 4
pkgver = struct.unpack_from('<i', d, off)[0]; off += 4
print('savever', savever, 'pkgver', pkgver)
# custom versions
cnt = struct.unpack_from('<i', d, off)[0]; off += 4
print('custom versions', cnt)
for i in range(cnt):
    off += 20
# savegame class name FString
ln = struct.unpack_from('<i', d, off)[0]; off += 4
cls = d[off:off + ln].decode('latin1').rstrip('\x00'); off += ln
print('class', cls, 'prop start', hex(off))


def read_fstring(p):
    l = struct.unpack_from('<i', d, p)[0]
    p += 4
    if l == 0:
        return '', p
    if l < 0:
        n = -l
        s = d[p:p + n * 2].decode('utf-16le', errors='replace').rstrip('\x00')
        return s, p + n * 2
    s = d[p:p + l].decode('latin1', errors='replace').rstrip('\x00')
    return s, p + l


def parse_props(p, end, depth=0, limit=200):
    out = []
    n = 0
    while p < end and n < limit:
        n += 1
        start = p
        name, p = read_fstring(p)
        if name == 'None' or name == '':
            out.append(('END', hex(start)))
            break
        typ, p = read_fstring(p)
        size = struct.unpack_from('<i', d, p)[0]; p += 4
        aidx = struct.unpack_from('<i', d, p)[0]; p += 4
        extra = ''
        val = None
        if typ == 'StructProperty':
            sn, p = read_fstring(p)
            extra = 'struct=' + sn
            # value
            if size <= 4000:
                val = d[p:p + size]
        elif typ == 'ArrayProperty':
            inn, p = read_fstring(p)
            extra = 'inner=' + inn
        elif typ == 'BoolProperty':
            val = d[p]; p += 1
        elif typ == 'ByteProperty':
            en, p = read_fstring(p)
            extra = 'enum=' + en
        elif typ == 'EnumProperty':
            en, p = read_fstring(p)
            extra = 'enum=' + en
        elif typ == 'IntProperty':
            val = struct.unpack_from('<i', d, p)[0]
        elif typ == 'FloatProperty':
            val = struct.unpack_from('<f', d, p)[0]
        elif typ == 'NameProperty':
            val, _ = read_fstring(p)
        elif typ == 'StrProperty':
            val, _ = read_fstring(p)
        elif typ == 'MapProperty':
            inn, p = read_fstring(p)
            vn, p = read_fstring(p)
            extra = 'key=' + inn + ' val=' + vn
        # value bytes
        if typ not in ('BoolProperty',):
            if typ == 'StructProperty':
                p += size
            elif typ in ('ArrayProperty', 'MapProperty', 'StrProperty', 'NameProperty', 'IntProperty', 'FloatProperty', 'ByteProperty', 'EnumProperty'):
                p += size
            else:
                p += size
        # has guid byte
        hasguid = d[p]; p += 1
        out.append((name, typ, size, extra, val if not isinstance(val, bytes) else val[:40].hex(), hex(start)))
    return out, p


props, pend = parse_props(off, len(d), limit=80)
for pr in props:
    print(pr)
print('parsed until', hex(pend))
