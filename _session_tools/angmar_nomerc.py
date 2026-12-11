"""Strip mercenary_unit from the 5 Angmar mixed units (the engine then uses the portugal texture groups instead of 'merc').
usage: python angmar_nomerc.py [--apply] [--restore]"""
import re, sys, os, shutil
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
import angspecs
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
SNAP = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools\snap_angmar3'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edu', P); print('restored'); sys.exit()
edu = open(P, 'rb').read().decode('cp1252')
n = 0
for sp in angspecs.SPECS:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(sp['name']) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?attributes\s+)([^\r\n]*)')
    m = pat.search(edu)
    attrs = [x.strip() for x in m.group(2).split(',') if x.strip() and x.strip() != 'mercenary_unit']
    edu = edu[:m.start(2)] + ', '.join(attrs) + edu[m.end(2):]
    n += 1
    print(sp['name'], '->', ', '.join(attrs))
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\edu'): shutil.copy(P, SNAP + r'\edu')
    open(P, 'wb').write(edu.encode('cp1252')); print('APPLIED', n)
else:
    print('[DRY RUN]')
