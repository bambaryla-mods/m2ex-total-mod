import sys, re, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB
dt, du = load_units('Divide_and_Conquer')
st, su = load_units('SS6.3')
D = {n: b for n, s, e, b in du}
S = {n: b for n, s, e, b in su}
dd = display_names('Divide_and_Conquer')
sd = display_names('SS6.3')
dm = MDB('Divide_and_Conquer')
sm = MDB('SS6.3')
def own(b):
    return [x.strip() for x in (field(b, 'ownership') or '').split(',')]
rows = []
for fac in ('moors', 'norway', 'hungary'):
    print('=====', fac)
    for n, b in D.items():
        if fac in own(b):
            sol = field(b, 'soldier')
            mdl = sol.split(',')[0].strip() if sol else None
            in_ss = n in S
            same = ''
            if in_ss:
                ssb = S[n]
                keys = ('stat_pri', 'stat_pri_armour', 'stat_cost', 'soldier')
                same = 'same' if all(field(ssb, k) == field(b, k) for k in keys) else 'DIFFERENT'
            md = ''
            if mdl:
                md = 'mdl_in_SS63=%s' % sm.has(mdl)
            mt = field(b, 'mount')
            print('%-30s %-28s %-9s in_SS63=%-5s %-9s %s ssown=%s %s' % (n, (dd.get(field(b, 'dictionary'), '') or '').encode('ascii', 'replace').decode()[:28], field(b, 'class'), in_ss, same, md, (','.join(own(S[n])) if in_ss else ''), ('mount=' + mt) if mt else ''))
print('===== SS6.3 units owned by moors')
for n, b in S.items():
    if 'moors' in own(b):
        print('%-30s %-28s in_DC=%s dcown=%s' % (n, sd.get(field(b, 'dictionary'), '').encode('ascii', 'replace').decode()[:28], n in D, ','.join(own(D[n])) if n in D else ''))
