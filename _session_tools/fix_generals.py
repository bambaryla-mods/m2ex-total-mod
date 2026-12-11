import re, sys, os, shutil, collections
from texhelp import *
from mdb import *
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
exec(open(F + r'\an_char.py').read().split("print('types TA3")[0])
P = B + r'\SS6.3\data\descr_character.txt'
SNAP = F + r'\snap_chars'
MDBP = B + r'\SS6.3\data\unit_models\battle_models.modeldb'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\chars', P); shutil.copy(SNAP + r'\mdb', MDBP); print('restored'); sys.exit(0)
def bm(v):
    x = [l.split(' ', 1)[1].split()[0] for l in v if l.startswith('battle_model')]
    return x[0] if x else None
ALIAS = {'denmark': 'saxons', 'cumans': 'dunland'}
src = {k: bm(v) for k, v in T.items()}
for (t, f) in list(SC if 'SC' in dir() else S):
    if f in ALIAS and (t, ALIAS[f]) in T: src[(t, f)] = bm(T[(t, ALIAS[f])])
for t in ('named character', 'general'):
    for f in ('hungary', 'norway'): src.pop((t, f), None)
raw = open(P, 'rb').read().decode('latin-1')
out = []; cur = fac = None; changes = []; used = collections.defaultdict(set)
for l in raw.split('\n'):
    s = l.split(';')[0].strip()
    m = re.match(r'^type\s+(.+)$', s)
    if m: cur = m.group(1).strip(); fac = None
    m = re.match(r'^faction\s+(\S+)$', s)
    if m: fac = m.group(1)
    m = re.match(r'^(\s*battle_model\s+)(\S+)(.*)$', l, re.S)
    if m and cur and fac and src.get((cur, fac)):
        new = src[(cur, fac)]
        if new != m.group(2): changes.append((cur, fac, m.group(2), new)); l = m.group(1) + new + m.group(3)
        used[new.lower()].add(fac)
    out.append(l)
print('battle_model changes:', len(changes))
db = MDB('SS6.3')
t = list(db.t)
targets = sorted(((db.rng[m][0], db.rng[m][1] if db.rng[m][1] is not None else len(t), m, sorted(fs)) for m, fs in used.items() if m in db.rng), reverse=True)
na = 0
for i, j, m, fs in targets:
    have = set(db.info(m)['factions'])
    blk, a = ensure(t[i:j], fs, ALIAS)
    if a: t[i:j] = blk; na += a; print('  tex groups', m, '+', a, [f for f in fs if f not in have])
print('texture groups added:', na, '| models missing from modeldb:', [m for m in used if m not in db.rng])
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\chars'): shutil.copy(P, SNAP + r'\chars'); shutil.copy(MDBP, SNAP + r'\mdb')
    open(P, 'wb').write('\n'.join(out).encode('latin-1'))
    open(MDBP, 'wb').write('\r\n'.join(t).encode('latin-1')); print('APPLIED')
