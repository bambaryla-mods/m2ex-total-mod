import sys, re, os, json, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB, lp_tokens
dc = MDB('Divide_and_Conquer')
ss = MDB('SS6.3')
dt, du = load_units('Divide_and_Conquer')
D = {n: b for n, s, e, b in du}
def own(b):
    return [x.strip() for x in (field(b, 'ownership') or '').split(',')]
EXCLUDE = {'Northmen Archers', 'Dale Cavalry', 'Merchant Cavalry', 'Human Boat', 'Elven Boat', 'Dwarven Ballista', 'Dwarven Catapult'}
units = []
for fac in ('moors', 'norway', 'hungary'):
    for n, b in D.items():
        if fac in own(b) and n not in units and n not in EXCLUDE and field(b, 'category') in ('infantry', 'cavalry'):
            units.append(n)
def models_of(b):
    ms = []
    s = field(b, 'soldier')
    if s: ms.append(s.split(',')[0].strip())
    for l in b.split('\r\n'):
        if l.startswith('officer'):
            ms.append(l.split()[1].strip())
    for x in (field(b, 'armour_ug_models') or '').split(','):
        if x.strip(): ms.append(x.strip())
    out = []
    for m in ms:
        if m.lower() not in [o.lower() for o in out]: out.append(m)
    return out
skel_idx = open(BASE + r'\SS6.3\data\animations\skeletons.idx', 'rb').read().decode('latin-1').lower()
dc_idx = open(BASE + r'\Divide_and_Conquer\data\animations\skeletons.idx', 'rb').read().decode('latin-1').lower()
allm = collections.OrderedDict()
for u in units:
    for m in models_of(D[u]):
        allm.setdefault(m.lower(), set()).add(u)
print('units:', len(units), '| distinct models:', len(allm))
need, same, diff, missing = [], [], [], []
skels = collections.Counter()
for m in allm:
    if not dc.has(m):
        missing.append(m); continue
    b = dc.block(m)
    info = dc.info(m)
    sk = tuple(x for x in (info['skeleton'] or ()) if x)
    for s in sk: skels[s] += 1
    if ss.has(m):
        a = [l.strip() for l in ss.block(m)]
        c = [l.strip() for l in b]
        (same if a == c else diff).append(m)
    else:
        need.append(m)
print('need import:', len(need), '| exist identical:', len(same), '| exist but DIFFERENT (name collision):', len(diff), '| not in D&C modeldb:', missing)
print('collisions:', diff)
print('-- skeletons used and availability (SS6.3 idx / D&C idx):')
for s, c in skels.most_common():
    print('  %-34s used=%-3d SS6.3=%-5s D&C=%s' % (s, c, s.lower() in skel_idx, s.lower() in dc_idx))
# asset existence on disk in D&C
miss_assets = collections.Counter()
for m in need + diff:
    for l in dc.block(m):
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            if not os.path.exists(BASE + r'\Divide_and_Conquer\data\\'.rstrip('\\') + '\\' + p.replace('/', '\\')):
                miss_assets[p] += 1
print('assets missing on disk in D&C:', len(miss_assets), list(miss_assets)[:8])
json.dump({'units': units, 'need': need, 'diff': diff, 'same': same}, open(F + r'\dwarf_models.json', 'w'))
