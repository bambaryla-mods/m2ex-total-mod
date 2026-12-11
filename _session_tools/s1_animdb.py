"""Parser/writer for M2TW(M2EX) compiled animation DB: pack.idx/pack.dat and skeletons.idx/skeletons.dat"""
import struct, os, re
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'

class PackIdx:
    def __init__(self, path):
        self.path = path
        raw = open(path, 'rb').read()
        self.magic = raw[:9]
        self.pad = raw[9:12]
        self.ver, self.count = struct.unpack('<II', raw[12:20])
        self.recs = []
        p = 20
        for i in range(self.count):
            A, off, size = struct.unpack('<III', raw[p:p + 12])
            flt = raw[p + 12:p + 16]
            five = raw[p + 16:p + 21]
            e = raw.index(b'\x00', p + 21)
            name = raw[p + 21:e]
            self.recs.append(dict(A=A, off=off, size=size, flt=flt, five=five, name=name))
            p = e + 1
        self.end = p
        self.total = len(raw)

    def dump(self):
        out = [self.magic + self.pad + struct.pack('<II', self.ver, len(self.recs))]
        for r in self.recs:
            out.append(struct.pack('<III', r['A'], r['off'], r['size']) + r['flt'] + r['five'] + r['name'] + b'\x00')
        return b''.join(out)

class SkelIdx:
    def __init__(self, path):
        raw = open(path, 'rb').read()
        self.head = raw[:16]
        self.count = struct.unpack('<I', raw[16:20])[0]
        self.recs = []
        p = 20
        for i in range(self.count):
            nl, off, size = struct.unpack('<III', raw[p:p + 12])
            name = raw[p + 12:p + 12 + nl]
            self.recs.append(dict(off=off, size=size, name=name))
            p += 12 + nl
        self.end = p
        self.total = len(raw)

    def dump(self):
        out = [self.head + struct.pack('<I', len(self.recs))]
        for r in self.recs:
            out.append(struct.pack('<III', len(r['name']), r['off'], r['size']) + r['name'])
        return b''.join(out)

if __name__ == '__main__':
    for mod in ('SS6.3', 'BOTETv3'):
        d = B + '\\' + mod + r'\data\animations'
        pi = PackIdx(d + r'\pack.idx')
        dsz = os.path.getsize(d + r'\pack.dat')
        print('=====', mod, 'pack.idx: parsed', len(pi.recs), 'recs, end', pi.end, 'of', pi.total, '| roundtrip equal:', pi.dump() == open(d + r'\pack.idx', 'rb').read())
        srt = sorted(pi.recs, key=lambda r: r['off'])
        pos = 20; ok = True
        for r in srt:
            if r['off'] != pos: ok = False; print('   gap/overlap at', pos, '->', r['off']); break
            pos += r['size']
        print('   data tiles file exactly:', ok, '| sum end', pos, 'dat size', dsz)
        print('   A == len(name)+10 for all:', all(r['A'] == len(r['name']) + 10 for r in pi.recs))
        names = [r['name'].decode('latin-1') for r in pi.recs]
        print('   sorted by lower():', names == sorted(names, key=lambda s: s.lower()), '| by ascii:', names == sorted(names))
        print('   five-byte values:', sorted(set(r['five'].hex() for r in pi.recs))[:6], '... distinct', len(set(r['five'] for r in pi.recs)))
        si = SkelIdx(d + r'\skeletons.idx')
        sd = os.path.getsize(d + r'\skeletons.dat')
        s2 = sorted(si.recs, key=lambda r: r['off']); pos = 20; ok2 = True
        for r in s2:
            if r['off'] != pos: ok2 = False; break
            pos += r['size']
        sn = [r['name'].rstrip(b'\x00').decode('latin-1') for r in si.recs]
        print('   skeletons.idx: parsed', len(si.recs), 'end', si.end, 'of', si.total, '| roundtrip', si.dump() == open(d + r'\skeletons.idx', 'rb').read(), '| tiles dat:', ok2, pos, sd, '| sorted lower:', sn == sorted(sn, key=lambda s: s.lower()), '| ascii:', sn == sorted(sn))
