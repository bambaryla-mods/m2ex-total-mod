"""Move the 6 beast units to the slave (rebel) faction and swap them into descr_rebel_factions.txt.
usage: python rebels_beast.py [--apply] [--restore]   (backups in snap_rebels)"""
import re, sys, os, shutil, collections
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_rebels'
FILES = {'edu': M + r'\export_descr_unit.txt', 'rebel': M + r'\descr_rebel_factions.txt'}
NEW = ['Ungor Herd', 'Ungor Spearmen', 'Ungor Raiders', 'Gor Herd', 'Gor Shieldbearers', 'Bestigor Herd']
if '--restore' in sys.argv:
    for k, p in FILES.items():
        shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    sys.exit()

edu = open(FILES['edu'], 'rb').read().decode('cp1252')
n_own = 0
for u in NEW:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(u) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?ownership\s+)[^\r\n]*')
    edu, k = pat.subn(lambda m: m.group(1) + 'slave', edu, count=1)
    n_own += k
print('ownership set to slave for', n_own, 'of', len(NEW), 'units')

# roster swap: per-occurrence cycles so the rosters get a mix of ungors, gors and the odd bestigor
cyc = collections.defaultdict(int)
CYCLES = {
    'Vampire skeleton': ['Ungor Herd', 'Gor Herd', 'Ungor Herd', 'Gor Shieldbearers', 'Ungor Herd', 'Bestigor Herd'],
    'Vampire skeleton spears': ['Ungor Spearmen'],
    'Snaga Skirmishers': ['Ungor Raiders'],
    'Peasants': ['Ungor Herd', 'Gor Herd'],
}
reb = open(FILES['rebel'], 'rb').read().decode('cp1252')
cnt = collections.Counter()
def sub(m):
    name = m.group(2).strip()
    if name in CYCLES:
        c = CYCLES[name]
        new = c[cyc[name] % len(c)]; cyc[name] += 1; cnt[(name, new)] += 1
        return m.group(1) + new + m.group(3)
    return m.group(0)
reb2 = re.sub(r'(?m)^(unit\s+)(\S[^\r\n;]*?)(\s*(?:;[^\r\n]*)?)(?=\r?$)', sub, reb)
for (a, b), c in sorted(cnt.items()):
    print('  %-26s -> %-18s x%d' % (a, b, c))
print('roster lines replaced:', sum(cnt.values()))
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(FILES['rebel'], 'wb').write(reb2.encode('cp1252'))
print('APPLIED')
