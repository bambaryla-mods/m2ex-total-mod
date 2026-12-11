import sys, re, os, json, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
SS = BASE + r'\SS6.3\data'
db = MDB('SS6.3')
print('modeldb blocks:', len(db.hdr), '| header count:', db.raw[:60].split(' ')[7] if False else re.match(r'22 serialization::archive 3 0 0 0 0 (\d+)', db.raw).group(1))
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
t, units = load_units('SS6.3')
U = {n: b for n, s, e, b in units}
# every model referenced by every EDU unit exists in modeldb
miss = collections.Counter()
for n, b in U.items():
    ms = []
    s = field(b, 'soldier')
    if s: ms.append(s.split(',')[0].strip())
    elif 'soldiers' in b: continue
    ms += [l.split()[1] for l in b.split('\r\n') if l.startswith('officer') and len(l.split()) > 1]
    ms += [x.strip() for x in (field(b, 'armour_ug_models') or '').split(',') if x.strip()]
    for m in ms:
        if not db.has(m):
            miss[(n, m)] += 1
print('units referencing a model missing from modeldb:', len(miss), list(miss)[:10])
# new/changed blocks: assets exist, faction coverage, count integrity
plan = json.load(open(F + r'\dw_plan.json'))
bad = 0
for m in plan['imports']:
    nm = plan['rename'][m]
    b = db.block(nm)
    for l in b:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm:
            p = mm.group(2)[:int(mm.group(1))]
            if not (os.path.exists(SS + '\\' + p.replace('/', '\\')) or ('data/' + p.lower()) in packs):
                bad += 1; print('  missing asset', p, '<-', nm)
    info = db.info(nm)
    if not {'moors', 'norway', 'hungary'} <= set(info['factions']):
        print('  faction gap', nm, info['factions'])
print('missing assets in imported blocks:', bad)
# count-line integrity: each group count equals number of faction headers
def check(name):
    b = db.block(name)
    ok = True
    from_gen = []
    i = 0
    for k, l in enumerate(b):
        if re.match(r'^\d+ $', l) and k + 1 < len(b) and re.match(r'^\d+ [a-z_]+ $', b[k + 1]) and '/' in (b[k + 2] if k + 2 < len(b) else ''):
            n = int(l.strip()); c = 0; j = k + 1
            while j < len(b) and re.match(r'^\d+ [a-z_]+ $', b[j]) and int(b[j].split()[0]) == len(b[j].split()[1]):
                c += 1
                j += 1
                while j < len(b) and not re.match(r'^\d+ [a-z_]+ $', b[j]) and not re.match(r'^\d+\s*$', b[j]) and re.search(r'[./]', b[j]):
                    j += 1
            if c != n: return False
    return True
bads = [plan['rename'][m] for m in plan['imports'] if not check(plan['rename'][m])]
print('blocks with group-count mismatch:', bads[:10], len(bads))
# unit blocks
new = [n for n in U if field(U[n], 'ownership') and any(f in field(U[n], 'ownership') for f in ('norway', 'hungary'))]
print('units owned by norway/hungary:', len(new))
dicts = collections.Counter(field(b, 'dictionary').split()[0] for b in U.values() if field(b, 'dictionary'))
print('duplicate dictionary keys:', [k for k, v in dicts.items() if v > 1][:10])
names = collections.Counter(U.keys())
print('EDU units total:', len(U))
