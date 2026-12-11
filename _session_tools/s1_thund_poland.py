import re, sys, os, shutil
from texhelp import *
from mdb import *
D = BASE + r'\SS6.3\data'; EDU = D + r'\export_descr_unit.txt'; EDB = D + r'\export_descr_buildings.txt'
MDBP = D + r'\unit_models\battle_models.modeldb'; MERC = D + r'\world\maps\campaign\imperial_campaign\descr_mercenaries.txt'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_thund'
FIL = {'edu': EDU, 'edb': EDB, 'mdb': MDBP, 'merc': MERC}
if '--restore' in sys.argv:
    for k, p in FIL.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit(0)
edu = open(EDU, 'rb').read().decode('cp1252')
m = re.search(r'(?m)^type\s+Thunderers[ \t]*\r?$', edu); nx = re.search(r'(?m)^type\s', edu[m.end():]); end = m.end() + nx.start()
blk = edu[m.start():end]
blk = re.sub(r'(?m)^(ownership\s+)[^\r\n]*', lambda x: x.group(1) + 'poland', blk, 1)
if 'mercenary_unit' not in blk: blk = re.sub(r'(?m)^(attributes\s+[^\r\n]*?)(\s*)(\r?)$', lambda x: x.group(1) + ', mercenary_unit' + x.group(3), blk, 1)
edu = edu[:m.start()] + blk + edu[end:]
edb = open(EDB, 'rb').read().decode('cp1252')
lines = edb.split('\r\n'); kept = [l for l in lines if not re.search(r'recruit_pool\s+"Thunderers"', l)]
print('EDB lines removed:', len(lines) - len(kept))
db = MDB('SS6.3'); t = list(db.t)
models = ['thunderers', 'thunderers_ug1', 'thunderers_ug2', 'thunderers_ug3']
targets = sorted(((db.rng[x][0], db.rng[x][1] if db.rng[x][1] is not None else len(t), x) for x in models), reverse=True)
na = 0
for i, j, x in targets:
    b2, a = ensure(t[i:j], ['merc', 'slave', 'poland'])
    if a: t[i:j] = b2; na += a
print('texture groups added:', na)
mc = open(MERC, 'rb').read().decode('cp1252')
ent = '\tunit Thunderers\t\t\texp 1 cost 3000 replenish 0.03 - 0.09 max 1 initial 0 religions { polish }'
for pool in ('Poland', 'Poland_Baltic'):
    mm = re.search(r'(?m)^pool\s+' + pool + r'[ \t]*\r?\n[^\r\n]*regions[^\r\n]*\r?\n', mc)
    nl = '\r\n' if '\r\n' in mm.group(0) else '\n'
    mc = mc[:mm.end()] + ent + nl + mc[mm.end():]
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    for k, p in FIL.items():
        if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
    open(EDU, 'wb').write(edu.encode('cp1252')); open(EDB, 'wb').write('\r\n'.join(kept).encode('cp1252'))
    open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1')); open(MERC, 'wb').write(mc.encode('cp1252')); print('APPLIED')
else: print('[DRY RUN]')
