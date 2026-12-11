import sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB
from mixspecs import SPECS
db = MDB('SS6.3')
t, units = load_units('SS6.3')
d = {n: b for n, s, e, b in units}
for sp in SPECS:
    print('== %s %s' % (sp['key'], sp['disp']))
    for p in sp['parts']:
        b = d[p]
        sol = field(b, 'soldier')
        mdl = sol.split(',')[0].strip()
        i = db.info(mdl)
        print('   %-28s cls=%-8s sold=%-34s skel=%s facs=%s mount=%s' % (p, field(b, 'class'), sol, i['skeleton'], ','.join(i['factions']), field(b, 'mount')))
