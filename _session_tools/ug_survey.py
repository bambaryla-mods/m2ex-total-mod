import sys, re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
import mixspecs, bkpspecs
sst, ssu = load_units('SS6.3'); S = {n: b for n, s, e, b in ssu}
bkt, bku = load_units('SS6bkp'); K = {n: b for n, s, e, b in bku}
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
def show(title, specs, SRC, mixed_in_ss=True):
    print('=====', title)
    for sp in specs:
        print('%s %s  (base: %s)' % (sp['key'], sp['disp'], sp['base']))
        cur = S.get(sp['name'])
        if cur is not None:
            print('    current mixed unit: levels=%s models=%s soldiers-block=%s' % (field(cur, 'armour_ug_levels'), field(cur, 'armour_ug_models'), 'soldiers' in cur))
        for p in sp['parts']:
            b = SRC[p]
            print('    %-30s levels=%-14s models=%s' % (p, field(b, 'armour_ug_levels'), (field(b, 'armour_ug_models') or '').replace(' ', '')))
show('section 1 (SS6.3 sources)', mixspecs.SPECS, S)
show('section 2 (SS6bkp sources)', bkpspecs.SPECS_BKP, K)
