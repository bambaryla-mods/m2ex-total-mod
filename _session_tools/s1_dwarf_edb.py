"""Section 4c: recruit slots for the dwarf factions in export_descr_buildings.txt.
 1. every new D&C dwarf unit gets clones of the recruit_pool lines of the old dwarf unit it was templated on
 2. recruit lines are cleaned so factions only appear for units they own
usage: python dwarf_edb.py [--apply] [--restore]
"""
import re, sys, os, shutil, collections, json
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
SS = BASE + r'\SS6.3\data'
EDB = SS + r'\export_descr_buildings.txt'
SNAP = F + r'\snap_edb'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edb', EDB); print('restored'); sys.exit(0)
FACS = ('moors', 'norway', 'hungary')

# ---- ownership (current EDU) ----
text, su = load_units('SS6.3')
OWN = {}
for n, s, e, b in su:
    OWN[n.lower()] = {x.strip() for x in (field(b, 'ownership') or '').split(',') if x.strip()}
S = {n: b for n, s, e, b in su}
dt, du = load_units('Divide_and_Conquer')
D = {n.split(';')[0].strip(): b for n, s, e, b in du}
def csv(v): return [x.strip() for x in v.split(';')[0].split(',')]
EXISTING = {'Iron Guard', 'Dragonslayers', 'Dwarf Ballista', 'Dwarf Catapult', 'Dale Cavalry', 'cog', 'holk', 'caravel', 'tdp_ferry'}
def template_for(b):
    cat = field(b, 'category').split()[0]
    pri = csv(field(b, 'stat_pri'))
    c = int(csv(field(b, 'stat_cost'))[1])
    cnt = int(csv(field(b, 'soldier'))[1])
    if cat == 'cavalry': return 'Dale Cavalry'
    if pri[5] in ('missile', 'thrown'): return 'Axethrowers' if c < 1000 else 'Iron Crossbowmen'
    if cnt <= 15 or (field(b, 'voice_type') or '') == 'General': return 'Noble Bodyguards'
    if c < 800: return 'Miners'
    if c < 1100: return 'Clan Warriors'
    if c < 1300: return 'Iron Guard'
    if c < 1450: return 'Mattocks Iron'
    return 'Gundabad Hammers'
newunits = {}
for n, b in D.items():
    if n in S and n not in EXISTING and any(f in OWN.get(n.lower(), set()) for f in FACS) and n not in ('Northmen Archers', 'Merchant Cavalry'):
        newunits[n] = template_for(b)
print('new dwarf units:', len(newunits), dict(collections.Counter(newunits.values())))

# ---- EDB ----
raw = open(EDB, 'rb').read().decode('cp1252')
LINE = re.compile(r'^(?P<ind>[ \t]*)recruit_pool\s+"(?P<u>[^"]+)"(?P<nums>[^{\r\n]*?)\s+requires\s+factions\s*\{(?P<f>[^}\r\n]*)\}(?P<rest>[^\r\n]*)$')
lines = raw.split('\r\n')
slot_lines = collections.defaultdict(list)   # old unit -> [(index, parsed)]
for i, l in enumerate(lines):
    m = LINE.match(l)
    if m:
        facs = [x.strip() for x in m.group('f').split(',') if x.strip()]
        if 'moors' in facs:
            slot_lines[m.group('u')].append((i, m))
print('slot lines (moors) per old unit:', {u: len(v) for u, v in slot_lines.items()})
# Dale Cavalry has no moors lines: Beorning Riders borrow its cavalry slots (any faction list)
if 'Dale Cavalry' not in slot_lines:
    for i, l in enumerate(lines):
        m = LINE.match(l)
        if m and m.group('u') == 'Dale Cavalry':
            slot_lines['Dale Cavalry'].append((i, m))
    print('Dale Cavalry slot lines borrowed:', len(slot_lines['Dale Cavalry']))
FALLBACK = {'Iron Guard': 'Mattocks Iron', 'Noble Bodyguards': 'Khazad Guard'}
def slot_of(tn):
    if tn in slot_lines: return tn
    fb = FALLBACK.get(tn)
    if fb in slot_lines: return fb
    return None
inserts = collections.defaultdict(list)   # line index -> new lines (inserted after)
nclone = 0
noslot = []
for u, tn in newunits.items():
    owners = [f for f in FACS if f in OWN[u.lower()]]
    sl = slot_of(tn)
    if not sl:
        noslot.append((u, tn)); continue
    for i, m in slot_lines[sl]:
        nf = ', '.join(owners) + ', '
        inserts[i].append('%srecruit_pool "%s"%s  requires factions { %s}%s' % (m.group('ind'), u, m.group('nums'), nf, m.group('rest')))
        nclone += 1
print('clones to add:', nclone, '| units without a slot:', noslot)

# ---- sweep: factions must own the unit ----
out = []
removed = collections.Counter()
dropped = 0
def clean(l):
    global dropped
    m = LINE.match(l)
    if not m: return l
    facs = [x.strip() for x in m.group('f').split(',') if x.strip()]
    own = OWN.get(m.group('u').lower())
    if own is None:
        return l
    keep = [f for f in facs if f not in FACS or f in own]
    for f in facs:
        if f in FACS and f not in own: removed[(m.group('u'), f)] += 1
    if keep == facs: return l
    if not keep:
        dropped += 1
        return None
    return '%srecruit_pool "%s"%s  requires factions { %s}%s' % (m.group('ind'), m.group('u'), m.group('nums'), ', '.join(keep) + ', ', m.group('rest'))
for i, l in enumerate(lines):
    r = clean(l)
    if r is not None: out.append(r)
    for extra in inserts.get(i, []):
        out.append(extra)
print('faction names stripped from recruit lines:', sum(removed.values()), '| lines dropped (no faction left):', dropped)
bypair = collections.Counter()
for (u, f), c in removed.items(): bypair[f] += c
print(' by faction:', dict(bypair))
print(' top:', removed.most_common(8))
new = '\r\n'.join(out)
if not APPLY:
    print('[DRY RUN]'); sys.exit(0)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\edb'):
    shutil.copy(EDB, SNAP + r'\edb')
open(EDB, 'wb').write(new.encode('cp1252'))
print('APPLIED')
