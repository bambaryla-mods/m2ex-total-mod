"""Hand patch for dol_amroth_squire_officer: add ONE aragon group to each of its two texture sets (the generic ensure() mistakes the empty
`slave` group's `0` line for a count line and corrupts the model -> startup crash).
usage: python da_squire_fix.py [--apply]   (backup: snap_da_squire\\battle_models.modeldb, restore = copy it back)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_da_squire\battle_models.modeldb'
db = MDB('SS6.3'); t = list(db.t)
i, j = db.rng['dol_amroth_squire_officer']
b = t[i:j]
assert b[0].startswith('25 dol_amroth_squire_officer') and b[3].strip() == '3' and b[13].strip() == '3', 'unexpected layout (already patched?)'
assert not any(l.strip() == '7 aragon' for l in b), 'already has an aragon group'
set1 = ['%d aragon ' % 6] + b[5:7]          # clone of the sicily group body (diff, norm)
set2 = ['%d aragon ' % 6] + b[15:17]
# keep the exact text of the clone lines, only the header differs ('6 sicily' -> '6 aragon')
assert b[4].strip() == '6 sicily' and b[14].strip() == '6 sicily'
set1 = [b[4].replace('sicily', 'aragon')] + b[5:7]
set2 = [b[14].replace('sicily', 'aragon')] + b[15:17]
new = b[:3] + ['4 '] + b[4:13] + set1 + ['4 '] + b[14:23] + set2 + b[23:]
# new indexes: set 1 groups at 4..12 (sicily, slave, merc) then aragon; second count line follows
print('lines %d -> %d' % (len(b), len(new)))
for k, l in enumerate(new[:34]): print('%3d | %s' % (k, l.rstrip()[:110]))
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
t[i:j] = new
open(P, 'wb').write('\r\n'.join(t).encode('latin-1'))
print('APPLIED')
