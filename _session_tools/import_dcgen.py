import re, os, sys, shutil, hashlib
from mdb import *
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
APPLY = '--apply' in sys.argv
DC = BASE + r'\Divide_and_Conquer\data'; SS = BASE + r'\SS6.3\data'
MDBP = SS + r'\unit_models\battle_models.modeldb'; CH = SS + r'\descr_character.txt'
SNAP = F + r'\snap_dcgen'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\mdb', MDBP); shutil.copy(SNAP + r'\chars', CH)
    for l in open(SNAP + r'\added.txt', encoding='utf-8').read().split('\n'):
        if l and os.path.exists(l): os.remove(l)
    print('restored'); sys.exit(0)
NEEDF = ['merc', 'slave', 'moors', 'norway', 'hungary']
MODELS = ['ered_general', 'ered_captain', 'khazad_general']
src = open(F + r'\gen_dwarves.py', encoding='utf-8').read()
code = src[src.index('HDR_RE ='):src.index('blocks = []')]
dc, ss = MDB('Divide_and_Conquer'), MDB('SS6.3')
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest()
def asset_paths(block):
    out = []
    for l in block:
        mm = re.match(r'^(\d+) (\S.*?\.(?:texture|spr|mesh))', l)
        if mm: out.append(mm.group(2)[:int(mm.group(1))])
    return out
packs = set(l.strip().lower().replace('\\', '/') for l in open(SS + r'\unit_models\pack_contents.txt', encoding='latin-1'))
asset_map = {}; copy_jobs = []
for m in MODELS:
    assert dc.has(m) and not ss.has(m), m
    for p in asset_paths(dc.block(m)):
        if p in asset_map: continue
        s = DC + '\\' + p.replace('/', '\\'); d = SS + '\\' + p.replace('/', '\\')
        if not os.path.exists(s):
            if os.path.exists(d) or 'data/' + p.lower() in packs: asset_map[p] = p
            else: print('WARNING missing everywhere:', p); asset_map[p] = p
            continue
        if os.path.exists(d) and md5(s) != md5(d):
            dd, ff = os.path.split(p); np_ = dd + '/dc_' + ff
            asset_map[p] = np_; copy_jobs.append((s, SS + '\\' + np_.replace('/', '\\')))
        else:
            asset_map[p] = p
            if not os.path.exists(d): copy_jobs.append((s, d))
extra = []
import glob
for p, np_ in list(asset_map.items()):
    if p.endswith('.spr'):
        stem = DC + '\\' + p.replace('/', '\\')[:-4]
        for comp in glob.glob(stem + '_*.texture'):
            suf = os.path.basename(comp)[len(os.path.basename(stem)):]
            extra.append((comp, SS + '\\' + np_.replace('/', '\\')[:-4] + suf))
copy_jobs = [(s, d) for s, d in dict.fromkeys(copy_jobs + extra) if not (os.path.exists(d) and md5(s) == md5(d))]
ns = {'re': re, 'asset_map': asset_map}
exec(code, ns)
blocks = []
for m in MODELS:
    b = ns['normalize'](list(dc.block(m))); b = ns['refactor'](b, NEEDF); b = ns['remap_paths'](b)
    blocks.append(b)
print('models:', MODELS, '| files to copy:', len(copy_jobs), '| renamed assets:', sum(1 for k, v in asset_map.items() if k != v))
# descr_character battle models for the dwarf factions
raw = open(CH, 'rb').read().decode('latin-1').split('\n')
BM = {('named character', 'hungary'): 'ered_general', ('general', 'hungary'): 'ered_captain', ('named character', 'norway'): 'khazad_general'}
out = []; cur = fac = None; n = 0
for l in raw:
    s = l.split(';')[0].strip()
    m = re.match(r'^type\s+(.+)$', s)
    if m: cur = m.group(1).strip(); fac = None
    m = re.match(r'^faction\s+(\S+)$', s)
    if m: fac = m.group(1)
    m = re.match(r'^(\s*battle_model\s+)(\S+)(.*)$', l, re.S)
    if m and (cur, fac) in BM: l = m.group(1) + BM[(cur, fac)] + m.group(3); n += 1
    out.append(l)
print('descr_character battle_model lines changed:', n)
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\mdb'): shutil.copy(MDBP, SNAP + r'\mdb'); shutil.copy(CH, SNAP + r'\chars')
for s, d in copy_jobs: os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(s, d)
open(SNAP + r'\added.txt', 'w', encoding='utf-8').write('\n'.join(d for s, d in copy_jobs))
t = list(ss.t)
for b in blocks: t += b
txt = '\r\n'.join(t)
mm = re.match(r'^(22 serialization::archive 3 0 0 0 0 )(\d+)( .*)', txt)
txt = mm.group(1) + str(int(mm.group(2)) + len(blocks)) + txt[mm.end(2):]
open(MDBP, 'wb').write(txt.encode('latin-1'))
open(CH, 'wb').write('\n'.join(out).encode('latin-1'))
print('APPLIED')
