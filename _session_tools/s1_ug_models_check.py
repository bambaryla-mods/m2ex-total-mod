import sys, re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
import mixspecs, bkpspecs
db = MDB('SS6.3'); bk = MDB('SS6bkp')
sst, ssu = load_units('SS6.3'); S = {n: b for n, s, e, b in ssu}
bkt, bku = load_units('SS6bkp'); K = {n: b for n, s, e, b in bku}
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
def models(b):
    out = []
    s = field(b, 'soldier')
    if s: out.append(s.split(',')[0].strip())
    out += csv(field(b, 'armour_ug_models'))
    return out
miss_group, miss_model = {}, {}
need_import = set()
for specs, SRC, mdb, label in ((mixspecs.SPECS, S, db, 'S1'), (bkpspecs.SPECS_BKP, K, bk, 'S2')):
    for sp in specs:
        for p in sp['parts']:
            for m in models(SRC[p]):
                if not db.has(m):
                    need_import.add(m)
                    if not bk.has(m): miss_model[m] = p
                    continue
                info = db.info(m)
                if 'poland' not in info['factions']:
                    miss_group.setdefault(m, set()).add(sp['key'])
print('models used (incl. upgrade models) that exist in SS6.3 but have NO poland texture group:', len(miss_group))
for m, ks in sorted(miss_group.items()): print('   %-34s used by %s' % (m, ','.join(sorted(ks))))
print('upgrade models still to import from SS6bkp:', len(need_import), sorted(need_import))
print('not in SS6bkp either:', miss_model)
