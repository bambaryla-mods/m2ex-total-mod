"""Dol Amroth recruit gaps: siege/cannon/port/core_building chains (Gondor had lines there, aragon had none).
 - For lines with `factions { sicily, }` in the chains below, add an aragon clone right after them:
     siege, castle_siege(already has Dol Amroth lines, skipped), cannon, castle_cannon : Gondor Ballista/Catapult/Trebuchet -> dol amroth Ballista/Catapult/Trebuchet
     port, castle_port : cog, holk, caravel (same ships)
     core_building     : Gondor Spearmen -> Sea-ward Spearmen, Axethrowers -> Coastal Wardens
 - EDU: aragon added to the ownership of caravel, cog, holk
 - modeldb: aragon texture group added to the ships' battle models if missing
usage: python da_gaps.py [--apply] [--restore]   (backup: snap_da_gaps)"""
import os, re, shutil, sys, collections
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from mdb import MDB
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edb': D + r'\export_descr_buildings.txt', 'edu': D + r'\export_descr_unit.txt', 'mdb': D + r'\unit_models\battle_models.modeldb'}
SNAP = F2 + r'\snap_da_gaps'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit()
MAP = {
    'siege': {'Gondor Ballista': 'dol amroth Ballista', 'Gondor Catapult': 'dol amroth Catapult', 'Gondor Trebuchet': 'dol amroth Trebuchet'},
    'cannon': {'Gondor Catapult': 'dol amroth Catapult', 'Gondor Trebuchet': 'dol amroth Trebuchet'},
    'castle_cannon': {'Gondor Catapult': 'dol amroth Catapult', 'Gondor Trebuchet': 'dol amroth Trebuchet'},
    'port': {'cog': 'cog', 'holk': 'holk', 'caravel': 'caravel'},
    'castle_port': {'cog': 'cog', 'holk': 'holk', 'caravel': 'caravel'},
    'core_building': {'Gondor Spearmen': 'Sea-ward Spearmen', 'Axethrowers': 'Coastal Wardens'},
}
SHIPS = ['caravel', 'cog', 'holk']
LINE = re.compile(r'^(?P<pre>\s*recruit_pool\s+")(?P<u>[^"]+)(?P<post>".*requires\s+)(?P<rest>.*)$')
FAC = re.compile(r'factions\s*\{([^}]*)\}')
edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n')
out, stats, b = [], collections.Counter(), None
for l in edb:
    out.append(l)
    mb = re.match(r'^building\s+(\S+)', l)
    if mb: b = mb.group(1)
    m = LINE.match(l)
    if m and b in MAP and m.group('u') in MAP[b]:
        f = FAC.search(m.group('rest'))
        if f and [x.strip() for x in f.group(1).split(',') if x.strip()] == ['sicily']:
            new = MAP[b][m.group('u')]
            out.append(m.group('pre') + new + m.group('post') + FAC.sub('factions { aragon, }', m.group('rest'), count=1))
            stats['%s: %s' % (b, new)] += 1
print('EDB: %d -> %d lines' % (len(edb), len(out)))
for k in sorted(stats): print('  %-40s +%d' % (k, stats[k]))

edu = open(FILES['edu'], 'rb').read().decode('cp1252')
ship_models = {}
for u in SHIPS:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(u) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?)ownership(\s+)([^\r\n]*)')
    mm = pat.search(edu); assert mm, u
    owners = [x.strip() for x in mm.group(3).split(',') if x.strip()]
    ship_models[u] = re.search(r'(?m)^soldier\s+([^,\r\n]+)', mm.group(1)).group(1).strip()
    if 'aragon' not in owners:
        owners.append('aragon')
        edu = edu[:mm.start(3)] + ', '.join(owners) + edu[mm.end(3):]
        print('  ownership', u, '->', ', '.join(owners), '| model', ship_models[u])

# ---- modeldb: aragon group on the ship models ----
HDR_RE = re.compile(r'^(\d+) ([A-Za-z_0-9]+) ?$')
def bare(l): return re.match(r'^\d+\s*$', l) is not None
def span_end(b_, i):
    j = i + 1
    while j < len(b_) and not bare(b_[j]) and re.search(r'[./]', b_[j]): j += 1
    return j
def groups_of(block):
    hdrs = []
    for k, l in enumerate(block):
        m = HDR_RE.match(l)
        if m and int(m.group(1)) == len(m.group(2)) and k > 3 and k + 1 < len(block) and '/' in block[k + 1]: hdrs.append((k, m.group(2)))
    groups = {}
    for k, n in hdrs:
        c = k - 1
        while c >= 0 and not bare(block[c]): c -= 1
        groups.setdefault(c, []).append((k, n))
    return groups
def ensure(block, facs):
    groups = groups_of(block); added = 0
    for c in sorted(groups, reverse=True):
        g = groups[c]; have = {n for _, n in g}
        miss = [f for f in facs if f not in have]
        if not miss: continue
        k0 = g[0][0]; clone = block[k0:span_end(block, k0)]
        ins = []
        for f in miss: ins += ['%d %s ' % (len(f), f)] + clone[1:]
        le = span_end(block, g[-1][0]); block = block[:le] + ins + block[le:]
        block[c] = '%d ' % (int(block[c].strip()) + len(miss)); added += len(miss)
    return block, added
db = MDB('SS6.3'); t = list(db.t)
tg = sorted(((db.rng[m.lower()][0], db.rng[m.lower()][1] if db.rng[m.lower()][1] is not None else len(t), m) for m in set(ship_models.values())), reverse=True)
for i, j, m in tg:
    blk, a = ensure(t[i:j], ['aragon'])
    print('  model %-20s groups %s | +%d' % (m, db.info(m)['factions'], a))
    if a: t[i:j] = blk
if not APPLY:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write('\r\n'.join(out).encode('cp1252'))
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(FILES['mdb'], 'wb').write('\r\n'.join(t).encode('latin-1'))
print('APPLIED')
