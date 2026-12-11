"""Ork Mutates recruit lines (kwarezm): clone existing orc recruit lines + move the Black Orcs lines from Mordor (england) to kwarezm.
usage: python mu_recruit.py [--apply] [--restore]   (backup: snap_mu_recruit)"""
import os, re, shutil, sys, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_buildings.txt'
SNAP = F + r'\snap_mu_recruit\edb'
if '--restore' in sys.argv:
    shutil.copy(SNAP, P); print('restored'); sys.exit()
# (new unit, template unit, template faction); the 2nd new unit on the same template gets initial 0 and 0.7x replenish
NEW = [('Mutate Boyz', 'Uruk-Hai Infantry', 'france'), ('Mutate Stabbas', 'Uruk-Hai Pikemen', 'france'), ('Savage Mutates', 'Uruk Cleavers', 'france'),
       ('Mutate Arrer Boyz', 'Uruk-Hai Archers', 'france'), ('Mutate Big Uns', 'Berserkers', 'france'), ('Savage Big Uns', 'Orthanc Guard', 'france'),
       ('Black Orc Destroyers', 'Morgul Uruks', 'england'), ("Mutate Warlord's Guard", 'Uruk Bodyguards', 'england'),
       ('Mutate Boar Boyz', 'Wargs', 'france'), ('Mutate Boar Big Uns', 'Wargs', 'france')]
MOVE = [('Black Orcs', 'england')]       # lines move to kwarezm (faction replaced)
LINE = re.compile(r'^(?P<pre>\s*recruit_pool\s+")(?P<u>[^"]+)(?P<mid>"\s+)(?P<ini>\S+)(?P<s1>\s+)(?P<rep>\S+)(?P<s2>\s+)(?P<max>\S+)(?P<s3>\s+)(?P<exp>\S+)(?P<s4>\s+requires\s+)(?P<rest>.*)$')
FAC = re.compile(r'factions\s*\{([^}]*)\}')
def facs(rest):
    m = FAC.search(rest); return [x.strip() for x in m.group(1).split(',') if x.strip()] if m else []
def with_fac(rest): return FAC.sub('factions { kwarezm, }', rest, count=1)
by_tpl = collections.defaultdict(list)
for n, tpl, f in NEW: by_tpl[(tpl, f)].append(n)
edb = open(P, 'rb').read().decode('cp1252').split('\r\n')
out, stats = [], collections.Counter()
for l in edb:
    m = LINE.match(l)
    if not m: out.append(l); continue
    u, fl = m.group('u'), facs(m.group('rest'))
    handled = False
    for (tpl, f), names in by_tpl.items():
        if u == tpl and fl == [f]:
            for k, n in enumerate(names):
                ini, rep = m.group('ini'), m.group('rep')
                if k > 0: ini = '0'; rep = ('%.4f' % (float(rep) * 0.7)).rstrip('0').rstrip('.')
                out.append(m.group('pre') + n + m.group('mid') + ini + m.group('s1') + rep + m.group('s2') + m.group('max') + m.group('s3') + m.group('exp') + m.group('s4') + with_fac(m.group('rest')))
                stats['new: ' + n] += 1
    for mu, mf in MOVE:
        if u == mu and fl == [mf]:
            out.append(m.group('pre') + u + m.group('mid') + m.group('ini') + m.group('s1') + m.group('rep') + m.group('s2') + m.group('max') + m.group('s3') + m.group('exp') + m.group('s4') + with_fac(m.group('rest')))
            stats['moved from %s: %s' % (mf, u)] += 1; handled = True
    if not handled: out.append(l)
for n, tpl, f in NEW:
    if not stats['new: ' + n]: print('WARNING: no lines for', n, 'from', tpl, f)
print('EDB lines %d -> %d' % (len(edb), len(out)))
for k in sorted(stats): print('  %-44s %d' % (k, stats[k]))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write('\r\n'.join(out).encode('cp1252')); print('APPLIED')
