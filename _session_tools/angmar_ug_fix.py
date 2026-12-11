"""Remove armour_ug_levels from the 5 Angmar mixed units (a unit with a soldiers block must not have it: 'Expected formations').
usage: python angmar_ug_fix.py [--apply]   (restore: gen_angmar_ug.py --restore restores the pre-tier EDU)"""
import re, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
import angspecs
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
edu = open(P, 'rb').read().decode('cp1252')
for sp in angspecs.SPECS:
    pat = re.compile(r'(?m)^(type\s+' + re.escape(sp['name']) + r'\s*\r?\n(?:(?!type\s).*\r?\n)*?)armour_ug_levels[^\r\n]*\r?\n')
    edu, k = pat.subn(r'\1', edu, count=1)
    print(sp['name'], 'removed' if k else 'no line')
if '--apply' in sys.argv:
    open(P, 'wb').write(edu.encode('cp1252')); print('APPLIED')
else:
    print('[DRY RUN]')
