"""The Ural wall on the satellite world map (2026-12-17; user: "I expect the impassable urals to exist again").
The real Urals are low enough to walk over in the height data, so the old map's wall (ural_gates.py) is rebuilt by hand:
a band of high mountains (impassable) along the border between the provinces west and east of the range, from the
Arctic coast to the Aral, with two gorges, one from Ufa and one from Embi, as on the old map.
Runs on ws_stage/base after world_regions.py and before world_text.py (run_all.sh). It is not idempotent: run it on a
fresh world_regions.py output only.
    python world_ural.py [--preview out.png]
Checks at the end: inside the two sides' provinces, west and east meet only through the gates."""
import json, os, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import worldlib as wl
from worldlib import is_, FILES, MNT_HI, MNT_LO, HILLS, ALPINE, SNOWMT, RIVER, FORD, SOURCE, IMPASS, SETTLE, PORT
import proj as P

ST = os.path.join(HERE, "ws_stage"); B = os.path.join(ST, "base")
rng = np.random.default_rng(1871)
# the real crest (lon, lat), north to south, ending in the Aral; only used to tell the two sides apart
CREST = [(66.2, 68.6), (65.0, 67.6), (63.0, 66.5), (60.2, 65.0), (59.3, 63.5), (59.2, 61.5), (59.3, 59.5), (59.6, 57.5),
         (59.3, 56.0), (58.5, 54.8), (58.4, 53.5), (58.7, 52.0), (58.7, 50.5), (58.4, 49.0), (59.0, 48.0), (60.0, 47.3),
         (61.0, 46.6)]
GATES = ("Ufa", "Embi")
HW = 8.0          # half-width of the wall in tiles (wanders by about +-2)

L = {f: wl.tga_read(os.path.join(B, f)) for f in FILES}
reg, hei, gro, cli, fea = (L[f][0] for f in FILES)
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
pl = json.load(open(os.path.join(ST, "places.json"))); pv = np.load(os.path.join(ST, "prov.npy")); names = pl["names"]; T = pl["towns"]


def nz(sigma, shape):
    a = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return a / a.std()


# ---------------------------------------------------------------- the two sides and the border between them
pts = np.array([P.fwd(a, b) for a, b in CREST])
crest_x = lambda row: np.interp(row, pts[:, 1], pts[:, 0])
side = {}
for i, n in enumerate(names):
    t = T[n]
    if pts[0, 1] - 60 <= t["y"] <= pts[-1, 1] + 40 and abs(t["x"] - crest_x(t["y"])) < 160:
        side[i] = 1 if t["x"] > crest_x(t["y"]) else -1
S = np.zeros((TH, TW), int)
for i, s in side.items():
    S[pv == i] = s
border = np.zeros((TH, TW), bool)
border[:, 1:] |= S[:, 1:] * S[:, :-1] == -1; border[:, :-1] |= S[:, 1:] * S[:, :-1] == -1
border[1:] |= S[1:] * S[:-1] == -1; border[:-1] |= S[1:] * S[:-1] == -1
print("west:", sorted(names[i] for i, s in side.items() if s < 0)); print("east:", sorted(names[i] for i, s in side.items() if s > 0))

# ---------------------------------------------------------------- the wall: a band around the border (vertex grid)
vwater = (hei[..., 0] == 0) & (hei[..., 1] == 0)
bv = np.zeros((VH, VW), bool); bv[1::2, 1::2][:TH, :TW] = border
bv = ndimage.binary_dilation(bv, structure=np.ones((3, 3)))
d = ndimage.distance_transform_edt(~bv)
hw = 2 * HW + 4.0 * nz(10, (VH, VW))
R = np.clip(1 - (d / hw) ** 2, 0, 1) ** 0.6
keep = np.zeros((TH, TW), bool)                     # towns and ports keep a 3-tile apron
for y, x in zip(*np.where(is_(reg, SETTLE) | is_(reg, PORT))):
    keep[max(0, y - 3):y + 4, max(0, x - 3):x + 4] = True
kv = np.pad(keep.repeat(2, 0).repeat(2, 1), ((0, 1), (0, 1)), mode="edge")
R *= np.clip(ndimage.distance_transform_edt(~kv) / 6.0, 0, 1)
R[vwater] = 0
rn = 1 - np.abs(np.clip(nz(2.5, (VH, VW)) * 0.35 + 0.5, 0, 1) * 2 - 1)
RH = 150 + 95 * rn
h0 = hei[..., 0].astype(float)
h1 = np.where(R > 0.02, np.maximum(h0, h0 * (1 - R) + RH * R), h0)
dw = ndimage.distance_transform_edt(~vwater)
h1 = np.where((R > 0.02) & ~vwater, np.minimum(h1, 3 + 28 * dw), h1)      # cliffs down to the sea, no floating coast
lo, hi = (R > 0.12) & ~vwater, (R > 0.35) & ~vwater
gro[lo & ~is_(gro, MNT_HI)] = MNT_LO; cli[lo & ~hi] = ALPINE
gro[hi] = MNT_HI; cli[hi] = SNOWMT

# ---------------------------------------------------------------- the gates: a 2-tile gorge east from each town
gates = np.zeros((TH, TW), bool)
for n in GATES:
    x0, r0 = T[n]["x"], T[n]["y"]
    cg = gro[1::2, 1::2][:TH, :TW]; mt = is_(cg, MNT_HI) | is_(cg, MNT_LO)
    band = mt[r0 - 1:r0 + 2].any(0); x, seen = x0 + 2, False
    while x < x0 + 70 and (band[x] or not seen):
        seen |= bool(band[x]); x += 1
    x1 = x + 1; assert seen, n
    c, cs = r0, []
    for xx in range(x0 + 2, x1 + 1):                 # the floor drifts by a row now and then
        if xx > x0 + 5 and rng.random() < 0.2:
            c = int(np.clip(c + rng.choice((-1, 1)), r0 - 2, r0 + 1))
        cs.append(c)
    floor = np.zeros((VH, VW), bool)
    for xx, c in zip(range(x0 + 2, x1 + 1), cs):
        floor[2 * c:2 * c + 5, 2 * xx:2 * xx + 3] = True; gates[c:c + 2, xx] = True
    hw_, he_ = float(h0[2 * r0 + 1, 2 * x0 + 1]), float(h1[2 * r0 + 1, 2 * (x1 + 1) + 1])
    vx = np.arange(VW)[None, :] / 2.0
    t = np.clip((vx - x0) / max(1, x1 - x0), 0, 1)
    hf = hw_ * (1 - t) + he_ * t + 40 * np.sin(np.pi * t)
    hf = np.broadcast_to(hf, (VH, VW))
    h1[floor] = hf[floor]; gro[floor] = HILLS; cli[floor] = ALPINE
    print(f"gate {n}: tiles x {x0 + 2}..{x1}, row {r0}")
v = np.clip(h1, 0, 255).astype(np.uint8)
hei[~vwater] = v[~vwater][:, None]             # land only: the sea keeps its depth in the blue channel

# ---------------------------------------------------------------- rivers end at the wall (each piece keeps a source)
cg = gro[1::2, 1::2][:TH, :TW]; wall_t = lo[1::2, 1::2][:TH, :TW]      # the new wall only
riv = is_(fea, RIVER) | is_(fea, FORD) | is_(fea, SOURCE)
cut = riv & wall_t & ~gates
fea[cut] = 0
riv = is_(fea, RIVER) | is_(fea, FORD) | is_(fea, SOURCE)
lab, n = ndimage.label(riv, structure=np.ones((3, 3)))
near = ndimage.binary_dilation(cut, structure=np.ones((3, 3)))
added = 0
for i, sl in enumerate(ndimage.find_objects(lab)):
    m = lab[sl] == i + 1
    if not (m & near[sl]).any() or is_(fea[sl], SOURCE)[m].any():
        continue
    rv = np.pad(m, 1); ends = m & ((rv[:-2, 1:-1].astype(int) + rv[2:, 1:-1] + rv[1:-1, :-2] + rv[1:-1, 2:]) == 1)
    ys, xs = np.where(ends & near[sl]) if (ends & near[sl]).any() else np.where(m & near[sl])   # an END of the piece
    fea[ys[0] + sl[0].start, xs[0] + sl[1].start] = SOURCE; added += 1
print(f"river tiles cut by the wall {int(cut.sum())}, new sources {added}")

# ---------------------------------------------------------------- check: west and east meet only at the gates
walk = (S != 0) & ~(is_(cg, MNT_HI) | is_(cg, IMPASS)) & ~is_(reg, (41, 140, 233))
def meet(w):
    lab, _ = ndimage.label(w, structure=np.ones((3, 3)))
    a, b = set(np.unique(lab[(S < 0) & w])) - {0}, set(np.unique(lab[(S > 0) & w])) - {0}
    return a & b
assert meet(walk), "the gates do not connect the two sides"
leak = meet(walk & ~ndimage.binary_dilation(gates, iterations=3))
lab, _ = ndimage.label(walk & ~ndimage.binary_dilation(gates, iterations=3), structure=np.ones((3, 3)))
small = [k for k in leak if (lab == k).sum() < 40]           # pockets around the town aprons do not count
assert not set(leak) - set(small), f"the wall leaks: {len(leak)} shared pieces"
print(f"wall tiles: high {int(is_(cg, MNT_HI)[S != 0].sum())}, sides connected only through {', '.join(GATES)}")

for f in FILES:
    a = {"map_regions.tga": reg, "map_heights.tga": hei, "map_ground_types.tga": gro, "map_climates.tga": cli, "map_features.tga": fea}[f]
    wl.tga_write(os.path.join(B, f), a, *L[f][1:])
if "--preview" in sys.argv:
    from PIL import Image
    im = np.zeros((TH, TW, 3), np.uint8); im[S < 0] = (90, 90, 170); im[S > 0] = (90, 170, 90)
    im[is_(cg, MNT_LO)] = (150, 120, 120); im[is_(cg, MNT_HI)] = (240, 240, 240); im[gates] = (255, 200, 0)
    im[riv] = (40, 120, 255); im[is_(fea, SOURCE)] = (255, 0, 0); im[is_(reg, SETTLE)] = (255, 0, 0)
    y0, y1 = int(pts[0, 1]) - 30, int(pts[-1, 1]) + 50; x0, x1 = int(pts[:, 0].min()) - 120, int(pts[:, 0].max()) + 120
    Image.fromarray(im[y0:y1, x0:x1]).resize(((x1 - x0) * 2, (y1 - y0) * 2), Image.NEAREST).save(sys.argv[sys.argv.index("--preview") + 1])
