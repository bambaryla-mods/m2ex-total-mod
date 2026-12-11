"""Test/fix: M2EX crashed in AI_GLOBAL_PRODUCTION_CONTROLLER::pr_region_production_type_get_new at the papal faction init after B3.
Hypothesis: the `wasteland` region has no settlement.  This makes Wasteland_Province a NORMAL region instead: settlement 'Wasteland', a black marker pixel deep inside
the (1,1,1) area of map_regions.tga (ground is impassable there), a rebel settlement in descr_strat, a name key.
usage: python waste_settlement.py [--apply] [--restore]   (backup: snap_waste)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from newregions_lib import *
from scipy import ndimage
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SNAP = F2 + r'\snap_waste'
CAMP = MD + r'\world\maps\campaign\imperial_campaign'
TXT = MD + r'\text\imperial_campaign_regions_and_settlement_names.txt'
FILES = [M + r'\map_regions.tga', M + r'\map.rwm', M + r'\descr_regions.txt', CAMP + r'\descr_strat.txt', TXT, CAMP + r'\descr_regions_and_settlement_name_lookup.txt']
if '--restore' in sys.argv:
    for p in FILES:
        d = SNAP + '\\' + os.path.relpath(p, MD)
        if os.path.exists(d): shutil.copy(d, p)
    if os.path.exists(TXT + '.strings.bin'): os.remove(TXT + '.strings.bin')
    print('restored'); sys.exit()
img = Image.open(M + r'\map_regions.tga').convert('RGB'); a = np.array(img); k = key(a)
waste = k == 65793
dist = ndimage.distance_transform_edt(np.pad(waste, 1))[1:-1, 1:-1]      # pad so the map edge counts as an edge
y, x = np.unravel_index(dist.argmax(), dist.shape)
print('marker pixel at x=%d y=%d (row from top), distance to edge %.1f' % (x, y, dist[y, x]))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
for p in FILES:
    d = SNAP + '\\' + os.path.relpath(p, MD)
    if os.path.exists(p) and not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
a[y, x] = (0, 0, 0)
Image.fromarray(a).save(M + r'\map_regions.tga', compression='raw')
raw = open(M + r'\map_regions.tga', 'rb').read()
if raw.endswith(b'TRUEVISION-XFILE.\x00'): open(M + r'\map_regions.tga', 'wb').write(raw[:-26])
if os.path.exists(M + r'\map.rwm'): os.remove(M + r'\map.rwm')
t = open(M + r'\descr_regions.txt', 'rb').read().decode('latin-1')
old = 'Wasteland_Province\r\n\twasteland\r\n\t1 1 1\r\n'
assert old in t
new = ('Wasteland_Province\r\n\tWasteland\r\n\tspain\r\n\tSpanish_Rebels\r\n\t1 1 1\r\n\tspain, no_pirates\r\n\t5\r\n\t4\r\n'
       '\treligions { orcish 0 elvish 0 eneidain 0 southron 0 heretic 100 dwarves 0 polish 0 evil 0 northmen 0 rhun 0 }\r\n')
open(M + r'\descr_regions.txt', 'wb').write(t.replace(old, new).encode('latin-1'))
s = open(CAMP + r'\descr_strat.txt', 'rb').read().decode('latin-1'); i = s.index('; >>>> start of diplomacy section <<<<')
blk = ('settlement\r\n{\r\n\tlevel town\r\n\tregion Wasteland_Province\r\n\r\n\tyear_founded 0\r\n\tpopulation 1200\r\n\tplan_set default_set\r\n\tfaction_creator spain\r\n'
       '\tbuilding\r\n\t{\r\n\t\ttype core_building wooden_pallisade\r\n\t}\r\n}\r\n')
open(CAMP + r'\descr_strat.txt', 'wb').write((s[:i].rstrip('\r\n') + '\r\n' + blk + '\r\n' + s[i:]).encode('latin-1'))
tb = open(TXT, 'rb').read(); tt = tb[2:].decode('utf-16-le')
tt = tt.rstrip('\r\n') + '\r\n{Wasteland}Wasteland\r\n'
open(TXT, 'wb').write(b'\xff\xfe' + tt.encode('utf-16-le'))
if os.path.exists(TXT + '.strings.bin'): os.remove(TXT + '.strings.bin')
lp = CAMP + r'\descr_regions_and_settlement_name_lookup.txt'
lt = open(lp, 'rb').read().decode('latin-1'); open(lp, 'wb').write((lt.rstrip('\r\n') + '\r\nWasteland_Province\r\nWasteland\r\n').encode('latin-1'))
print('APPLIED; map_regions.tga size', os.path.getsize(M + r'\map_regions.tga'))
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
