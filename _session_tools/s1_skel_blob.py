import struct, re, sys
B = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods'
def read_idx(mod):
    d = B + '\\' + mod + r'\data\animations'
    idx = open(d + r'\skeletons.idx', 'rb').read()
    cnt = struct.unpack('<I', idx[16:20])[0]
    p = 20
    recs = []
    for i in range(cnt):
        nl, off, size = struct.unpack('<III', idx[p:p + 12])
        name = idx[p + 12:p + 12 + nl].split(b'\x00')[0].decode('latin-1')
        recs.append((name, off, size))
        p += 12 + nl
    return d, idx, cnt, recs, p
for mod in ('SS6.3', 'BOTETv3'):
    d, idx, cnt, recs, end = read_idx(mod)
    dat = open(d + r'\skeletons.dat', 'rb').read()
    tot = sum(r[2] for r in recs)
    print(mod, 'records', cnt, 'parsed to', end, 'of', len(idx), '| dat size', len(dat), '| sum sizes+20', tot + 20, '| last end', max(r[1] + r[2] for r in recs))
    names = {r[0].lower(): r for r in recs}
    if mod == 'BOTETv3':
        for nm in ('warhammer_dwarf_musket_fast', 'warhammer_dwarf_mace_fast', 'warhammer_orc_scale1.2_double_axe_slow', 'mtw2_musket_primary'):
            r = names.get(nm)
            print(' ', nm, r)
            if r:
                blob = dat[r[1]:r[1] + r[2]]
                strs = re.findall(rb'[A-Za-z_][A-Za-z0-9_./\\-]{5,}', blob)
                print('    blob', len(blob), 'bytes; head', ' '.join('%02x' % x for x in blob[:48]))
                print('    strings:', len(strs), [s.decode() for s in strs[:14]])
    else:
        r = names.get('mtw2_swordsman')
        blob = dat[r[1]:r[1] + r[2]]
        strs = re.findall(rb'[A-Za-z_][A-Za-z0-9_./\\-]{5,}', blob)
        print(' mtw2_swordsman blob', len(blob), 'strings', len(strs), [s.decode() for s in strs[:14]])
