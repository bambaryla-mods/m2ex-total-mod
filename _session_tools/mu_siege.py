"""Ork Mutates siege: share Mordor's Ballista/Catapult with kwarezm.
 - export_descr_buildings.txt: `factions { england, }` -> `factions { england, kwarezm, }` on every Mordor Ballista/Catapult recruit_pool line
 - export_descr_unit.txt: kwarezm added to the ownership of Mordor Ballista and Mordor Catapult
Then run mu_textures.py / mu_cards.py to cover crew models and cards.
usage: python mu_siege.py [--apply] [--restore]   (backup: snap_mu_siege)"""
import os, re, shutil, sys
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
FILES = {'edb': D + r'\export_descr_buildings.txt', 'edu': D + r'\export_descr_unit.txt'}
SNAP = F2 + r'\snap_mu_siege'
if '--restore' in sys.argv:
    for k, p in FILES.items(): shutil.copy(SNAP + '\\' + k, p)
    print('restored'); sys.exit()
UNITS = ['Mordor Ballista', 'Mordor Catapult']
edb = open(FILES['edb'], 'rb').read().decode('cp1252').split('\r\n')
n = 0
for k, l in enumerate(edb):
    m = re.match(r'^\s*recruit_pool\s+"([^"]+)"', l)
    if m and m.group(1) in UNITS:
        new = re.sub(r'factions\s*\{\s*england,\s*\}', 'factions { england, kwarezm, }', l, count=1)
        if new != l: edb[k] = new; n += 1
print('EDB lines changed:', n)
edu = open(FILES['edu'], 'rb').read().decode('cp1252')
for u in UNITS:
    mm = re.search(r'(?m)^(type\s+' + re.escape(u) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?ownership\s+)([^\r\n]*)', edu); assert mm, u
    owners = [x.strip() for x in mm.group(2).split(',') if x.strip()]
    if 'kwarezm' not in owners:
        owners.append('kwarezm'); edu = edu[:mm.start(2)] + ', '.join(owners) + edu[mm.end(2):]
    print('  ownership', u, '->', ', '.join(owners))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edb'], 'wb').write('\r\n'.join(edb).encode('cp1252'))
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
print('APPLIED')
