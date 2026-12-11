"""Svartalfar siege recruit lines: clones of existing lines for the new Svartalf siege units.
 Bolt Thrower <- 'Dwarf Ballista', Grudge Thrower <- 'Dwarf Catapult' (D&C dwarf lines, factions replaced by svarta); Cannon <- Poland's 'Arnor Cannon' lines; Flame Cannon + Organ Gun <- Poland's 'Empire Mortar' lines.
usage: python gen_svarta_siege.py [--apply] [--restore]   (backup: snap_svsiege)"""
import re, sys, os, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_buildings.txt'; SNAP = F2 + r'\snap_svsiege\export_descr_buildings.txt'
if '--restore' in sys.argv: shutil.copy(SNAP, P); print('restored'); sys.exit(0)
MAP = {'Dwarf Ballista': ['Svartalf Bolt Thrower'], 'Dwarf Catapult': ['Svartalf Grudge Thrower'], 'Arnor Cannon': ['Svartalf Cannon'], 'Empire Mortar': ['Svartalf Flame Cannon', 'Svartalf Organ Gun']}
edb = open(P, 'rb').read().decode('cp1252').split('\r\n'); out = []; n = 0
for l in edb:
    out.append(l)
    m = re.match(r'^(\s*recruit_pool\s+")([^"]+)(".*?requires\s+)factions\s*\{\s*(\w+),\s*\}(.*)$', l)
    if m and m.group(2) in MAP and m.group(4) in ('moors', 'poland'):
        for nn in MAP[m.group(2)]: out.append(m.group(1) + nn + m.group(3) + 'factions { svarta, }' + m.group(5)); n += 1
print('lines cloned:', n)
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit(0)
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(P, SNAP)
open(P, 'wb').write('\r\n'.join(out).encode('cp1252')); print('APPLIED')
