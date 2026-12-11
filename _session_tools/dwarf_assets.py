import sys, re, os, json, hashlib, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import BASE
from mdb import MDB
dc = MDB('Divide_and_Conquer')
j = json.load(open(F + r'\dwarf_models.json'))
DC = BASE + r'\Divide_and_Conquer\data'
SS = BASE + r'\SS6.3\data'
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
stat = collections.Counter()
conf = {}
for m in j['need'] + j['diff']:
    for l in dc.block(m):
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if not mm:
            continue
        p = mm.group(2)[:int(mm.group(1))]
        src = DC + '\\' + p.replace('/', '\\')
        dst = SS + '\\' + p.replace('/', '\\')
        if p in conf:
            continue
        if not os.path.exists(src):
            conf[p] = 'src-missing'
        elif os.path.exists(dst):
            conf[p] = 'same' if md5(src) == md5(dst) else 'CONFLICT-disk'
        elif ('data/' + p.lower()) in packs:
            conf[p] = 'CONFLICT-pack'
        else:
            conf[p] = 'new'
c = collections.Counter(conf.values())
print(c)
for k in ('CONFLICT-disk', 'CONFLICT-pack', 'src-missing'):
    ex = [p for p, v in conf.items() if v == k]
    print(k, len(ex), ex[:6])
# sprite companions
sp = [p for p in conf if p.endswith('.spr')]
print('sprites:', len(sp), 'companion textures exist for first:', [os.path.exists(DC + '\\' + p.replace('/', '\\')[:-4] + '_000.texture') for p in sp[:3]])
json.dump(conf, open(F + r'\dwarf_assets.json', 'w'))
