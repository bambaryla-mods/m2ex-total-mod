"""2026-11-17 (user): SS6.3 gunners jiggle while aiming; 1648's don't. Swap 1648's versions of 7 MTW2_Musket clips into
SS6.3's compiled animation pack: attack_missile_hold (the aim loop: 3 frames in SS6.3, 21 in 1648), attack_missile_reload,
attack_missile_reload_extended, stand_a_turn_90_cw/ccw, step_left/right.
SS6.3's pack.idx records keep their names (the skeleton blobs reference them by name); only the clip data + the record's
header fields change. Same-size clips are overwritten in place, others are appended to pack.dat and the record repointed.
Every skeleton that references these clips changes with it (MTW2_Musket, MTW2_Fast_Musket, warhammer_musket_rest).
usage: python anim_musket_1648.py [--apply] [--restore]      snapshot: data/_backup_anim_musket_1648_2026-11-17"""
import sys, os, shutil
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from animdb import PackIdx, B
SSA = B + r'\SS6.3\data\animations'
YA = B + r'\1648_2\data\animations'
SNAP = B + r'\SS6.3\data\_backup_anim_musket_1648_2026-11-17'
GEN = ['pack.dat', 'pack.idx', 'aninterp.cache']
CLIPS = ['attack_missile_hold', 'attack_missile_reload', 'attack_missile_reload_extended', 'stand_a_turn_90_ccw',
         'stand_a_turn_90_cw', 'step_left', 'step_right']
if '--restore' in sys.argv:
    for f in GEN:
        if os.path.exists(SNAP + '\\' + f):
            shutil.copy(SNAP + '\\' + f, SSA + '\\' + f); print('restored', f)
    sys.exit(0)
APPLY = '--apply' in sys.argv
norm = lambda r: r['name'].decode('latin-1').lower().split('/data/', 1)[1]
yp, sp = PackIdx(YA + r'\pack.idx'), PackIdx(SSA + r'\pack.idx')
y_by = {norm(r): r for r in yp.recs}
ypd = open(YA + r'\pack.dat', 'rb')
plan = []
for c in CLIPS:
    k = 'animations/mtw2_musket/mtw2_musket_%s.cas' % c
    y = y_by[k]; ypd.seek(y['off']); chunk = ypd.read(y['size']); assert len(chunk) == y['size']
    targets = [r for r in sp.recs if norm(r) == k]
    assert targets, k
    for r in targets:
        plan.append((r, y, chunk))
        print(f"{c:32} {r['size']:6} -> {y['size']:6} bytes, frames {r['five'][:2].hex()} -> {y['five'][:2].hex()}"
              f"  {'in place' if r['size'] == y['size'] else 'append'}   ({r['name'].decode()})")
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for f in GEN:
    if os.path.exists(SSA + '\\' + f) and not os.path.exists(SNAP + '\\' + f):
        shutil.copy(SSA + '\\' + f, SNAP + '\\' + f)
with open(SSA + r'\pack.dat', 'r+b') as out:
    for r, y, chunk in plan:
        if r['size'] == len(chunk):
            out.seek(r['off'])
        else:
            out.seek(0, 2); r['off'] = out.tell()
        out.write(chunk)
        r['size'], r['flt'], r['five'] = len(chunk), y['flt'], y['five']
open(SSA + r'\pack.idx', 'wb').write(sp.dump())
if os.path.exists(SSA + r'\aninterp.cache'):
    os.remove(SSA + r'\aninterp.cache')
print('APPLIED %d clip records; aninterp.cache removed; snapshot in %s' % (len(plan), SNAP))
