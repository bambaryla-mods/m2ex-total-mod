import sys, re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from animdb import SkelIdx
from mdb import MDB
SSA = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\animations'
si = SkelIdx(SSA + r'\skeletons.idx')
names = [r['name'].rstrip(b'\x00').decode('latin-1') for r in si.recs]
low = {n.lower(): n for n in names}
fix = {}
for w in ('mtw2_musket_primary', 'mtw2_mace_primary', 'mtw2_sword_primary', 'fs_test_shield', 'warhammer_dwarf_musket_fast', 'warhammer_dwarf_mace_fast', 'warhammer_orc_scale1.2_double_axe_slow'):
    print('%-42s -> %s' % (w, low.get(w)))
    if low.get(w) and low[w] != w: fix[w] = low[w]
# the new blocks in the modeldb
db = MDB('SS6.3')
new = ['thunderers', 'thunderers_ug1', 'thunderers_ug2', 'thunderers_ug3', 'black_orcs']
t = list(db.t)
n = 0
for m in new:
    i, j = db.rng[m]
    j = j if j is not None else len(t)
    for k in range(i, j):
        for lo, ex in fix.items():
            mm = re.match(r'^(\d+) ' + re.escape(lo) + r'( ?\d*) ?$', t[k].rstrip())
            if mm and int(mm.group(1)) == len(lo):
                t[k] = '%d %s%s ' % (len(ex), ex, mm.group(2)); n += 1
print('lines changed:', n)
if '--apply' in sys.argv:
    open(db.__class__.__module__ and r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb', 'wb').write('\r\n'.join(t).encode('latin-1'))
    print('written')
    db2 = MDB('SS6.3')
    print('\n'.join(db2.block('thunderers')[-12:]))
    print('\n'.join(db2.block('black_orcs')[-10:]))
