import struct, re, os
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def parse(mod):
    d = B + '\\' + mod + r'\data\animations'
    idx = open(d + r'\pack.idx', 'rb').read()
    dat_size = os.path.getsize(d + r'\pack.dat')
    cnt = struct.unpack('<I', idx[16:20])[0]
    starts = [m.start() for m in re.finditer(rb'mods/', idx)]
    assert len(starts) == cnt, (len(starts), cnt)
    recs = []
    for i, a in enumerate(starts):
        e = idx.index(b'\x00', a)
        path = idx[a:e].decode('latin-1')
        tail = idx[e + 1:e + 1 + 17].ljust(17, b'\x00')
        A, Bv, Cv = struct.unpack('<III', tail[:12])
        flt = struct.unpack('<f', tail[12:16])[0]
        recs.append((path, A, Bv, Cv, flt, a, e))
    return idx, dat_size, recs
for mod in ('SS6.3', 'BOTETv3'):
    idx, dsz, recs = parse(mod)
    print('=====', mod, 'records', len(recs), 'dat size', dsz)
    for r in recs[:5]:
        print('  len(path)=%d A=%d B=%d C=%d f=%.2f | %s' % (len(r[0]), r[1], r[2], r[3], r[4], r[0][-40:]))
    Bs = [r[2] for r in recs]
    print('  B monotonic increasing:', all(Bs[i] < Bs[i + 1] for i in range(len(Bs) - 1)), '| max B', max(Bs), 'min', min(Bs))
    As = [r[1] for r in recs]
    print('  A vs len(path)-prefix? sample diffs:', [r[1] - len(r[0]) for r in recs[:6]])
    # test: B offset, size = next B - B
    tot = sum(Bs[i + 1] - Bs[i] for i in range(len(Bs) - 1)) + (dsz - Bs[-1])
    print('  dat coverage if B=offset: last B', Bs[-1], 'dat', dsz, 'remaining', dsz - Bs[-1])
    print('  float values:', sorted(set(round(r[4], 2) for r in recs))[:5])
    # tail after last record
    last = recs[-1]
    print('  bytes after last record:', len(idx) - (last[6] + 1 + 17), ' | idx total', len(idx))
