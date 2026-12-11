"""B3 fix 2: four port markers were on sea tiles (engine: 'manually move this port ... in the sea'): Saraychik (442,104), Derbent (419,130), Rodosto (278,132), Ragusa (204,134).
Each is moved to the nearest land pixel of its own region that touches the sea. Ragusa's old port ended up inside the new Zara region; Ragusa gets this new one.
usage: python ports_fix.py [--apply] [--restore]   (backup: snap_ports)"""
import os, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from newregions_lib import *
from newregions_names import NEW
from scipy import ndimage
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SNAP = F2 + r'\snap_ports'
LIVE = M + r'\map_regions.tga'
if '--restore' in sys.argv:
    shutil.copy(SNAP + r'\map_regions.tga', LIVE); print('restored'); sys.exit()
SN = F2 + r'\snap_regions\world\maps\base'
G0 = np.array(Image.open(SN + r'\map_ground_types.tga').convert('RGB'))
img = np.array(Image.open(LIVE).convert('RGB')); K = key(img); H, W = K.shape
SEAK = 41 * 65536 + 140 * 256 + 233
sea = K == SEAK
FEAT = np.array(Image.open(M + r'\map_features.tga').convert('RGB')); river = (FEAT == (0, 0, 255)).all(axis=2)
regs = regions()
inv = {v: k for k, v in NEW.items()}
def ck(c): return c[0] * 65536 + c[1] * 256 + c[2]
targets = {(442, 104): inv['Saraychik'], (419, 130): inv['Derbent'], (278, 132): inv['Rodosto'], (204, 134): [c for c, r in regs.items() if r['name'] == 'Ragusa_Province'][0]}
BAD = {(196, 0, 0), (64, 64, 64)}
plan = []
for (px, py), col in targets.items():
    mask = K == ck(col)
    coast = ndimage.binary_dilation(sea, structure=ndimage.generate_binary_structure(2, 1)) & mask
    land = [(int(x), int(y)) for y, x in zip(*np.nonzero(coast)) if tuple(G0[2 * int(y) + 1, 2 * int(x) + 1].tolist()) not in BAD and not river[y, x]]
    spaced = [p for p in land if not any(int(K[p[1] + dy, p[0] + dx]) in (0, 16777215) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if 0 <= p[1] + dy < H and 0 <= p[0] + dx < W and (dy or dx))]
    cands = spaced or land
    if not cands:
        print('   (%s has no coastal land pixel: %d region px, %d touching sea)' % (regs.get(col, {}).get('name', col), int(mask.sum()), int(coast.sum())))
        plan.append(((px, py), col, None)); continue
    best = min(cands, key=lambda p: abs(p[0] - px) + abs(p[1] - py))
    plan.append(((px, py), col, best))
for old, col, new in plan: print('port', old, '->', new, '| region', regs.get(col, {}).get('name', col))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
if any(p[2] is None for p in plan): print('no coastal land pixel for some port - aborting'); sys.exit(1)
os.makedirs(SNAP, exist_ok=True)
if not os.path.exists(SNAP + r'\map_regions.tga'): shutil.copy(LIVE, SNAP + r'\map_regions.tga')
a = img.copy()
for (ox, oy), col, (nx, ny) in plan:
    a[oy, ox] = (41, 140, 233)         # the old white pixel was on a sea tile: back to sea
    a[ny, nx] = (255, 255, 255)
Image.fromarray(a).save(LIVE, compression='raw')
raw = open(LIVE, 'rb').read()
if raw.endswith(b'TRUEVISION-XFILE.\x00'): open(LIVE, 'wb').write(raw[:-26])
if os.path.exists(M + r'\map.rwm'): os.remove(M + r'\map.rwm')
print('APPLIED')
