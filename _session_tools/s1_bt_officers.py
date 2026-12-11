import sys, re, os, shutil
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from mdb import MDB
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\unit_models\battle_models.modeldb'
if not os.path.exists(F + r'\mdb_before_officers'):
    shutil.copy(P, F + r'\mdb_before_officers')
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
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]:
            hdrs.append((k, m.group(2)))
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
        missing = [f for f in facs if f not in have]
        if not missing: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]
        ins = []
        for f in missing: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0])
        block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(missing)); added += len(missing)
    return block, added
db = MDB('SS6.3'); t = list(db.t)
tot = 0
for m in sorted(('mordor_captain', 'mordor_captain_early_flag'), key=lambda x: -db.rng[x][0]):
    i, j = db.rng[m]; j = j if j is not None else len(t)
    blk, a = ensure(t[i:j], ['papal_states'])
    if a: t[i:j] = blk; tot += a
    print(m, '+%d faction entries' % a)
open(P, 'wb').write('\r\n'.join(t).encode('latin-1'))
db2 = MDB('SS6.3')
print({m: db2.info(m)['factions'] for m in ('mordor_captain', 'mordor_captain_early_flag')}, '| blocks', len(db2.hdr))
