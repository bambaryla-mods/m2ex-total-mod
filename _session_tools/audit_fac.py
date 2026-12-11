"""Generic audit for a faction slot after a pull: (1) every battle model used by a unit owned by <slot> has a <slot> texture group (clone of the first
non-empty group; empty groups are NEVER cloned: modeldb crash rule), (2) every owned unit has its unit card + unit_info card in ui\\units\\<slot> / ui\\unit_info\\<slot>.
usage: python audit_fac.py <slot> [--apply] [--restore]   (backups: snap_audit_<slot>)"""
import os, re, shutil, sys, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FAC = sys.argv[1]
DONOR = {'jerusalem': 'hre', 'lithuania': 'hre', 'teutonic_order': 'england'}
MDBP = D + r'\unit_models\battle_models.modeldb'
SNAP = F2 + r'\snap_audit_' + FAC
LIST = SNAP + r'\added_cards.txt'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\battle_models.modeldb', MDBP)
    if os.path.exists(LIST):
        for l in open(LIST, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    print('restored'); sys.exit()
edu = open(D + r'\export_descr_unit.txt', 'rb').read().decode('cp1252')
mount_txt = open(D + r'\descr_mount.txt', 'rb').read().decode('cp1252')
def mount_models(name):
    m = re.search(r'(?ms)^type\s+' + re.escape(name) + r'\s*(;[^\r\n]*)?\r?\n(.*?)(?=^type\s|\Z)', mount_txt)
    if not m: return []
    mm = re.search(r'(?m)^model\s+(\S+)', m.group(2))
    if mm: return [mm.group(1)]
    mm = re.search(r'models\s*\{(.*?)\}', m.group(2), re.S)
    return [x for x in re.split(r'\s+', mm.group(1).replace('skeleton', ' ')) if x] if mm else []
db = MDB('SS6.3')
need = collections.OrderedDict(); units = []
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*\r?\n(.*?)(?=^type\s|\Z)', edu):
    unit, blk = m.group(1).strip(), m.group(2)
    own = re.search(r'(?m)^ownership\s+([^\r\n]*)', blk)
    if not own or FAC not in [x.strip() for x in own.group(1).split(',')]: continue
    dic = re.search(r'(?m)^dictionary\s+(\S+)', blk).group(1); units.append((unit, dic))
    models = []
    s = re.search(r'(?m)^soldier\s+([^,\r\n]+)', blk)
    if s: models.append(s.group(1).strip())
    models += re.findall(r'(?m)^officer\s+(\S+)', blk)
    ug = re.search(r'(?m)^armour_ug_models\s+([^\r\n]+)', blk)
    if ug: models += [x.strip() for x in ug.group(1).split(',') if x.strip()]
    mt = re.search(r'(?m)^mount\s+([^\r\n;]+)', blk)
    if mt: models += mount_models(mt.group(1).strip())
    sb = re.search(r'(?ms)^soldiers\s+[^\r\n]*\r?\n\{(.*?)^\}', blk)
    if sb: models += [x for x in re.findall(r'(?m)^\s+([A-Za-z_0-9\-]+)\s*$', sb.group(1)) if x not in ('default', 'skeleton') and not x.startswith('armour')]
    for mod in models: need.setdefault(mod.lower(), (mod, set()))[1].add(unit)
chars = open(D + r'\descr_character.txt', 'rb').read().decode('latin-1')                        # the faction's general / named-character battle models (descr_character.txt) need the slot's texture group too
for fb in re.split(r'(?m)^faction\s+', chars)[1:]:
    if fb.split()[0] == FAC:
        for mod in re.findall(r'(?m)^\s*battle_model\s+(\S+)', fb): need.setdefault(mod.lower(), (mod, set()))[1].add('(character)')
print('%s-owned units: %d, models used: %d' % (FAC, len(units), len(need)))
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
    groups = groups_of(block); added = 0; skipped = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}
        miss = [f for f in facs if f not in have]
        if not miss: continue
        clone = None
        order = sorted(g, key=lambda x: 0 if x[1] == DONOR.get(FAC) else 1)               # preferred donor group first (Reikland for the Imperium / Europa), else the first non-empty one
        for k0, _ in order:
            cl = block[k0:span_end(block, k0)]
            if len(cl) > 1: clone = cl; break
        if clone is None: skipped += 1; continue
        ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(miss)); added += len(miss)
    return block, added, skipped
missing, absent, ok = [], [], 0
for lm, (mod, us) in need.items():
    if not db.has(mod): absent.append(mod); continue
    if FAC in db.info(mod)['factions']: ok += 1
    else: missing.append(mod)
print('models with a %s group: %d | MISSING: %d %s | not in modeldb: %s' % (FAC, ok, len(missing), missing[:12], absent))
t = list(db.t); tg = sorted(((db.rng[m.lower()][0], db.rng[m.lower()][1] if db.rng[m.lower()][1] is not None else len(t), m) for m in missing), reverse=True)
tot = skip = 0
for i, j, m in tg:
    blk, a, sk = ensure(t[i:j], [FAC]); tot += a; skip += sk
    if a: t[i:j] = blk
print('texture groups to add:', tot, '| skipped (only empty groups):', skip)
# cards
PREF = ['sicily', 'byzantium', 'mercs', 'merc', 'poland', 'scotland', 'denmark', 'slave']
jobs = []
for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
    root = D + r'\ui\%s' % sub
    for u, dic in units:
        dst = os.path.join(root, FAC, pat % dic)
        if os.path.exists(dst): continue
        cands = [os.path.join(root, d, pat % dic) for d in PREF] + [os.path.join(root, d, pat % dic) for d in sorted(os.listdir(root))]
        jobs.append((u, sub, next((c for c in cands if os.path.exists(c)), None), dst))
print('cards missing: %d (no source: %s)' % (len(jobs), [(u, s) for u, s, src, d in jobs if not src]))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\battle_models.modeldb'): shutil.copy(MDBP, SNAP + r'\battle_models.modeldb')
if tot: open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1'))
added = []
for u, sub, src, dst in jobs:
    if not src: continue
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst); added.append(dst)
open(LIST, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: %d groups, %d cards' % (tot, len(added)))
