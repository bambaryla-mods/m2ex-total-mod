"""Merge BOTET skeletons (+ the animation clips they reference) into SS6.3's compiled animation DB.
usage: python anim_merge.py [--apply] [--restore]"""
import sys, os, re, shutil, struct, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from animdb import PackIdx, SkelIdx, B
SSA = B + r'\SS6.3\data\animations'
BOA = B + r'\BOTETv3\data\animations'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_anim_undead'
GEN = ['pack.dat', 'pack.idx', 'skeletons.dat', 'skeletons.idx', 'aninterp.cache']
WANT = ['botet_ushabti_axe','botet_ushabti_bow_string','botet_wizard_primary','botet_wizard_vamp','general_2hswordsman','mtw2_ghol_fast_dualwield','mtw2_halberd_secondary_skeleton','mtw2_hr_shortbowman_string','mtw2_mace_skeleton','mtw2_shade_javelin','mtw2_shade_javelin_primary','mtw2_shade_knife_primary','mtw2_shade_knifeman','mtw2_spear_skeleton','mtw2_zomb','mtw2_zomb_2h_axe','mtw2_zomb_bomb','mtw2_zomb_bomb_primary','mtw2_zomb_pistol','mtw2_zombgun','warhammer_halberd_primary','warhammer_halberd_secondary','warhammer_musket_rest','warhammer_swordmaster']
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for f in GEN:
        s = SNAP + '\\' + f
        if os.path.exists(s):
            shutil.copy(s, SSA + '\\' + f); print('restored', f)
    sys.exit(0)

bs = SkelIdx(BOA + r'\skeletons.idx')
ss = SkelIdx(SSA + r'\skeletons.idx')
bp = PackIdx(BOA + r'\pack.idx')
sp = PackIdx(SSA + r'\pack.idx')
b_by = {r['name'].rstrip(b'\x00').decode('latin-1').lower(): r for r in bs.recs}
s_names = {r['name'].rstrip(b'\x00').decode('latin-1').lower() for r in ss.recs}
bp_by = {r['name'].decode('latin-1').lower(): r for r in bp.recs}
sp_names = {r['name'].decode('latin-1').lower() for r in sp.recs}
bdat = open(BOA + r'\skeletons.dat', 'rb')
new_skel = []
refs = collections.OrderedDict()
for w in WANT:
    r = b_by[w.lower()]
    bdat.seek(r['off']); blob = bdat.read(r['size'])
    paths = [m.decode('latin-1') for m in re.findall(rb'mods/[\x20-\x7e]*?\.[a-z]{2,4}(?=[\x00-\x1f]|[^\x20-\x7e])', blob)]
    # robust: any printable run starting with mods/
    paths = [m.decode('latin-1') for m in re.findall(rb'mods/[\x21-\x7e]+', blob)]
    for p in paths:
        refs.setdefault(p, set()).add(w)
    exts = collections.Counter(p.rsplit('.', 1)[-1].lower() for p in refs)
    print('%-42s blob %6d bytes | animation refs: %d unique so far' % (w, r['size'], len(refs)), dict(exts))
    new_skel.append((r, blob))
missing = [p for p in refs if p.lower() not in bp_by]
print('refs missing from BOTET pack.idx:', len(missing), missing[:5])
already = [p for p in refs if p.lower() in sp_names]
need = [p for p in refs if p.lower() in bp_by and p.lower() not in sp_names]
print('clips needed:', len(refs), '| already in SS6.3 DB:', len(already), '| to append:', len(need), '| bytes:', sum(bp_by[p.lower()]['size'] for p in need))
print('skeleton names already in SS6.3:', [w for w in WANT if w.lower() in s_names])
# weapon skeletons used by the models must exist in SS6.3
for w in ('mtw2_mace_primary', 'mtw2_spear_primary', 'fs_test_shield', 'mtw2_fast_shortbowman_string', 'mtw2_fast_spear', 'mtw2_bowman_primary'):
    print('  weapon skeleton', w, 'in SS6.3:', w in s_names)
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for f in GEN:
    if os.path.exists(SSA + '\\' + f) and not os.path.exists(SNAP + '\\' + f):
        shutil.copy(SSA + '\\' + f, SNAP + '\\' + f)
# --- pack.dat / pack.idx ---
dat_size = os.path.getsize(SSA + r'\pack.dat')
bpd = open(BOA + r'\pack.dat', 'rb')
with open(SSA + r'\pack.dat', 'ab') as out:
    pos = dat_size
    for p in need:
        r = bp_by[p.lower()]
        bpd.seek(r['off']); chunk = bpd.read(r['size'])
        assert len(chunk) == r['size']
        out.write(chunk)
        sp.recs.append(dict(A=r['A'], off=pos, size=r['size'], flt=r['flt'], five=r['five'], name=r['name']))
        pos += r['size']
open(SSA + r'\pack.idx', 'wb').write(sp.dump())
# --- skeletons ---
sdat_size = os.path.getsize(SSA + r'\skeletons.dat')
with open(SSA + r'\skeletons.dat', 'ab') as out:
    pos = sdat_size
    for r, blob in new_skel:
        out.write(blob)
        ss.recs.append(dict(off=pos, size=len(blob), name=r['name']))
        pos += len(blob)
ss.recs.sort(key=lambda r: r['name'].rstrip(b'\x00'))
open(SSA + r'\skeletons.idx', 'wb').write(ss.dump())
# the .dat headers carry the record count too; the game reports "corrupt" if it disagrees with the .idx
for dat, n in (('pack.dat', len(sp.recs)), ('skeletons.dat', len(ss.recs))):
    with open(SSA + '\\' + dat, 'r+b') as fh:
        fh.seek(16); fh.write(struct.pack('<I', n))
# the interpolation cache is derived data; remove so the game rebuilds it for the merged DB
if os.path.exists(SSA + r'\aninterp.cache'):
    os.remove(SSA + r'\aninterp.cache')
print('APPLIED: pack.dat %d -> %d bytes, +%d clips, +%d skeletons; aninterp.cache removed (backup kept)' % (dat_size, os.path.getsize(SSA + r'\pack.dat'), len(need), len(new_skel)))
