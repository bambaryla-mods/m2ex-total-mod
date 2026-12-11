import os, re, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
import bkpspecs
from edu import *
D = BASE + r'\SS6.3\data'
db = MDB('SS6.3')
packs = set(l.strip().lower().replace('\\', '/') for l in open(D + r'\unit_models\pack_contents.txt', encoding='latin-1'))
_, bunits = load_units('SS6bkp')
BU = {n: b for n, s, e, b in bunits}
models = []
for s in bkpspecs.SPECS_BKP:
    for p in s['parts']:
        m = field(BU[p], 'soldier').split(',')[0].strip()
        if m.lower() not in models:
            models.append(m.lower())
models += ['bkp_' + m.lower() for v in bkpspecs.MOUNT_POOLS.values() for m in v]
models = list(dict.fromkeys(models))
bad = {}
for m in models:
    for l in db.block(m):
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if not mm:
            continue
        p = mm.group(2)[:int(mm.group(1))]
        disk = os.path.exists(D + '\\' + p.replace('/', '\\'))
        inpack = ('data/' + p.lower()) in packs
        if not disk and not inpack:
            bad.setdefault(p, set()).add(m)
for p, ms in sorted(bad.items()):
    print('MISSING (not on disk, not in packs):', p, '<-', sorted(ms))
print('checked', len(models), 'models;', len(bad), 'missing assets')
