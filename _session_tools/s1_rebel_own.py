import re, sys, collections
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
from edu import *
def own(path):
    t = open(path, 'rb').read().decode('cp1252')
    idx = [m.start() for m in re.finditer(r'(?m)^type\s', t)]
    d = {}
    for i, s in enumerate(idx):
        e = idx[i + 1] if i + 1 < len(idx) else len(t)
        b = t[s:e]; n = re.match(r'type\s+(.+?)\s*$', b.split('\n')[0]).group(1)
        m = re.search(r'(?m)^ownership\s+([^\r\n;]*)', b)
        d[n] = tuple(x.strip() for x in m.group(1).split(',') if x.strip()) if m else None
    return d
old = own(F + r'\snap_base\export_descr_unit.txt'); new = own(BASE + r'\SS6.3\data\export_descr_unit.txt')
rb = open(BASE + r'\SS6.3\data\descr_rebel_factions.txt', 'rb').read().decode('cp1252')
units = sorted(set(re.findall(r'(?m)^unit\s+(.+?)\s*$', rb)))
print('rebel units:', len(units))
for u in units:
    if old.get(u) != new.get(u): print('  changed:', u, old.get(u), '->', new.get(u))
bad = [u for u in units if 'slave' not in (new.get(u) or ())]
print('rebel units not owned by slave now:', len(bad), bad[:8])
badold = [u for u in units if 'slave' not in (old.get(u) or ())]
print('... in the first snapshot:', len(badold), badold[:8])
print('Vampire skeleton now:', new.get('Vampire skeleton'))
