import sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from edu import *
from mdb import MDB
mod = sys.argv[1]
types = sys.argv[2:]
db = MDB(mod)
t, units = load_units(mod)
d = {n: b for n, s, e, b in units}
for ty in types:
    b = d[ty]
    sold = field(b, 'soldier')
    mdl = sold.split(',')[0].strip() if sold else None
    print('== %s  class=%s  soldier=%s' % (ty, field(b, 'class'), sold))
    print('   pri:', field(b, 'stat_pri'), '| attr', field(b, 'stat_pri_attr'), '| ug', field(b, 'armour_ug_models'))
    if mdl:
        if db.has(mdl):
            i = db.info(mdl)
            print('   model %s: skel=%s facs=%s mesh=%s' % (mdl, i['skeleton'], ','.join(i['factions']), i['mesh']))
        else:
            print('   model %s MISSING in mdb' % mdl)
    mt = field(b, 'mount')
    if mt: print('   mount', mt)
