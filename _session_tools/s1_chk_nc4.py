from edu import *
text, units = load_units('SS6.3')
import re
for n,s,e,b in units:
    if re.search(r'\bnorthern_captain\b', b): print(n, '|', field(b,'ownership'), '| merc' if 'mercenary_unit' in b else '')
print('--- venice-owned units with officers:')
for n,s,e,b in units:
    if 'venice' in (field(b,'ownership') or '') and 'officer' in b:
        print(n, [l.split()[1] for l in b.splitlines() if l.startswith('officer')])
