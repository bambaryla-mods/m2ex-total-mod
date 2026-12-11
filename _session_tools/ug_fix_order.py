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
    blk = t[m.start():end]
    lm = re.search(r'(?m)^(armour_ug_levels[^\r\n]*)(\r?\n)', blk)
    line, nl = lm.group(1), lm.group(2)
    blk = blk[:lm.start()] + blk[lm.end():]
    om = re.search(r'(?m)^ownership', blk)
    blk = blk[:om.start()] + line + nl + blk[om.start():]
    t = t[:m.start()] + blk + t[end:]
    n += 1
open(P, 'wb').write(t.encode('cp1252'))
i = t.index('type             Northmen Heavy Infantry A')
print(n, 'units fixed'); print(t[i:i + 1100])
