"""Merge the 1648 flag-bearer skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB.
2026-11-16: needed by the imported 1648 flaggers (modeldb y1648_flagger_*), which animate on MTW2_Flagger.
usage: python anim_merge_1648.py [--apply] [--restore]
Same method as anim_merge_hell2.py (BOTET): append clips to pack.dat/idx and skeleton blobs to skeletons.dat/idx,
fix the record counts in the .dat headers, delete aninterp.cache (rebuilt by the game). Snapshot for --restore in SNAP."""
import sys, os, re, shutil, struct, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import PackIdx, SkelIdx, B
SSA = B + r'\SS6.3\data\animations'
YA = B + r'\1648_2\data\animations'
SNAP = B + r'\SS6.3\data\_backup_anim_1648_2026-11-16'
GEN = ['pack.dat', 'pack.idx', 'skeletons.dat', 'skeletons.idx', 'aninterp.cache']
WANT = ['MTW2_Flagger', 'MTW2_Flagger_Primary']
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for f in GEN:
        s = SNAP + '\\' + f
        if os.path.exists(s):
            shutil.copy(s, SSA + '\\' + f); print('restored', f)
    sys.exit(0)

ys, ss = SkelIdx(YA + r'\skeletons.idx'), SkelIdx(SSA + r'\skeletons.idx')
yp, sp = PackIdx(YA + r'\pack.idx'), PackIdx(SSA + r'\pack.idx')
y_by = {r['name'].rstrip(b'\x00').decode('latin-1').lower(): r for r in ys.recs}
s_names = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in ss.recs}
yp_by = {r['name'].decode('latin-1').lower(): r for r in yp.recs}
sp_names = {r['name'].decode('latin-1').lower() for r in sp.recs}
already = [w for w in WANT if w.lower() in s_names]
if already:
    print('already merged:', already); sys.exit(0)
ydat = open(YA + r'\skeletons.dat', 'rb')
new_skel, refs = [], collections.OrderedDict()
for w in WANT:
    r = y_by[w.lower()]
    ydat.seek(r['off']); blob = ydat.read(r['size'])
    for p in re.findall(rb'mods/[\x21-\x7e]+', blob):
        refs.setdefault(p.decode('latin-1'), set()).add(w)
    new_skel.append((r, blob))
missing = [p for p in refs if p.lower() not in yp_by]
need = [p for p in refs if p.lower() in yp_by and p.lower() not in sp_names]
print('refs', len(refs), '| missing from 1648 pack', len(missing), missing[:3], '| to append', len(need),
      '| bytes', sum(yp_by[p.lower()]['size'] for p in need))
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for f in GEN:
    if os.path.exists(SSA + '\\' + f) and not os.path.exists(SNAP + '\\' + f):
        shutil.copy(SSA + '\\' + f, SNAP + '\\' + f)
dat_size = os.path.getsize(SSA + r'\pack.dat')
ypd = open(YA + r'\pack.dat', 'rb')
with open(SSA + r'\pack.dat', 'ab') as out:
    pos = dat_size
    for p in need:
        r = yp_by[p.lower()]
        ypd.seek(r['off']); chunk = ypd.read(r['size'])
        assert len(chunk) == r['size']
        out.write(chunk)
        sp.recs.append(dict(A=r['A'], off=pos, size=r['size'], flt=r['flt'], five=r['five'], name=r['name']))
        pos += r['size']
open(SSA + r'\pack.idx', 'wb').write(sp.dump())
sdat_size = os.path.getsize(SSA + r'\skeletons.dat')
with open(SSA + r'\skeletons.dat', 'ab') as out:
    pos = sdat_size
    for r, blob in new_skel:
        out.write(blob)
        ss.recs.append(dict(off=pos, size=len(blob), name=r['name']))
        pos += len(blob)
ss.recs.sort(key=lambda r: r['name'].rstrip(b'\x00'))
open(SSA + r'\skeletons.idx', 'wb').write(ss.dump())
for dat, n in (('pack.dat', len(sp.recs)), ('skeletons.dat', len(ss.recs))):
    with open(SSA + '\\' + dat, 'r+b') as fh:
        fh.seek(16); fh.write(struct.pack('<I', n))
if os.path.exists(SSA + r'\aninterp.cache'):
    os.remove(SSA + r'\aninterp.cache')
print('APPLIED: +%d clips, +%d skeletons; aninterp.cache removed; snapshot in %s' % (len(need), len(new_skel), SNAP))
