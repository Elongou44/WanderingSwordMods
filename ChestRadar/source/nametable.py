import struct

def parse(d, no, nc):
    entries=[]; p=no
    for i in range(nc):
        l=struct.unpack_from('<i',d,p)[0]; p+=4
        if l<0:
            ln=-l; raw=d[p:p+ln*2]; p+=ln*2
            s=raw.decode('utf-16le','replace').rstrip('\x00')
        else:
            raw=d[p:p+l]; p+=l
            s=raw.decode('latin1').rstrip('\x00')
        hash4=d[p:p+4]; p+=4
        entries.append([s, l<0, hash4])
    return entries, p

def serialize(entries):
    out=bytearray()
    for s, wide, hash4 in entries:
        if wide:
            b=(s+'\x00').encode('utf-16le')
            out+=struct.pack('<i',-(len(s)+1))+b
        else:
            b=(s+'\x00').encode('latin1')
            out+=struct.pack('<i',len(b))+b
        out+=hash4
    return bytes(out)

def find(d):
    nc=struct.unpack_from('<i',d,0x29)[0]
    no=struct.unpack_from('<i',d,0x2d)[0]
    return nc,no
