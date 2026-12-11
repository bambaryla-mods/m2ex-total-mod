import re, sys
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
import mixspecs, bkpspecs
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
t = open(P, 'rb').read().decode('cp1252')
n = 0
for sp in mixspecs.SPECS + bkpspecs.SPECS_BKP:
    m = re.search(r'(?m)^type\s+' + re.escape(sp['name']) + r'\s*\r?$', t)
    nx = re.search(r'(?m)^type\s', t[m.end():])
    end = m.end() + nx.start() if nx else len(t)
    blk = re.sub(r'(?m)^armour_ug_(levels|models)[^\r\n]*\r?\n', '', t[m.start():end])
    t = t[:m.start()] + blk + t[end:]; n += 1
open(P, 'wb').write(t.encode('cp1252'))
print(n, 'units cleaned; remaining armour_ug lines in mixed blocks:', sum(1 for sp in mixspecs.SPECS + bkpspecs.SPECS_BKP if re.search(r'armour_ug', t[t.index('type             ' + sp['name']):].split('\ntype ')[0])))
