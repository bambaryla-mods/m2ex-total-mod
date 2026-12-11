import re, sys, os, shutil, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
EDB = BASE + r'\SS6.3\data\export_descr_buildings.txt'
SNAP = F + r'\snap_edbclean'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edb', EDB); print('restored'); sys.exit(0)
text, su = load_units('SS6.3')
OWN = {n.lower(): {x.strip() for x in (field(b, 'ownership') or '').split(',') if x.strip()} for n, s, e, b in su}
raw = open(EDB, 'rb').read().decode('cp1252')
LINE = re.compile(r'^(?P<ind>[ \t]*)recruit_pool\s+"(?P<u>[^"]+)"(?P<nums>[^{\r\n]*?)\s+requires\s+factions\s*\{(?P<f>[^}\r\n]*)\}(?P<rest>[^\r\n]*)$')
removed = collections.Counter(); dropped = []; unknown = set(); out = []; changed = 0
for l in raw.split('\r\n'):
    m = LINE.match(l)
    if not m: out.append(l); continue
    own = OWN.get(m.group('u').lower())
    if own is None: unknown.add(m.group('u')); out.append(l); continue
    facs = [x.strip() for x in m.group('f').split(',') if x.strip()]
    keep = [f for f in facs if f in own]
    for f in facs:
        if f not in own: removed[m.group('u')] += 1
    if keep == facs: out.append(l); continue
    changed += 1
    if not keep: dropped.append(m.group('u')); continue
    out.append('%srecruit_pool "%s"%s  requires factions { %s}%s' % (m.group('ind'), m.group('u'), m.group('nums'), ', '.join(keep) + ', ', m.group('rest')))
print('lines changed:', changed, '| dropped entirely:', len(dropped), '| names stripped:', sum(removed.values()))
print('units not in EDU:', sorted(unknown)[:20])
print('top units:', removed.most_common(10))
print('dropped units:', collections.Counter(dropped).most_common(8))
if not APPLY: print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\edb'): shutil.copy(EDB, SNAP + r'\edb')
open(EDB, 'wb').write('\r\n'.join(out).encode('cp1252')); print('APPLIED')
