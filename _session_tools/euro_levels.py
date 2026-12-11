"""armour_ug_levels (+ armour_ug_models) for the `soldiers` units whose `armour N` pools must switch models.
 1. the 27 European regiments get `armour_ug_levels` directly AFTER stat_cost (standard position; the first attempt put it after `attributes` -> "Expected formations")
 2. every `soldiers` unit that has armour_ug_levels but no armour_ug_models gets one right after it (engine: without it "Ownership missing from unit type"):
    one name per level = the first model of the matching pool (default, armour 1, armour 2 ...)
Levels come from euro_plan.json (the part with the most levels); count == number of tiers.
usage: python euro_levels.py [--apply] [--restore]   (backup: snap_eurolevels; run AFTER gen_polswap, which restores the EDU from its own snapshot)"""
import re, sys, os, json, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
E = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_unit.txt'
SNAP = F2 + r'\snap_eurolevels'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\edu', E); print('restored'); sys.exit()
edu = open(E, 'rb').read().decode('cp1252'); n = 0
for sp in json.load(open(F2 + r'\euro_plan.json')):
    m = re.search(r'(?ms)^type\s+' + re.escape(sp['name']) + r'\s*\r?\n.*?(?=^type\s|\Z)', edu); assert m, sp['name']
    blk = m.group(0)
    if re.search(r'(?m)^armour_ug_levels', blk): continue
    assert len(sp['levels']) == len(sp['tiers_n']), sp['name']
    nb = re.sub(r'(?m)^(stat_cost[^\r\n]*)(\r?\n)', lambda q: q.group(1) + q.group(2) + 'armour_ug_levels ' + ', '.join(sp['levels']) + q.group(2), blk, count=1)
    edu = edu[:m.start()] + nb + edu[m.end():]; n += 1
print('regiments given armour_ug_levels:', n)
n2 = 0
def add_models(m):
    global n2
    blk = m.group(0)
    sb = re.search(r'(?ms)^soldiers\s+[^\r\n]*\r?\n\{(.*?)^\}', blk)
    lv = re.search(r'(?m)^armour_ug_levels([^\r\n]*)', blk)
    if not sb or not lv or re.search(r'(?m)^armour_ug_models', blk): return blk
    pools = {}
    for pm in re.finditer(r'(?ms)^\s+(default|armour\s+(\d+))\s*\r?\n\s*\{(.*?)\}', sb.group(1)):
        names = [x for x in re.split(r'\s+', pm.group(3).strip()) if x]
        pools[0 if pm.group(1) == 'default' else int(pm.group(2))] = names[0]
    cnt = len([x for x in lv.group(1).split(',') if x.strip()])
    models = [pools.get(k, pools[max(pools)]) for k in range(cnt)]
    n2 += 1
    return re.sub(r'(?m)^(armour_ug_levels[^\r\n]*)(\r?\n)', lambda q: q.group(1) + q.group(2) + 'armour_ug_models ' + ', '.join(models) + q.group(2), blk, count=1)
edu = re.sub(r'(?ms)^type\s+.*?(?=^type\s|\Z)', add_models, edu)
print('soldiers units given armour_ug_models:', n2)
if '--apply' in sys.argv:
    os.makedirs(SNAP, exist_ok=True)
    if not os.path.exists(SNAP + r'\edu'): shutil.copy(E, SNAP + r'\edu')
    open(E, 'wb').write(edu.encode('cp1252')); print('APPLIED')
else: print('[DRY RUN]')
