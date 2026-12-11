import struct, re, os, collections
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def parse(mod):
    d = B + '\\' + mod + r'\data\animations'
    idx = open(d + r'\pack.idx', 'rb').read()
    cnt = struct.unpack('<I', idx[16:20])[0]
    starts = [m.start() for m in re.finditer(rb'mods/', idx)]
    recs = []
    for i, a in enumerate(starts):
        e = idx.index(b'\x00', a)
        A, Bv, Cv = struct.unpack('<III', idx[e + 1:e + 13])
        blk_end = starts[i + 1] - 5 if i + 1 < len(starts) else len(idx)
        recs.append(dict(path=idx[a:e].decode('latin-1'), A=A, off=Bv, size=Cv, raw=(a - 5, blk_end), pstart=a, e=e))
    return d, idx, cnt, recs
for mod in ('SS6.3', 'BOTETv3'):
    d, idx, cnt, recs = parse(mod)
    dat = open(d + r'\pack.dat', 'rb')
    dsz = os.path.getsize(d + r'\pack.dat')
    srt = sorted(recs, key=lambda r: r['off'])
    gaps = overlaps = 0
    pos = 0
    first_gap = None
    for r in srt:
        if r['off'] < pos: overlaps += 1
        elif r['off'] > pos:
            gaps += 1
            if first_gap is None: first_gap = (pos, r['off'])
        pos = max(pos, r['off'] + r['size'])
    print('=====', mod, 'records', len(recs), '| header count', cnt, '| dat', dsz, '| regions end at', pos, '| overlaps', overlaps, '| gaps', gaps, first_gap)
    print('  raw block length distribution (min,max):', min(r['raw'][1] - r['raw'][0] for r in recs), max(r['raw'][1] - r['raw'][0] for r in recs))
    print('  header (36 bytes):', ' '.join('%02x' % x for x in idx[:36]))
    for r in srt[:3]:
        dat.seek(r['off']); head = dat.read(24)
        print('  data head @%d size %d: %s | %s' % (r['off'], r['size'], ' '.join('%02x' % x for x in head), re.sub(rb'[^\x20-\x7e]', b'.', head).decode()))
    # check the path of duplicates
    c = collections.Counter(r['path'].lower() for r in recs)
    print('  duplicate paths:', sum(1 for v in c.values() if v > 1))
