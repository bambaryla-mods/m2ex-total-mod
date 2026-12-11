from edu import *
raw = open(BASE + r'\SS6.3\data\export_descr_unit.txt','rb').read().decode('cp1252')
print(raw.count('\r\n'), raw.count('\n'))
import re
for m in re.finditer(r'^armour_ug_levels[^\r\n]*\r?\n[^\r\n]*', raw, re.M):
    if 'Halberdmen_ost' in m.group(0) : print(repr(m.group(0)))
