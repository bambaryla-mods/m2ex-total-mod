import re, sys
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
import mixspecs, bkpspecs
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
t = open(P, 'rb').read().decode('cp1252')
S = {n: b for n, s, e, b in load_units('SS6.3')[1]}
K = {n: b for n, s, e, b in load_units('SS6bkp')[1]}
def csv(v): return [x.strip() for x in (v or '').split(';')[0].split(',') if x.strip()]
n = 0
for specs, SRC in ((mixspecs.SPECS, S), (bkpspecs.SPECS_BKP, K)):
    for sp in specs:
        m = re.search(r'(?m)^type\s+' + re.escape(sp['name']) + r'\s*\r?$', t)
        nx = re.search(r'(?m)^type\s', t[m.end():])
        end = m.end() + nx.start() if nx else len(t)
        blk = t[m.start():end]
        blk = re.sub(r'(?m)^armour_ug_models[^\r\n]*\r?\n', '', blk)
        lv = csv(re.search(r'(?m)^armour_ug_levels\s+([^\r\n]*)', blk).group(1))
        base = csv(SRC[sp['base']].split('armour_ug_models', 1)[1].split('\n', 1)[0]) if 'armour_ug_models' in SRC[sp['base']] else []
        models = [base[min(i, len(base) - 1)] for i in range(len(lv))] if base else None
        if not models:
            sd = SRC[sp['base']].split('soldier', 1)[1].split(',')[0].strip(); models = [sd] * len(lv)
        lm = re.search(r'(?m)^(armour_ug_levels[^\r\n]*)(\r?\n)', blk)
        blk = blk[:lm.end()] + 'armour_ug_models ' + ', '.join(models) + lm.group(2) + blk[lm.end():]
        t = t[:m.start()] + blk + t[end:]; n += 1
open(P, 'wb').write(t.encode('cp1252'))
i = t.index('type             European Survivor Mailed Knights')
j = t.index('armour_ug_levels', i)
print(n, 'units;'); print(t[j - 60:j + 330])
