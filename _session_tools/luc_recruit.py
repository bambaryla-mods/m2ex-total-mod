"""Recruit lines for the Lucium test pull: every unit gen_lucium.py added becomes recruitable by Poland in all 16 levels of the four school buildings
(polish_nation, roman_nation, british_nation, burgher_nation), no event / religion gating (test pull). Marked with `; LUCIUM`.
usage: python luc_recruit.py [--apply] [--restore]   (backup: snap_lucium\\edb)"""
import re, sys, os, json, shutil
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
EDB = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\data\export_descr_buildings.txt'
SNAP = F2 + r'\snap_lucium\edb'
SCHOOLS = ['polish_nation', 'roman_nation', 'british_nation', 'burgher_nation']
if '--restore' in sys.argv:
    shutil.copy(SNAP, EDB); print('restored'); sys.exit()
ported = json.load(open(F2 + r'\lucium_plan.json'))['ported']
EDU = open(EDB.replace('export_descr_buildings', 'export_descr_unit'), 'rb').read().decode('cp1252')
def cost(u):
    m = re.search(r'(?ms)^type\s+' + re.escape(u) + r'\s*\r?\n.*?^stat_cost\s+\d+,\s*(\d+)', EDU); return int(m.group(1))
lines = []
for u in ported:
    c = cost(u)
    ini, rep, mx = ('2', '0.5', '4') if c < 1000 else (('1', '0.25', '3') if c < 2000 else ('1', '0.15', '2'))
    lines.append('\t\t\t\trecruit_pool "%s"  %s   %s   %s  0  requires factions { poland, }  ; LUCIUM' % (u, ini, rep, mx))
txt = open(EDB, 'rb').read().decode('cp1252')
assert '; LUCIUM' not in txt, 'already applied'
src = txt.split('\r\n'); out = []; cur = None; n = 0
for l in src:
    m = re.match(r'^building\s+(\S+)', l)
    if m: cur = m.group(1)
    out.append(l)
    if cur in SCHOOLS and re.match(r'^\s*recruitment_slots\s+\d+', l):
        out += lines; n += 1
print('inserted %d lines x %d level blocks' % (len(lines), n))
assert n == 16, n
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
os.makedirs(os.path.dirname(SNAP), exist_ok=True)
if not os.path.exists(SNAP): shutil.copy(EDB, SNAP)
open(EDB, 'wb').write('\r\n'.join(out).encode('cp1252'))
print('APPLIED')
