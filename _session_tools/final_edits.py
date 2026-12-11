import re, sys, shutil, os
F = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
sys.path.insert(0, F)
P = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
os.makedirs(F + r'\snap_final', exist_ok=True)
if not os.path.exists(F + r'\snap_final\edu'):
    shutil.copy(P, F + r'\snap_final\edu')
t = open(P, 'rb').read().decode('cp1252')

# 1. Hungarian knight models out of S1 / S2 (all tiers)
DROP = {'e_chivalric_knights', 'e_chivalric_knights_ug1', 'dismounted_e_chivalric_knights', 'dismounted_e_chivalric_knights_ug1'}
for name in ('European Survivor Foot Knights', 'European Survivor Knights'):
    m = re.search(r'(?m)^type\s+' + re.escape(name) + r'\s*\r?$', t)
    nx = re.search(r'(?m)^type\s', t[m.end():])
    end = m.end() + nx.start() if nx else len(t)
    blk = t[m.start():end]
    lines = blk.split('\n')
    keep = [l for l in lines if l.strip().rstrip('\r').lower() not in DROP]
    print(name, 'removed', len(lines) - len(keep), 'model lines')
    t = t[:m.start()] + '\n'.join(keep) + t[end:]

# 2. rebel pool units: give 'slave' ownership back
rb = open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\descr_rebel_factions.txt', 'rb').read().decode('cp1252')
units = sorted(set(re.findall(r'(?m)^unit\s+(.+?)\s*$', rb)))
fixed = []
for u in units:
    m = re.search(r'(?m)^type\s+' + re.escape(u) + r'\s*\r?$', t)
    if not m: print('unit not found', u); continue
    nx = re.search(r'(?m)^type\s', t[m.end():])
    end = m.end() + nx.start() if nx else len(t)
    blk = t[m.start():end]
    om = re.search(r'(?m)^(ownership\s+)([^\r\n]*?)(\s*)$', blk)
    owners = [x.strip() for x in om.group(2).split(',') if x.strip()]
    if 'slave' not in owners:
        owners.append('slave')
        blk = blk[:om.start()] + om.group(1) + ', '.join(owners) + blk[om.end():]
        t = t[:m.start()] + blk + t[end:]
        fixed.append(u)
print('slave ownership restored for', len(fixed), ':', fixed)
open(P, 'wb').write(t.encode('cp1252'))
