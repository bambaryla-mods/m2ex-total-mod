"""Drop the Rhudaur units from Angmar (portugal): remove portugal from their ownership (units stay for mercenary pools) and swap EDB recruit lines.
usage: python angmar_drop.py [--apply] [--restore]   (backups in snap_angmar2)"""
import re, sys, os, shutil
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
import angspecs
D = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_angmar2'
FILES = {'edu': D + r'\export_descr_unit.txt', 'edb': D + r'\export_descr_buildings.txt'}
if '--restore' in sys.argv:
    for k, p in FILES.items():
        shutil.copy(SNAP + '\\' + k, p); print('restored', k)
    sys.exit()
edu = open(FILES['edu'], 'rb').read().decode('cp1252')
for u in angspecs.DROP:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(u) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?ownership\s+)([^\r\n]*)')
    m = pat.search(edu)
    own = [x.strip() for x in m.group(2).split(',') if x.strip()]
    new = [x for x in own if x != 'portugal'] or ['slave']
    print('%-20s ownership %-28s -> %s' % (u, ', '.join(own), ', '.join(new)))
    edu = edu[:m.start(2)] + ', '.join(new) + edu[m.end(2):]
edb = open(FILES['edb'], 'rb').read().decode('cp1252')
n = 0
for old, new in angspecs.RECRUIT_SWAP.items():
    edb, k = re.subn(r'recruit_pool\s+"' + re.escape(old) + r'"(?=[^\r\n]*factions\s*\{\s*portugal)', 'recruit_pool "' + new + '"', edb)
    n += k
print('EDB recruit lines swapped:', n)
if '--apply' not in sys.argv:
    print('[DRY RUN]'); sys.exit()
os.makedirs(SNAP, exist_ok=True)
for k, p in FILES.items():
    if not os.path.exists(SNAP + '\\' + k): shutil.copy(p, SNAP + '\\' + k)
open(FILES['edu'], 'wb').write(edu.encode('cp1252'))
open(FILES['edb'], 'wb').write(edb.encode('cp1252'))
print('APPLIED')
