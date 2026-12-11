"""Make ownership of moors/norway/hungary dwarf-only. usage: python dwarf_ownership.py [--apply] [--restore]"""
import sys, re, os, shutil, json
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
SS = BASE + r'\SS6.3\data'
EDU, MDBP = SS + r'\export_descr_unit.txt', SS + r'\unit_models\battle_models.modeldb'
SNAP = F + r'\snap_own'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in (('edu', EDU), ('mdb', MDBP)):
        if os.path.exists(SNAP + '\\' + k):
            shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit(0)
FACS = ('moors', 'norway', 'hungary')
# dwarf units: everything ported from D&C (owned by at least one dwarf faction in D&C) plus these existing ones
EXISTING_DWARF = {'Iron Guard', 'Dragonslayers', 'Dwarf Ballista', 'Dwarf Catapult', 'Dale Cavalry', 'cog', 'holk', 'caravel', 'tdp_ferry'}
OLD_TA_DWARVES = {'Miners', 'Dwarven Halberdmen', 'Dwarven Warriors', 'Clan Warriors', 'Dwarven Pikemen', 'Iron Crossbowmen', 'Axethrowers',
                  'Axemen of Erebor', 'Khazad Guard', 'Noble Bodyguards', 'Noble Bodyguards 1', 'Dwarven Wanderers', 'Mattocks Iron', 'Gundabad Hammers'}
plan = json.load(open(F + r'\dw_plan.json'))
text, units = load_units('SS6.3')
dt, du = load_units('Divide_and_Conquer')
dc_dw = {n.split(';')[0].strip() for n, s, e, b in du if any(f in [x.strip() for x in (field(b, 'ownership') or '').split(',')] for f in FACS)}
ported = {n for n, s, e, b in units if n in dc_dw} | EXISTING_DWARF
GIVE = {'Dwarf Ballista': ['norway', 'hungary'], 'Dwarf Catapult': ['norway', 'hungary'], 'cog': ['norway'], 'holk': ['norway'], 'caravel': ['norway']}
changes = {}
out = text
for n, s, e, b in sorted(units, key=lambda x: -x[1]):
    m = re.search(r'(?m)^(ownership\s+)(.*?)\s*$', b)
    if not m:
        continue
    owners = [x.strip() for x in m.group(2).split(',') if x.strip()]
    new = list(owners)
    if n in ported:
        for g in GIVE.get(n, []):
            if g not in new: new.append(g)
    else:
        new = [o for o in new if o not in ('norway', 'hungary')]
        if n in OLD_TA_DWARVES:
            new = [o for o in new if o != 'moors']
    if new != owners:
        if not new:
            new = ['slave']   # keep a valid ownership line for now-unowned units
        changes[n] = (owners, new)
        nb = b[:m.start()] + m.group(1) + ', '.join(new) + b[m.end():]
        out = out[:s] + nb + out[e:]
print('units with ownership changes:', len(changes))
ex_dw = [n for n in changes if n in OLD_TA_DWARVES]
print(' old TA dwarves losing moors:', len(ex_dw))
print(' non-dwarf units losing norway/hungary:', sum(1 for n in changes if n not in OLD_TA_DWARVES and n not in ported))
for n, (a, b) in list(changes.items())[:6]:
    print('   %-28s %s -> %s' % (n, ','.join(a), ','.join(b)))
# model groups: every model of a unit owned by a dwarf faction must have a texture group for that faction
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')

def bare(l):
    return re.match(r'^\d+\s*$', l) is not None

def span_end(b, i):
    j = i + 1
    while j < len(b) and not bare(b[j]) and re.search(r'[./]', b[j]):
        j += 1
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
        while c >= 0 and not bare(block[c]):
            c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups

def ensure(block, facs):
    groups = groups_of(block)
    added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]
        have = {n for _, n in g}
        missing = [f for f in facs if f not in have]
        if not missing:
            continue
        k0 = g[0][0]
        clone = block[k0:span_end(block, k0)]
        ins = []
        for f in missing:
            ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0])
        block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(missing))
        added += len(missing)
    return block, added

def owned_models(unit_text):
    need = {}
    for n, s, e, b in load_units_from_text(unit_text):
        own_ = [x.strip() for x in (field(b, 'ownership') or '').split(',')]
        fs = [f for f in FACS if f in own_]
        if not fs:
            continue
        ms = []
        sd = field(b, 'soldier')
        if sd: ms.append(sd.split(',')[0].strip())
        ms += [l.split()[1] for l in b.split('\r\n') if l.startswith('officer') and len(l.split()) > 1]
        ms += [x.strip() for x in (field(b, 'armour_ug_models') or '').split(',') if x.strip()]
        for m in ms:
            need.setdefault(m.lower(), set()).update(fs)
    return need

def load_units_from_text(tx):
    idx = [m.start() for m in re.finditer(r'(?m)^type\s', tx)]
    res = []
    for i, s in enumerate(idx):
        e = idx[i + 1] if i + 1 < len(idx) else len(tx)
        blk = tx[s:e]
        res.append((re.match(r'type\s+(.+?)\s*$', blk.split('\n')[0]).group(1), s, e, blk))
    return res

need = owned_models(out)
db = MDB('SS6.3')
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m) for m in need if db.has(m)), reverse=True)
nmod = nfac = 0
for i, j2, m in targets:
    blk, a = ensure(t[i:j2], sorted(need[m]))
    if a:
        t[i:j2] = blk; nmod += 1; nfac += a
print('models needing faction groups:', nmod, '(+%d group entries)' % nfac, '| models referenced but missing from modeldb:', [m for m in need if not db.has(m)][:5])
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
for k, p in (('edu', EDU), ('mdb', MDBP)):
    if not os.path.exists(SNAP + '\\' + k):
        shutil.copy(p, SNAP + '\\' + k)
open(EDU, 'wb').write(out.encode('cp1252'))
open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1'))
print('APPLIED')
