"""Cluster SS6bkp European land units by role and skeleton (mixed regiments must share a skeleton family)."""
import re, sys, collections, json
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
def tok(v): return v.split(';')[0].strip()
def csv(v): return [x.strip() for x in tok(v).split(',')]
t, u = load_units('SS6bkp'); BK = {n.split(';')[0].strip(): b for n, s, e, b in u}; bd = display_names('SS6bkp')
mdb = MDB('SS6bkp')
EU = {'england', 'france', 'hre', 'portugal', 'spain', 'poland', 'hungary', 'scotland', 'denmark', 'norway', 'venice', 'milan', 'sicily', 'aragon', 'russia', 'lithuania', 'byzantium'}
def own(b): return [x.strip() for x in tok(field(b, 'ownership') or '').split(',') if x.strip()]
def role(b):
    cat = (field(b, 'category') or '').split()[0]
    pri = csv(field(b, 'stat_pri')); proj = pri[2] if pri[5] in ('missile', 'thrown') else ''
    kind = 'gun' if re.search('musket|gun|arquebus|pistol|rifle|bandolet|calivers', proj) else 'bow' if re.search('arrow|bow', proj) else 'xbow' if re.search('bolt|cross', proj) else 'thrown' if pri[5] == 'thrown' else 'melee'
    attr = csv(field(b, 'stat_pri_attr')) if field(b, 'stat_pri_attr') else []
    if kind == 'melee' and any('pike' in a for a in attr): kind = 'pike'
    elif kind == 'melee' and any('spear' in a for a in attr): kind = 'spear'
    return (cat, field(b, 'class'), kind)
rows = []
for n, b in BK.items():
    cat = (field(b, 'category') or '').split()[0]
    if cat not in ('infantry', 'cavalry') or not (set(own(b)) & EU) or field(b, 'soldiers') or not field(b, 'soldier'): continue
    model = csv(field(b, 'soldier'))[0]
    if not mdb.has(model): continue
    sk = mdb.info(model)['skeleton']
    rows.append(dict(unit=n, disp=bd.get(tok(field(b, 'dictionary')), n), model=model, skel=sk[0] if sk else None, role=role(b), nat=sorted(set(own(b)) & EU), men=int(csv(field(b, 'soldier'))[1]), cost=int(csv(field(b, 'stat_cost'))[1]), mount=tok(field(b, 'mount') or '')))
cl = collections.defaultdict(list)
for r in rows: cl[(r['role'], r['skel'])].append(r)
print('units:', len(rows), '| clusters:', len(cl))
for k in sorted(cl, key=lambda k: -len(cl[k]))[:40]:
    g = cl[k]; print('%-34s skel=%-28s units=%-3d models=%-3d nations=%-2d | %s' % (k[0], k[1], len(g), len({x['model'] for x in g}), len({n for x in g for n in x['nat']}), ', '.join(x['disp'] for x in g[:4])))
json.dump([{**r, 'role': list(r['role'])} for r in rows], open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\euro_rows.json', 'w'))
