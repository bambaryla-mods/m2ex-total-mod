"""Dol Amroth stage 3 (plan step 9): recruit lines for aragon, and take the Third Age Dol Amroth units away from Gondor (sicily).
 - Each new D&C unit clones the recruit_pool lines of one template unit (same building chains/levels/religion rule) with `factions { aragon, }`;
   when two new units share a template, the second gets initial 0 and 0.7x replenish.
 - Third Age Dol Amroth units: removed from Gondor's recruit lines, ownership -> slave (kept in the game as merc/mixed-unit sources),
   except the 3 siege units which become aragon's (their lines move to aragon).
 - Gondor's start armies: removed units swapped for `Gondor Cavalry`.
usage: python da_recruit.py [--apply] [--restore]   (backup: snap_da_recruit)"""
import os, re, shutil, sys, collections
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edb': D + r'\export_descr_buildings.txt', 'edu': D + r'\export_descr_unit.txt',
         'strat': D + r'\world\maps\campaign\imperial_campaign\descr_strat.txt'}
SNAP = F2 + r'\snap_da_recruit'
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit()

# new unit -> template unit (whose lines are cloned); order matters: the 2nd unit on the same template is scaled
NEW = [
    ('Amrothian Guardsmen', 'gondor light swordsmen'), ('Gondor Militia', 'gondor light swordsmen'),
    ('Amrothian Archers', 'dol amroth marines'), ('Coastal Wardens', 'dol amroth marines'),
    ('Nimrodel Mariners', 'dol amroth archer'),
    ('Sea-ward Footmen', 'dol amroth guardsmen'), ('Sea-ward Spearmen', 'dol amroth guardsmen'),
    ('Amrothian Pikemen', 'dol amroth pikemen'),
    ('Tirith Aear Wardens', 'dol amroth men at arms'), ('Haven Guard', 'Dol Amroth Dismounted Squires'),
    ('Talon Knights', 'Dismounted Swan Knights'),
    ('Amrothian Squires', 'Dol Amroth Squires'), ('White Knights', 'Dol Amroth Squires'),
    ('Sea-ward Lancers', 'Dol Amroth Knights'), ('Tirith Aear Knights', 'Dol Amroth Knights'),
    ('Knights of the Silver Swan', 'Swan Knights'),
    ('Gondor Cavalry Militia', 'Gondor Cavalry'),
]
DROP = ['dol amroth archer', 'dol amroth pikemen', 'dol amroth guardsmen', 'dol amroth men at arms', 'dol amroth marines', 'Dol Amroth Squires', 'Dol Amroth Knights',
        'Dol Amroth Dismounted Squires', 'Dismounted Swan Knights', 'Swan Knights', 'Swan Knights2']
SIEGE = ['dol amroth Ballista', 'dol amroth Catapult', 'dol amroth Trebuchet']       # moved to aragon
ARMY_SWAP = 'Gondor Cavalry'
by_tpl = collections.defaultdict(list)
for n, t in NEW: by_tpl[t].append(n)

LINE = re.compile(r'^(?P<pre>\s*recruit_pool\s+")(?P<u>[^"]+)(?P<mid>"\s+)(?P<ini>\S+)(?P<s1>\s+)(?P<rep>\S+)(?P<s2>\s+)(?P<max>\S+)(?P<s3>\s+)(?P<exp>\S+)(?P<s4>\s+requires\s+)(?P<rest>.*)$')
FAC = re.compile(r'factions\s*\{([^}]*)\}')
def has_sicily(rest):
    m = FAC.search(rest)
    return bool(m) and 'sicily' in [x.strip() for x in m.group(1).split(',')]
def with_factions(rest, new):
    return FAC.sub('factions { %s, }' % new, rest, count=1)

edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n')
out, stats = [], collections.Counter()
for l in edb:
    m = LINE.match(l)
    if not m or not has_sicily(m.group('rest')):
        out.append(l); continue
    u = m.group('u')
    # clones for new units whose template is this unit
    for k, n in enumerate(by_tpl.get(u, [])):
        ini, rep = m.group('ini'), m.group('rep')
        if k > 0:
            ini = '0'; rep = ('%.4f' % (float(rep) * 0.7)).rstrip('0').rstrip('.')
        out.append(m.group('pre') + n + m.group('mid') + ini + m.group('s1') + rep + m.group('s2') + m.group('max') + m.group('s3') + m.group('exp') + m.group('s4') + with_factions(m.group('rest'), 'aragon'))
        stats['new:' + n] += 1
    if u in DROP:
        stats['removed from Gondor:' + u] += 1
        continue
    if u in SIEGE:
        out.append(m.group('pre') + u + m.group('mid') + m.group('ini') + m.group('s1') + m.group('rep') + m.group('s2') + m.group('max') + m.group('s3') + m.group('exp') + m.group('s4') + with_factions(m.group('rest'), 'aragon'))
        stats['moved to aragon:' + u] += 1
        continue
    out.append(l)

for n, t in NEW:
    if stats['new:' + n] == 0: print('WARNING: no recruit lines cloned for', n, '(template', t, ')')

edu = open(FILES['edu'], 'rb').read().decode('cp1252')
def set_own(txt, unit, owners):
    pat = re.compile(r'(?m)^(type\s+' + re.escape(unit) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?ownership\s+)([^\r\n]*)')
    mm = pat.search(txt)
    assert mm, unit
    return txt[:mm.start(2)] + owners + txt[mm.end(2):], mm.group(2).strip()
changes = []
for u in DROP:
    edu, old = set_own(edu, u, 'slave'); changes.append((u, old, 'slave'))
for u in SIEGE:
    edu, old = set_own(edu, u, 'aragon'); changes.append((u, old, 'aragon'))

strat = open(FILES['strat'], 'rb').read().decode('cp1252')
nswap = 0
def swap_army(txt):
    global nswap
    s = txt.find('\nfaction\tsicily,'); e = txt.find('\nfaction\t', s + 5)
    blk = txt[s:e]
    for u in DROP:
        pat = re.compile(r'(?m)^(unit\t\t)' + re.escape(u) + r'(\s)')
        blk, k = pat.subn(lambda m_: m_.group(1) + ARMY_SWAP + m_.group(2), blk); nswap += k
    return txt[:s] + blk + txt[e:]
strat = swap_army(strat)

print('EDB recruit lines: %d -> %d' % (len(edb), len(out)))
for k in sorted(stats): print('  %-50s %d' % (k, stats[k]))
for u, o, n in changes: print('  ownership %-30s %-12s -> %s' % (u, o, n))
print('Gondor start-army units swapped to %s: %d' % (ARMY_SWAP, nswap))
if not APPLY:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write('\r\n'.join(out).encode('cp1252'))
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(FILES['strat'], 'wb').write(strat.encode('cp1252'))
print('APPLIED')
