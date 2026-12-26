import struct

d = open('save0_raw.bin', 'rb').read()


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


p = 0x477
n = 0
while p < len(d) and n < 200:
    n += 1
    start = p
    name, p = read_fstring(p)
    if name in ('None', ''):
        print('END at', hex(start), 'next bytes', d[p:p + 32].hex(' '))
        break
    typ, p = read_fstring(p)
    size = struct.unpack_from('<i', d, p)[0]; p += 4
    aidx = struct.unpack_from('<i', d, p)[0]; p += 4
    extra = ''
    if typ == 'StructProperty':
        sn, p = read_fstring(p)
        p += 16  # guid
        extra = 'struct=' + sn
    elif typ == 'ArrayProperty':
        inn, p = read_fstring(p)
        extra = 'inner=' + inn
    elif typ == 'MapProperty':
        inn, p = read_fstring(p)
        vn, p = read_fstring(p)
        extra = 'key=' + inn + ' val=' + vn
    elif typ == 'BoolProperty':
        extra = 'bool=%d' % d[p]
    elif typ == 'ByteProperty':
        en, p = read_fstring(p)
        extra = 'enum=' + en
    elif typ == 'EnumProperty':
        en, p = read_fstring(p)
        extra = 'enum=' + en
    elif typ == 'SetProperty':
        inn, p = read_fstring(p)
        extra = 'inner=' + inn
    hasguid = d[p]; p += 1
    print('%-28s %-18s size=%-8d aidx=%d %s val@%s' % (name, typ, size, aidx, extra, hex(p)))
    p += size
print('stopped at', hex(p), 'file len', hex(len(d)))
