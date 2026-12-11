"""Terrain variety for the Americas (2026-11-15): where a big area is one ground type / one climate, sprinkle hills,
forest patches, clearings, fertility mosaics and climate patches. In place on heights/ground/climate (+ fords).
usage: python americas_variety.py <base_dir> [--dry] [--preview dir]

- Only Americas province tiles (NA, SA, Caribbean of americas_spec + regions_americas_dense); Wasteland untouched.
- "Blobness": the share of a vertex's own ground (climate) class in a ~20-tile window; changes scale with it, so
  already varied land is left almost alone.
- Never touched: settlement tiles (+2), ports (+2), resource and character tiles (+1), the 3 tiles along any coast,
  rivers (+1 for heights and dense forest).
- Dense forest (impassable) only in small clumps (<= 6 tiles) >= 4 tiles from settlements, ports, resources and
  characters, and only under climates that draw a canopy; afterwards every province split by the pass is repaired
  (worldlib.repair_connectivity).
- Only colours already on the map are used (worldlib checks it on write).
"""
import os, re, sys, json
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from worldlib import *

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
W = World(BASE, seed=20261115)
MOD = os.path.dirname(os.path.dirname(HERE))

# ---- Americas tiles
src = open(os.path.join(HERE, "americas_spec.py"), encoding="utf-8").read()
ns = {}
exec(src.split("POP = ")[0], ns)
key = lambda n: n.replace(" ", "_").replace("-", "_") + "_Province"
rt = open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1").read()
pcol = {}
for m in re.finditer(r"(?ms)^(\S+)\s*\n(.*?)(?=^\S|\Z)", rt):
    ls = [l.strip() for l in m.group(2).splitlines() if l.strip()]
    if ls and ls[0].startswith("legion"):
        ls = ls[1:]
    if len(ls) > 3 and re.fullmatch(r"\d+ \d+ \d+", ls[3]):
        pcol[m.group(1)] = tuple(map(int, ls[3].split()))
provs = [key(e[0]) for e in ns["NA"] + ns["SA"] + ns["CARIB"]]
provs += [e["prov"] for e in json.load(open(os.path.join(HERE, "regions_americas_dense.json"), encoding="utf-8"))["new"]]
cols = [pcol[p] for p in provs if p in pcol]
am_t = np.zeros((W.TH, W.TW), bool)
for c in cols:
    am_t |= is_(W.reg, c)
am_t |= is_(W.reg, SETTLE) & ndimage.binary_dilation(am_t)

# ---- protection
strat = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
chars = [(W.TH - 1 - int(y), int(x)) for x, y in re.findall(r"(?m)^character[^\n]*\bx\s+(\d+),\s*y\s+(\d+)", strat)]
prot_t = W.protect(sett_r=2, port_r=2, res_r=1)
for y, x in chars:
    prot_t[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = True
far_t = ndimage.binary_dilation(W.protect(sett_r=4, port_r=4, res_r=3), iterations=1)   # no dense forest near these
for y, x in chars:
    far_t[max(0, y - 4):y + 5, max(0, x - 4):x + 5] = True
riv_t = ndimage.binary_dilation(W.fea.any(-1), iterations=1)
vsea = W.vsea()
coast_v = ndimage.binary_dilation(vsea, iterations=6)          # ~3 tiles
am_v = W.tiles_to_v(am_t) & ~vsea & ~coast_v
prot_v = W.tiles_to_v(prot_t)
riv_v = W.tiles_to_v(riv_t)
ok_v = am_v & ~prot_v

# ---- blobness per vertex: share of the vertex's own class in a ~41x41 vertex window
def blobness(a):
    k = (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
    out = np.zeros(k.shape, np.float32)
    for v in np.unique(k[am_v]):
        m = (k == v)
        share = ndimage.uniform_filter(m.astype(np.float32), size=41)
        out[m] = share[m]
    return np.clip((out - 0.55) / 0.35, 0, 1)

Bg = blobness(W.gro)
Bc = blobness(W.cli)
OPEN = (WILD, LOWF, MEDF, HIGHF)
CANOPY = {MEDIT, PERMA, STEPPE, DECID, CONIF, HIGHL, ALPINE, TROP, SEMI, SNOWMT}
g0, c0, h0 = W.gro.copy(), W.cli.copy(), W.hei.copy()
inset = lambda a, cs: np.any([is_(a, c) for c in cs], axis=0)
stats = {}


def put(arr, mask, col, name):
    arr[mask] = col
    stats[name] = stats.get(name, 0) + int(mask.sum())

# ---- 1. hills: smooth bumps on open/sparse land, hill ground on their cores, highland climate on the highest
n1 = W.nz(7)
thr = 1.1 + 0.9 * (1 - Bg)
hv = W.hei[..., 0].astype(np.float32)
base_ok = ok_v & ~riv_v & (hv < 90) & inset(W.gro, OPEN + (SPARSE, HILLS))
bump = np.clip(n1 - thr, 0, None) * 34.0 * base_ok
bump = ndimage.gaussian_filter(bump, 1.2) * base_ok
newh = np.clip(hv + bump, 1, 250).astype(np.uint8)
W.hei[base_ok] = np.stack([newh] * 3, -1)[base_ok]
stats["hill bump vertices"] = int((bump > 2).sum())
core = base_ok & (n1 > thr + 0.35) & inset(W.gro, OPEN)
put(W.gro, core, HILLS, "hills ground")
hc = base_ok & (n1 > thr + 0.75) & inset(W.cli, (DECID, STEPPE, SEMI, TROP, CONIF))
put(W.cli, hc, HIGHL, "highland climate on hilltops")

# ---- 2. forest patches on open blobs (sparse), small dense cores
n2 = W.nz(6.5)
thr2 = 1.1 + 0.9 * (1 - Bg)
can = inset(W.cli, tuple(CANOPY))
fp = ok_v & inset(W.gro, OPEN) & (n2 > thr2) & can
put(W.gro, fp, SPARSE, "sparse forest patches")
dcore_v = ok_v & ~riv_v & is_(W.gro, SPARSE) & (n2 > thr2 + 0.9) & can & ~W.tiles_to_v(far_t)
# dense only as whole small tile clumps (centre vertex decides passability): keep clumps of <= 6 tiles
dt = dcore_v[1::2, 1::2][:W.TH, :W.TW]
lb, k = ndimage.label(dt, structure=np.ones((3, 3)))
sz = np.bincount(lb.ravel()); sz[0] = 0
dt = (lb > 0) & (sz[lb] <= 6) & (sz[lb] >= 2)
dv = W.tiles_to_v(dt) & ok_v & ~riv_v & can
put(W.gro, dv, DENSE, "dense clumps")

# ---- 3. clearings in forest blobs (sparse -> meadows by climate; dense -> sparse)
n3 = W.nz(5)
thr3 = 1.3 + 0.9 * (1 - Bg)
spm = ok_v & is_(g0, SPARSE) & (n3 > thr3)
mead = np.where(inset(W.cli, (TROP, SEMI))[..., None], np.array(MEDF, np.uint8),
                np.where(inset(W.cli, (CONIF, PERMA))[..., None], np.array(LOWF, np.uint8), np.array(HIGHF, np.uint8)))
W.gro[spm] = mead[spm]; stats["clearings in sparse forest"] = int(spm.sum())
dpm = ok_v & is_(g0, DENSE) & (n3 > thr3 + 0.2)
put(W.gro, dpm, SPARSE, "glades in dense forest")

# ---- 4. fertility mosaic on open blobs
n4 = W.nz(4)
t4 = 0.8 + 0.8 * (1 - Bg)
for a, b, sgn in ((HIGHF, MEDF, 1), (MEDF, HIGHF, -1), (MEDF, LOWF, 1), (LOWF, MEDF, -1), (LOWF, WILD, 1), (WILD, LOWF, -1)):
    m = ok_v & is_(g0, a) & is_(W.gro, a) & ((n4 * sgn) > t4)
    put(W.gro, m, b, f"mosaic {a}->{b}")
    n4 = -n4[::-1, ::-1] if sgn < 0 else n4   # decorrelate the pairs a little

# ---- 5. climate patches on climate blobs
n5 = W.nz(9)
t5 = 1.15 + 0.9 * (1 - Bc)
ALT = [(TROP, SEMI, 1), (TROP, HIGHL, -1), (DECID, CONIF, 1), (DECID, STEPPE, -1), (CONIF, DECID, 1), (CONIF, ALPINE, -1),
       (STEPPE, SEMI, 1), (STEPPE, DECID, -1), (SEMI, TROP, 1), (SEMI, STEPPE, -1), (SANDY, ROCKY, 1), (ROCKY, SANDY, 1),
       (HIGHL, ALPINE, 1), (MEDIT, TROP, 1), (MEDIT, DECID, -1)]
for a, b, sgn in ALT:
    m = am_v & ~prot_v & is_(c0, a) & is_(W.cli, a) & ((n5 * sgn) > t5)
    # dense forest must keep a canopy: never move it to a climate without one
    m &= ~(is_(W.gro, DENSE) & (b not in CANOPY))
    put(W.cli, m, b, f"climate {a}->{b}")

# ---- connectivity: provinces this pass split get a corridor (dense -> sparse etc.)
W.repair_connectivity(label="americas variety")
# a settlement must stand on passable ground (it did before; the pass never touched those tiles)
for (y, x) in zip(*np.where(is_(W.reg, SETTLE))):
    assert tuple(int(v) for v in W.gro[2 * y + 1, 2 * x + 1]) == tuple(int(v) for v in g0[2 * y + 1, 2 * x + 1])
print("\n".join(f"  {k}: {v}" for k, v in stats.items()))
print("\n".join(W.report))
ch = {"ground": int((W.gro != g0).any(-1).sum()), "climate": int((W.cli != c0).any(-1).sum()), "heights": int((W.hei != h0).any(-1).sum())}
print("changed vertices:", ch, "of", int(am_v.sum()), "Americas land vertices")
if PREV:
    from PIL import Image
    for nm, a, b in (("gro", g0, W.gro), ("cli", c0, W.cli)):
        for tag, arr in (("before", a), ("after", b)):
            for part, (x0, y0, x1, y1) in (("na", (0, 90, 440, 820)), ("sa", (390, 490, 1120, 870))):
                Image.fromarray(arr[2 * y0:2 * y1, 2 * x0:2 * x1]).save(os.path.join(PREV, f"var_{part}_{nm}_{tag}.png"))
if not DRY:
    W.write(); print("written")
