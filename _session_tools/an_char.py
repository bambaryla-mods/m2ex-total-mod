import re, collections
from mdb import *
B = BASE
def parse(mod):
    t = open(B + '\\' + mod + r'\data\descr_character.txt', encoding='latin-1').read().split('\n')
    cur = None; fac = None; d = collections.OrderedDict()
    for i, l in enumerate(t):
        s = l.split(';')[0].strip()
        m = re.match(r'^type\s+(.+)$', s)
        if m: cur = m.group(1).strip(); fac = None; continue
        m = re.match(r'^faction\s+(\S+)$', s)
        if m and cur: fac = m.group(1); d[(cur, fac)] = []; continue
        if fac and re.match(r'^(strat_model|battle_model|battle_equip)\b', s): d[(cur, fac)].append(re.sub(r'\s+', ' ', s))
    return d
T = parse('Third_Age_3'); S = parse('SS6.3')
print('types TA3:', sorted({k[0] for k in T}), '\ntypes SS6.3:', sorted({k[0] for k in S}))
print('TA3 faction count', len({k[1] for k in T}), sorted({k[1] for k in T}))
print('SS6.3 faction count', len({k[1] for k in S}), sorted({k[1] for k in S}))
print('SS6.3 keys missing in TA3:', [k for k in S if k not in T][:30], len([k for k in S if k not in T]))
ms = set(re.findall(r'^type\s+(\S+)', open(B + r'\SS6.3\data\descr_model_strat.txt', encoding='latin-1').read(), re.M))
db = MDB('SS6.3')
smiss = collections.Counter(); bmiss = collections.Counter()
for k, v in T.items():
    for l in v:
        p = l.split(' ', 1)
        if p[0] == 'strat_model' and p[1].split()[0].lower() not in {x.lower() for x in ms}: smiss[p[1].split()[0]] += 1
        if p[0] == 'battle_model' and not db.has(p[1].split()[0]): bmiss[p[1].split()[0]] += 1
print('TA3 strat models missing in SS6.3:', dict(smiss)); print('TA3 battle models missing in SS6.3:', dict(bmiss))
print('------ battle_model diffs (type, faction): SS6.3 -> TA3')
def bm(v):
    return [l.split(' ',1)[1] for l in v if l.startswith('battle_model')]
for k in S:
    if k in T and bm(S[k]) != bm(T[k]): print(k, bm(S[k]), '->', bm(T[k]))
print('TA3-only keys:', [k for k in T if k not in S])
