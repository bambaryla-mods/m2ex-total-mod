import sys, re, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
db = MDB('SS6.3')
t, u = load_units('SS6.3')
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
FACS = ('moors', 'norway', 'hungary')
names = display_names('SS6.3')
rows = []
for n, s, e, b in u:
    own = csv(field(b, 'ownership'))
    f = [x for x in own if x in FACS]
    if not f or field(b, 'category') != 'infantry' or 'general_unit' in (field(b, 'attributes') or ''):
        continue
    sol = (field(b, 'soldier') or '').split(',')
    if not field(b, 'soldier'): continue
    mdl = sol[0].strip()
    sk = (db.info(mdl)['skeleton'] if db.has(mdl) else None) or ('?',)
    pri = csv(field(b, 'stat_pri')); arm = csv(field(b, 'stat_pri_armour')); cost = csv(field(b, 'stat_cost'))
    attrs = [a for a in csv(field(b, 'attributes')) if a not in ('sea_faring', 'hide_forest', 'can_withdraw', 'free_upkeep_unit', 'legionary_name', 'mercenary_unit', 'very_hardy', 'hardy')]
    pa = csv(field(b, 'stat_pri_attr'))
    rows.append(dict(n=n, f=''.join(x[0].upper() for x in f), cls=field(b, 'class'), cnt=int(sol[1]), mass=sol[3].strip(), sk=sk[0], wt=pri[5] + '/' + pri[8], atk=pri[0] + '/' + pri[1],
                     arm='%s/%s/%s' % tuple(arm[:3]), hp=field(b, 'stat_health'), mor=csv(field(b, 'stat_mental'))[0], cost=int(cost[1]), ug=field(b, 'armour_ug_levels') or '-', attrs=attrs + pa, form=(field(b, 'formation') or '').split(',')[-1].strip()))
rows.sort(key=lambda r: (r['cls'], r['sk'], r['wt'], r['cost']))
print('%d dwarf infantry units' % len(rows))
cur = None
for r in rows:
    key = (r['cls'], r['sk'])
    if key != cur:
        cur = key; print('\n== class=%s skeleton=%s' % key)
    print('  %-26s %-3s n=%-2d %-12s atk=%-6s arm=%-9s hp=%-5s mor=%-2s $%-4d ug=%-8s %s' % (r['n'][:26], r['f'], r['cnt'], r['wt'], r['atk'], r['arm'], r['hp'], r['mor'], r['cost'], r['ug'][:8], ','.join(r['attrs'])))
