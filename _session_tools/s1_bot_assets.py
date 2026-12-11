import sys, re, os, json, collections, hashlib
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
BO = BASE + r'\BOTETv3\data'
SS = BASE + r'\SS6.3\data'
rng = json.load(open(F + r'\botet_rng.json'))
raw = open(BO + r'\unit_models\battle_models.modeldb', 'rb').read().decode('latin-1').replace('\r\n', '\n').split('\n')
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
models = ['thunderers', 'thunderers_ug1', 'thunderers_ug2', 'thunderers_ug3', 'black_orcs']
paths = collections.OrderedDict()
for m in models:
    i, j = rng[m]
    facs = []
    for l in raw[i:j]:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm: paths.setdefault(mm.group(2)[:int(mm.group(1))], set()).add(m)
        f = re.match(r'^(\d+) ([a-z_]+) ?$', l)
        if f and int(f.group(1)) == len(f.group(2)): facs.append(f.group(2))
    print(m, 'faction groups:', sorted(set(facs)))
st = collections.Counter()
for p in paths:
    src = BO + '\\' + p.replace('/', '\\'); dst = SS + '\\' + p.replace('/', '\\')
    if not os.path.exists(src): s = 'BOTET-missing'
    elif os.path.exists(dst): s = 'same' if md5(src) == md5(dst) else 'CONFLICT'
    elif ('data/' + p.lower()) in packs: s = 'in-SS-pack'
    else: s = 'new'
    st[s] += 1
    if s in ('BOTET-missing', 'CONFLICT'): print('  ', s, p)
print('assets:', len(paths), dict(st))
# gunpowder in SS6.3
t, su = load_units('SS6.3')
S = {n: b for n, s, e, b in su}
for n, b in S.items():
    attr = field(b, 'attributes') or ''
    if 'gunpowder_unit' in attr and field(b, 'category') == 'infantry':
        print('SS6.3 gun unit:', n, '|', field(b, 'stat_pri'), '| own', field(b, 'ownership')[:40], '| class', field(b, 'class'))
        break
# SS6.3 projectile with musket/gun
pr = open(SS + r'\unit_models\descr_projectile.txt', 'rb').read().decode('cp1252')
print('SS6.3 bullet-ish projectiles:', re.findall(r'(?m)^projectile\s+(\S*(?:bullet|musket|ball|shot)\S*)', pr)[:12])
bp = open(BO + r'\unit_models\descr_projectile.txt', 'rb').read().decode('cp1252') if os.path.exists(BO + r'\unit_models\descr_projectile.txt') else ''
m = re.search(r'(?ms)^projectile\s+bullet_thunderer\b.*?(?=^projectile\s|\Z)', bp)
print('BOTET bullet_thunderer:', m.group(0)[:700].replace('\r', '') if m else 'not found')
# orc units in SS6.3
for n, b in S.items():
    if re.search(r'(?i)uruk|orc|goblin|snaga', n) and field(b, 'category') == 'infantry' and field(b, 'class') == 'heavy':
        print('SS6.3 heavy orc unit:', n, '| own', (field(b, 'ownership') or '')[:48], '| atk', (field(b, 'stat_pri') or '')[:24], '| cost', (field(b, 'stat_cost') or '')[:24])
