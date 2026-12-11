import sys, os, shutil, re, collections
from edu import *
from mdb import *
APPLY = '--apply' in sys.argv
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
MDBP = BASE + r'\SS6.3\data\unit_models\battle_models.modeldb'
SNAP = F + r'\snap_offtex'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\mdb', MDBP); print('restored'); sys.exit(0)
text, units = load_units('SS6.3')
db = MDB('SS6.3')
off = set()
for n, s, e, b in units:
    for l in b.splitlines():
        pass
off = {'northern_captain'}
allf = set()
allf = ['aztecs','byzantium','cumans','denmark','dunland','egypt','england','france','hre','hungary','milan','mongols','moors','normans','norway','papal_states','portugal','russia','saxons','scotland','sicily','spain','timurids','turks','venice','poland','merc','slave']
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
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m) for m in off if m in db.rng), reverse=True)
ng = 0; na = 0
for i, j, m in targets:
    blk, a = ensure(t[i:j], allf)
    if a: t[i:j] = blk; ng += 1; na += a
print('officer models:', len(off), 'changed:', ng, 'groups added:', na)
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\mdb'): shutil.copy(MDBP, SNAP + r'\mdb')
open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1')); print('APPLIED')

