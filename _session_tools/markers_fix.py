"""B3 fix: the engine rejected settlement markers that sit on sea (196,0,0) or on ground types no original settlement uses, or that have no valid tile.
 - allowed ground = the ground types (3x3 around the pixel) under the 209 ORIGINAL markers
 - every NEW region whose marker is not valid is moved to the valid interior pixel nearest to where you put it
 - wasteland back to the plain `wasteland` entry (no settlement); ground under it: everything except sea (196,0,0) -> (64,64,64)
usage: python markers_fix.py [--apply]   (starts from the snap_regions / snap_waste backups; run waste_settlement.py --restore first)"""
import os, re, shutil, sys
sys.path.insert(0, r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools')
from newregions_lib import *
from newregions_names import NEW
from scipy import ndimage
from collections import Counter
F2 = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3\_session_tools'
SN = F2 + r'\snap_regions\world\maps\base'
SEA = (196, 0, 0)
IMG = np.array(Image.open(M + r'\map_regions_.tga').convert('RGB'))          # the user's painted map (markers where the user put them)
G0 = np.array(Image.open(SN + r'\map_ground_types.tga').convert('RGB'))      # original ground types
K = key(IMG); H, W = K.shape
OLD = key(np.array(Image.open(SN + r'\map_regions.tga').convert('RGB')))
def blk(x, y): return [tuple(v) for v in G0[2 * y:2 * y + 3, 2 * x:2 * x + 3].reshape(-1, 3).tolist()]
# engine reasons seen in system.log: PLACEMENT_IN_DENSE_FOREST (0,64,0), ON_IMPASSABLE (64,64,64), TOO_MOUNTAINOUS (98,65,65)/(196,128,128), IN_RIVER (map_features blue), sea (196,0,0)
BAD = {SEA, (0, 64, 0), (64, 64, 64), (98, 65, 65), (196, 128, 128)}
FEAT = np.array(Image.open(M + r'\map_features.tga').convert('RGB'))
river = (FEAT == (0, 0, 255)).all(axis=2)
river_near = ndimage.binary_dilation(river, iterations=1)
def valid_ground(x, y): return not any(c in BAD for c in blk(x, y)) and not river_near[y, x]
def valid_centre(x, y): return tuple(G0[2 * y + 1, 2 * x + 1].tolist()) not in BAD and not river[y, x]
FAILED = {'Skye', 'Rodosto', 'Messina', 'Ufa', 'Chester', 'Augsburg', 'Munkacs', 'Linz', 'Vidin', 'Bastia', 'Rimini', 'Ustyug'}   # rejected by the engine in the 23:05 start
marks_new = [(int(x), int(y)) for y, x in zip(*np.nonzero(K == 0))]
other = lambda p, mk: [m for m in mk if m != p]
out, regs, dn = analyse()
plan = []
for r in sorted(out, key=lambda r: NEW[r['rgb']]):
    c = r['rgb']; ck = c[0] * 65536 + c[1] * 256 + c[2]
    mask = K == ck
    cur = r['black'][0] if r['black'] else None
    interior = ndimage.binary_erosion(mask, iterations=1)
    dist = ndimage.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1]
    if NEW[c] not in FAILED: plan.append((NEW[c], c, cur, cur, 'keep')); continue
    mk = [m for m in marks_new if m != cur]
    def cands(check, mind):
        out = []
        for y, x in zip(*np.nonzero(mask)):
            x, y = int(x), int(y)
            if x < 1 or y < 1 or x >= W - 1 or y >= H - 1 or not check(x, y): continue
            dm = min((abs(x - a) + abs(y - b) for a, b in mk), default=99)
            if dm < mind: continue
            out.append((x, y, float(dist[y, x]), dm))
        return out
    cand = cands(valid_ground, 4) or cands(valid_centre, 4) or cands(valid_centre, 2)
    if not cand: plan.append((NEW[c], c, cur, None, 'NO VALID PIXEL')); continue
    ref = cur or (r['cx'], r['cy'])
    best = min(cand, key=lambda t: (abs(t[0] - ref[0]) + abs(t[1] - ref[1])) - 2 * min(t[2], 4))
    plan.append((NEW[c], c, cur, (best[0], best[1]), 'move'))
for n, c, cur, new, how in plan: print('%-10s %s %s -> %s' % (n, how, cur, new))
if '--apply' not in sys.argv: print('[DRY RUN]'); sys.exit()
bad = [p for p in plan if p[4] == 'NO VALID PIXEL']
if bad: print('regions without a valid pixel:', [p[0] for p in bad], '- aborting'); sys.exit(1)
a = IMG.copy()
for n, c, cur, new, how in plan:
    if how != 'move': continue
    if cur is not None:   # replace the old marker pixel by the region's own colour
        a[cur[1], cur[0]] = c
    a[new[1], new[0]] = (0, 0, 0)
Image.fromarray(a).save(M + r'\map_regions.tga', compression='raw')
raw = open(M + r'\map_regions.tga', 'rb').read()
if raw.endswith(b'TRUEVISION-XFILE.\x00'): open(M + r'\map_regions.tga', 'wb').write(raw[:-26])
if os.path.exists(M + r'\map.rwm'): os.remove(M + r'\map.rwm')
# ground types: restore original then paint wasteland (everything except sea)
waste = K == 65793
g = G0.copy(); GH, GW = g.shape[:2]
up = np.kron(waste.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
pad = np.zeros((GH, GW), bool); pad[:up.shape[0], :up.shape[1]] = up
sea = (g == SEA).all(axis=2); paint = pad & ~sea & ~(g == 64).all(axis=2)
g[paint] = (64, 64, 64)
Image.fromarray(g).save(M + r'\map_ground_types.tga', compression='raw')
raw = open(M + r'\map_ground_types.tga', 'rb').read()
if raw.endswith(b'TRUEVISION-XFILE.\x00'): open(M + r'\map_ground_types.tga', 'wb').write(raw[:-26])
print('ground: %d wasteland px, %d repainted (sea kept: %d)' % (int(pad.sum()), int(paint.sum()), int((pad & sea).sum())))
print('APPLIED')
