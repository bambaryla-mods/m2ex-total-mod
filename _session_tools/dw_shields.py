import sys, re
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
from mdb import MDB
db = MDB('SS6.3')
t, u = load_units('SS6.3')
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
FACS = ('moors', 'norway', 'hungary')
out = []
for n, s, e, b in u:
    f = [x for x in csv(field(b, 'ownership')) if x in FACS]
    if not f or field(b, 'category') != 'infantry' or not field(b, 'soldier') or 'general_unit' in (field(b, 'attributes') or ''): continue
    mdl = field(b, 'soldier').split(',')[0].strip()
    if not db.has(mdl): continue
    blk = db.block(mdl)
    tail = ' | '.join(l.strip() for l in blk[-12:] if re.search(r'[A-Za-z]', l))
    shield = 'shield' in tail.lower()
    # does the tail name the shield attachment
    out.append((field(b, 'class'), n, ''.join(x[0].upper() for x in f), shield, tail[-110:]))
out.sort()
for c, n, f, sh, tail in out:
    print('%-8s %-26s %-3s shield=%-5s %s' % (c, n[:26], f, sh, tail))
