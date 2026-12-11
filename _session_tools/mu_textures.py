"""Audit + fix: every battle model used by an aragon-owned unit must have an `aragon` texture group (else invisible units).
Models checked: soldier, officers, armour_ug_models, mount models (descr_mount), per unit with `aragon` in its ownership.
Missing groups are cloned from the model's first existing group (the same method as da_mounts_fix.py).
usage: python da_textures.py [--apply] [--restore]   (backup: snap_mu_textures)"""
import os, re, shutil, sys, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
MDBP = D + r'\unit_models\battle_models.modeldb'
SNAP = F2 + r'\snap_mu_textures\battle_models.modeldb'
if '--restore' in sys.argv:
    shutil.copy(SNAP, MDBP); print('restored'); sys.exit()
FAC = 'kwarezm'
edu = open(D + r'\export_descr_unit.txt', 'rb').read().decode('cp1252')
mount_txt = open(D + r'\descr_mount.txt', 'rb').read().decode('cp1252')
def mount_models(name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n(.*?)(?=^type\s|\Z)', mount_txt)
    if not m: return []
    body = m.group(2)
    mm = re.search(r'(?m)^model\s+(\S+)', body)
    if mm: return [mm.group(1)]
    mm = re.search(r'models\s*\{(.*?)\}', body, re.S)
    return [x for x in re.split(r'\s+', mm.group(1).replace('skeleton', ' ')) if x] if mm else []
db = MDB('SS6.3')
need = collections.OrderedDict()      # model(lower) -> (name, set(units))
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\r?\n(.*?)(?=^type\s|\Z)', edu):
    unit, blk = m.group(1).strip(), m.group(2)
    own = re.search(r'(?m)^ownership\s+([^\r\n]*)', blk)
    if not own or FAC not in [x.strip() for x in own.group(1).split(',')]: continue
    models = []
    s = re.search(r'(?m)^soldier\s+([^,\r\n]+)', blk)
    if s: models.append(s.group(1).strip())
    models += re.findall(r'(?m)^officer\s+(\S+)', blk)
    ug = re.search(r'(?m)^armour_ug_models\s+([^\r\n]+)', blk)
    if ug: models += [x.strip() for x in ug.group(1).split(',') if x.strip()]
    mt = re.search(r'(?m)^mount\s+([^\r\n;]+)', blk)
    if mt: models += mount_models(mt.group(1).strip())
    for mod in models:
        need.setdefault(mod.lower(), (mod, set()))[1].add(unit)
        # soldiers blocks (mixed units) list their models inside braces
    sb = re.search(r'(?ms)^soldiers\s+[^\r\n]*\r?\n\{(.*?)^\}', blk)
    if sb:
        for mod in re.findall(r'(?m)^\s+([A-Za-z_0-9\-]+)\s*$', sb.group(1)):
            if mod not in ('default', 'skeleton') and not mod.startswith('armour'):
                need.setdefault(mod.lower(), (mod, set()))[1].add(unit)
missing, ok, absent = [], 0, []
for lm, (mod, units) in need.items():
    if not db.has(mod): absent.append((mod, sorted(units))); continue
    if FAC in db.info(mod)['factions']: ok += 1
    else: missing.append((mod, sorted(units), db.info(mod)['factions']))
print('aragon-owned units: models checked %d | already have an aragon group: %d | MISSING: %d | not in modeldb: %d' % (len(need), ok, len(missing), len(absent)))
for mod, units, f in missing: print('  MISSING %-34s used by %-3d unit(s) e.g. %s | groups %s' % (mod, len(units), units[:2], f))
for mod, units in absent: print('  not in modeldb:', mod, units[:2])

HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b_, i):
    j = i + 1
    while j < len(b_) and not bare(b_[j]) and re.search(r'[./]', b_[j]): j += 1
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
ONLY = None
for a_ in sys.argv:
    if a_.startswith('--only='): ONLY = {x.lower() for x in a_[7:].split(',')}
if ONLY is not None: missing = [x for x in missing if x[0].lower() in ONLY]
t = list(db.t)
FACN = {'turks','moors','slave','merc','aztecs','kwarezm','aragon','sicily','england','papal_states','hre','france','portugal','poland','byzantium','scotland','teutonic_order','denmark','milan','normans','saxons','venice','spain'}
for m_, _, _ in missing:
    i_, j_ = db.rng[m_.lower()]; b_ = t[i_:j_ if j_ is not None else len(t)]
    for k_, l_ in enumerate(b_[:-1]):
        mm_ = HDR_RE.match(l_)
        if mm_ and mm_.group(2) in FACN and int(mm_.group(1)) == len(mm_.group(2)) and re.match(r'^0(\s+0)?\s*$', b_[k_ + 1].strip()):
            raise SystemExit('EMPTY GROUP in model ' + m_ + ': patch by hand, not with ensure()')
tg = sorted(((db.rng[m.lower()][0], db.rng[m.lower()][1] if db.rng[m.lower()][1] is not None else len(t), m) for m, _, _ in missing), reverse=True)
tot = 0
for i, j, m in tg:
    blk, a = ensure(t[i:j], [FAC]); tot += a
    if a: t[i:j] = blk
print('groups to add:', tot)
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(MDBP, SNAP)
open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1'))
print('APPLIED')
