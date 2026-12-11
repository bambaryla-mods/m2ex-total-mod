"""Add armour-upgrade tiers to the 26 mixed units + give every model they use a poland texture group.
 - soldiers block gets `armour N { ... }` pools built from each constituent's armour_ug_models
 - `armour_ug_levels` line added (tiers N must be < its length); no armour_ug_models line
 - missing upgrade models imported from SS6bkp (merc/slave/poland groups); existing models get a poland group
usage: python gen_ug.py [--apply] [--restore]"""
import sys, re, os, shutil, glob, hashlib, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F2)
sys.path.insert(1, F)
from edu import *
from mdb import MDB
import angspecs
SS = BASE + r'\SS6.3\data'; BKP = BASE + r'\SS6bkp\data'
FILES = {'edu': SS + r'\export_descr_unit.txt', 'mdb': SS + r'\unit_models\battle_models.modeldb'}
SNAP = F2 + r'\snap_angmar_ug'; ADDED = SNAP + r'\added.txt'
APPLY = '--apply' in sys.argv
CRLF = '\r\n'
if '--restore' in sys.argv:
    for k, p in FILES.items():
        if os.path.exists(SNAP + '\\' + k): shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    if os.path.exists(ADDED):
        for l in open(ADDED, encoding='utf-8').read().split('\n'):
            if l and os.path.exists(l): os.remove(l)
    sys.exit(0)

def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
db, bk = MDB('SS6.3'), MDB('SS6bkp')
st, su = load_units('SS6.3'); S = {n: b for n, s, e, b in su}
bt, bu = load_units('SS6bkp'); K = {n: b for n, s, e, b in bu}
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))

def models_of(b):
    sd = field(b, 'soldier').split(',')[0].strip()
    ug = csv(field(b, 'armour_ug_models'))
    return ug if ug else [sd]

plans = []   # (spec, SRC, tiers[list of lists], levels)
for specs, SRC in ((angspecs.SPECS, S),):
    for sp in specs:
        parts = [(p, models_of(SRC[p]), csv(field(SRC[p], 'armour_ug_levels'))) for p in sp['parts']]
        best = max(parts, key=lambda x: (len(x[2]), x[0] == sp['base']))
        levels = best[2] if best[2] else ['0']
        T = len(levels)
        # a base-first ordering so the sprite of tier 0 stays the base unit's
        order = sorted(parts, key=lambda x: 0 if x[0] == sp['base'] else 1)
        tiers = []
        for k in range(T):
            pool = []
            for p, ml, lv in order:
                m = ml[min(k, len(ml) - 1)]
                if m.lower() not in [x.lower() for x in pool]: pool.append(m)
            tiers.append(pool)
        plans.append((sp, SRC, tiers, levels))

# ---- which models are needed / missing ----
all_models = collections.OrderedDict()
for sp, SRC, tiers, levels in plans:
    for pool in tiers:
        for m in pool: all_models[m.lower()] = m
    all_models[models_of(SRC[sp['skel']])[0].lower()] = models_of(SRC[sp['skel']])[0]
missing = [m for m in all_models if not db.has(m)]
print('models in all tiers:', len(all_models), '| to import from SS6bkp:', len(missing))
bad = [m for m in missing if not bk.has(m)]
if bad: raise SystemExit('not in SS6bkp either: %s' % bad)

# mounts of mixed units
mt = open(SS + r'\descr_mount.txt', 'rb').read().decode('cp1252')
mount_models = set()
for blk in re.split(r'(?m)^(?=type\s)', mt):
    m = re.match(r'type\s+(mixed [^\r\n;]*?)\s*(;.*)?\r?\n', blk)
    if m:
        body = re.search(r'models\s*\{([^}]*)\}', blk)
        if body:
            for x in re.split(r'\s+', body.group(1).replace('skeleton', ' ')): 
                if x.strip(): mount_models.add(x.strip().lower())
print('mixed mount models:', sorted(mount_models))
ensure_models = [m for m in list(all_models) if db.has(m)]
NEED = ['portugal']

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
def refactor(block, need):
    groups = groups_of(block)
    for c in sorted(groups, reverse=True):
        g = groups[c]; entries = {n: block[k + 1:span_end(block, k)] for k, n in g}; first = entries[g[0][1]]; new = []
        for f in need:
            body = entries.get(f) or entries.get('merc') or first; new += ['%d %s ' % (len(f), f)] + body
        block = block[:g[0][0]] + new + block[span_end(block, g[-1][0]):]; block[c] = '%d ' % len(need)
    return block
def normalize(block):
    out = []
    for l in block:
        m = re.match(r'^(\d+) (.*)$', l.rstrip())
        if m and '/' in m.group(2) and int(m.group(1)) <= len(m.group(2)):
            n = int(m.group(1)); path, tail = m.group(2)[:n], m.group(2)[n:].split()
            if path.lower().endswith('.mesh'):
                out.append('%d %s %s ' % (n, path, ' '.join(tail)) if tail else l.rstrip() + ' '); continue
            keep = tail[:1] if path.lower().endswith('.texture') else []
            out.append('%d %s%s ' % (n, path, (' ' + ' '.join(keep)) if keep else '')); out += tail[len(keep):]
        else: out.append(l.rstrip() + ' ')
    return out

new_blocks, copy_jobs = [], []
for m in missing:
    b = refactor(normalize(list(bk.block(m))), NEED)
    b = [l.replace('EN_pplate_hospitaller', 'SS_pplate_hospitaller') for l in b]
    new_blocks.append(b)
    for l in b:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            src = BKP + '\\' + p.replace('/', '\\'); dst = SS + '\\' + p.replace('/', '\\')
            if os.path.exists(dst) or ('data/' + p.lower()) in packs: continue
            if os.path.exists(src): copy_jobs.append((src, dst))
            else: print('  WARNING asset missing everywhere:', p)
copy_jobs = list(dict.fromkeys(copy_jobs))
print('import blocks:', len(new_blocks), '| asset files to copy:', len(copy_jobs))

# ---- EDU rewrite ----
edu = open(FILES['edu'], 'rb').read().decode('cp1252')
nchg = 0
for sp, SRC, tiers, levels in plans:
    m = re.search(r'(?m)^type\s+' + re.escape(sp['name']) + r'\s*\r?$', edu)
    assert m, sp['name']
    nx = re.search(r'(?m)^type\s', edu[m.end():]); end = m.end() + nx.start() if nx else len(edu)
    blk = edu[m.start():end]
    sm = re.search(r'(?ms)^soldiers\s+([^\r\n]*)\r?\n\{\r?\n(.*?)\r?\n\}\r?\n', blk)
    assert sm, sp['name']
    NL = '\r\n' if '\r\n' in sm.group(0) else '\n'
    inner = sm.group(2)
    skel = re.search(r'skeleton\s+(\S+)', inner).group(1)
    default = tiers[0]
    new = ['soldiers         ' + sm.group(1), '{', '    skeleton  ' + skel, '    default', '    {'] + ['        ' + x for x in default] + ['    }']
    for k in range(1, len(tiers)):
        new += ['    armour %d' % k, '    {'] + ['        ' + x for x in tiers[k]] + ['    }']
    new += ['}']
    nb = blk[:sm.start()] + NL.join(new) + NL + blk[sm.end():]
    nb = re.sub(r'(?m)^armour_ug_levels[^\r\n]*\r?\n', '', nb); nb = re.sub(r'(?m)^armour_ug_models[^\r\n]*\r?\n', '', nb)
    am = re.search(r'(?m)^attributes[^\r\n]*\r?\n', nb)
    nb = nb[:am.end()] + 'armour_ug_levels ' + ', '.join(levels) + NL + nb[am.end():]
    edu = edu[:m.start()] + nb + edu[end:]; nchg += 1
    print('%s %-38s levels=%-16s tiers=%d  pool sizes=%s' % (sp['key'], sp['disp'], ','.join(levels), len(tiers), [len(t) for t in tiers]))
if not APPLY:
    print('models getting poland groups:', len(ensure_models)); print('[DRY RUN]'); sys.exit(0)

os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
added = []
for s_, d_ in copy_jobs:
    os.makedirs(os.path.dirname(d_), exist_ok=True); shutil.copy(s_, d_); added.append(d_)
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m) for m in dict.fromkeys(ensure_models)), reverse=True)
ng = 0
for i, j, m in targets:
    blk, a = ensure(t[i:j], NEED)
    if a: t[i:j] = blk; ng += 1
for b in new_blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + len(new_blocks)) + txt[mm.end(2):]
open(FILES['mdb'], 'wb').write(txt.encode('latin-1'))
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(ADDED, 'w', encoding='utf-8').write('\n'.join(added))
print('APPLIED: units %d, models got poland group %d, models imported %d, assets %d' % (nchg, ng, len(new_blocks), len(copy_jobs)))
