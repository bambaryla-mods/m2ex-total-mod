from edu import *
from mdb import *
import re, collections
text, units = load_units('SS6.3')
db = MDB('SS6.3')
off = collections.Counter()
for n,s,e,b in units:
    for l in b.splitlines():
        if l.startswith('officer'):
            off[l.split()[1]] += 1
allf = set()
for m in db.rng:
    allf |= set(db.info(m)['factions'])
print('factions seen in modeldb:', len(allf), sorted(allf))
for o,c in off.items():
    if not db.has(o): print('OFFICER MODEL MISSING', o, c); continue
    have = set(db.info(o)['factions'])
    miss = sorted(allf - have)
    if miss: print(o, c, 'has', len(have), 'missing', len(miss), miss[:12])
