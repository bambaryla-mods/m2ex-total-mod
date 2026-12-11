"""Give the existing SS6.3 mount models used by the new aragon cavalry an `aragon` texture group (clone of the first group).
usage: python da_mounts_fix.py [--apply] [--restore]"""
import sys, re, os, shutil
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_da_mounts\battle_models.modeldb'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit()
MODELS = ['mount_gondor_horse', 'northern_heavy_horse', 'northern_captain']
NEED = ['aragon']
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]): j += 1
    return j
def groups_of(block):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]: hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups
def ensure(block, facs):
    groups = groups_of(block); added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}
        miss = [f for f in facs if f not in have]
        if not miss: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]
        ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(miss)); added += len(miss)
    return block, added
db = MDB('SS6.3')
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m) for m in MODELS), reverse=True)
tot = 0
for i, j, m in targets:
    blk, a = ensure(t[i:j], NEED)
    print('%-24s groups before: %s | +%d entries' % (m, db.info(m)['factions'], a))
    if a: t[i:j] = blk; tot += a
if '--apply' in sys.argv:
    os.makedirs(os.path.dirname(SNAP), exist_ok=True)
    if not os.path.exists(SNAP): shutil.copy(P, SNAP)
    open(P, 'wb').write('\r\n'.join(t).encode('latin-1'))
    print('APPLIED', tot)
else:
    print('[DRY RUN]')
