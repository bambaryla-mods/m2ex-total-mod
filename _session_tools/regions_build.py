"""B3: build the map regions painted in map_regions_.tga (39 new regions + colour 1,1,1 wasteland).
 1. map_regions_.tga -> map_regions.tga; map.rwm deleted (regenerates on next start)
 2. descr_regions.txt: 39 new regions copying the parent region's culture/rebels/religions; Wasteland_Province (`wasteland`, colour 1 1 1)
 3. regions_and_settlement_names text (+ campaign lookup file): names for the new regions
 4. descr_strat.txt: one rebel (slave) settlement per new region (town + wooden palisade, faction_creator = parent's)
 5. map_ground_types.tga: every non-sea pixel under the wasteland -> (64,64,64) impassable_land (visible, not crossable)
usage: python regions_build.py [--apply] [--restore]   (backup: snap_regions)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from newregions_lib import *
from newregions_names import NEW, WASTE_NAME
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SNAP = F2 + r'\snap_regions'
CAMP = MD + r'\world\maps\campaign\imperial_campaign'
FILES = [M + r'\map_regions.tga', M + r'\map.rwm', M + r'\descr_regions.txt', M + r'\map_ground_types.tga',
         MD + r'\text\imperial_campaign_regions_and_settlement_names.txt', MD + r'\text\imperial_campaign_regions_and_settlement_names.txt.strings.bin',
         CAMP + r'\descr_regions_and_settlement_name_lookup.txt', CAMP + r'\descr_strat.txt']
APPLY = '--apply' in sys.argv
if '--restore' in sys.argv:
    for p in FILES:
        d = SNAP + '\\' + os.path.relpath(p, MD)
        if os.path.exists(d): shutil.copy(d, p)
        elif os.path.exists(p) and p.endswith('.strings.bin'): os.remove(p)
    print('restored (map.rwm restored from backup too)'); sys.exit()

out, regs, dn = analyse()
assert len(out) == len(NEW) == 39 and all(r['rgb'] in NEW for r in out)
# ---- descr_regions entries
dr_new = []
for r in sorted(out, key=lambda r: NEW[r['rgb']]):
    p = r['parent']; n = NEW[r['rgb']]
    lines = p['tail'].split('\r\n')                      # first line = tags; drop the parent-only ones (wonders, crusade/jihad targets, chapter houses, capitalised names)
    keep = [x.strip() for x in lines[0].split(',') if x.strip() and not re.fullmatch(r'wonder\d+|crusade|jihad|crusader|horde_target|silk_road|[A-Z]\w*|\w*chapter_house', x.strip())]
    tail = '\t' + ', '.join(keep) + '\r\n' + '\r\n'.join(lines[1:])
    dr_new.append('%s_Province\r\n\t%s\r\n\t%s\r\n\t%s\r\n\t%d %d %d\r\n%s' % (n, n, p['creator'], p['rebels'], *r['rgb'], tail))
dr_new.append('%s_Province\r\n\twasteland\r\n\t1 1 1\r\n' % WASTE_NAME)
print('descr_regions: +%d regions (+ wasteland); sample:\n%s' % (len(NEW), dr_new[0]))
# ---- settlements
def settle(n, creator):
    return ('settlement\r\n{\r\n\tlevel town\r\n\tregion %s_Province\r\n\r\n\tyear_founded 0\r\n\tpopulation 1200\r\n\tplan_set default_set\r\n\tfaction_creator %s\r\n'
            '\tbuilding\r\n\t{\r\n\t\ttype core_building wooden_pallisade\r\n\t}\r\n}\r\n') % (n, creator)
st_new = ''.join(settle(NEW[r['rgb']], r['parent']['creator']) for r in sorted(out, key=lambda r: NEW[r['rgb']]))
# ---- ground types
b = np.array(Image.open(M + r'\map_regions_.tga').convert('RGB')); kb = key(b)
waste = kb == 65793
g = np.array(Image.open(M + r'\map_ground_types.tga').convert('RGB')); GH, GW = g.shape[:2]
up = np.kron(waste.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
pad = np.zeros((GH, GW), bool); pad[:up.shape[0], :up.shape[1]] = up
sea = (g == 0).all(axis=2); paint = pad & ~sea & ~(g == 64).all(axis=2)
print('ground types: %d wasteland px, %d already impassable, %d sea kept, %d repainted to (64,64,64)' % (int(pad.sum()), int((pad & (g == 64).all(axis=2)).sum()), int((pad & sea).sum()), int(paint.sum())))
if not APPLY: print('[DRY RUN]'); sys.exit()

for p in FILES:
    d = SNAP + '\\' + os.path.relpath(p, MD)
    if os.path.exists(p) and not os.path.exists(d): os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy(p, d)
shutil.copy(M + r'\map_regions_.tga', M + r'\map_regions.tga')
if os.path.exists(M + r'\map.rwm'): os.remove(M + r'\map.rwm')
t = open(M + r'\descr_regions.txt', 'rb').read().decode('latin-1')
open(M + r'\descr_regions.txt', 'wb').write((t.rstrip('\r\n') + '\r\n' + ''.join(dr_new)).encode('latin-1'))
tp = MD + r'\text\imperial_campaign_regions_and_settlement_names.txt'
tb = open(tp, 'rb').read(); utf16 = tb[:2] == b'\xff\xfe'
tt = tb[2:].decode('utf-16-le') if utf16 else tb.decode('latin-1')
add = ''.join('{%s_Province}%s\r\n{%s}%s\r\n' % (n, n, n, n) for n in sorted(NEW.values())) + '{%s_Province}The Wastes\r\n' % WASTE_NAME
tt = tt.rstrip('\r\n') + '\r\n' + add
open(tp, 'wb').write((b'\xff\xfe' + tt.encode('utf-16-le')) if utf16 else tt.encode('latin-1'))
if os.path.exists(tp + '.strings.bin'): os.remove(tp + '.strings.bin')
lp = CAMP + r'\descr_regions_and_settlement_name_lookup.txt'
lt = open(lp, 'rb').read().decode('latin-1')
open(lp, 'wb').write((lt.rstrip('\r\n') + '\r\n' + ''.join('%s_Province\r\n%s\r\n' % (n, n) for n in sorted(NEW.values()))).encode('latin-1'))
sp = CAMP + r'\descr_strat.txt'
s = open(sp, 'rb').read().decode('latin-1'); i = s.index('; >>>> start of diplomacy section <<<<')
open(sp, 'wb').write((s[:i].rstrip('\r\n') + '\r\n' + st_new + '\r\n' + s[i:]).encode('latin-1'))
g[paint] = (64, 64, 64)
Image.fromarray(g).save(M + r'\map_ground_types.tga', compression='raw')
print('ground types file size:', os.path.getsize(M + r'\map_ground_types.tga'), '(original %d)' % os.path.getsize(SNAP + r'\world\maps\base\map_ground_types.tga'))
print('APPLIED')
