"""Close the Urals down to the Aral (lake of Khorezm) and cut two narrow east-west gates: to Ufa and to Embi (2026-11-13).
usage: python ural_gates.py <base_dir> [--dry]

1. The south end of the wall (it tapered out at row ~284) becomes a full-width wall (half-width ~7 tiles) that runs on
   along a wandering crest and ends IN the Aral, so nothing passes between the mountains and the lake.
2. Two gorges cross the wall east-west: a passable floor two tiles wide (alpine meadow / hills, rising to a saddle in
   the middle) between steep impassable shoulders (low mountains), one ending at Ufa, one at Embi.
3. Checks (tile passability = land region tile whose centre vertex is not high/low mountain, dense forest or
   impassable): north of the Aral, the west and the east connect ONLY through the two gates.
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
rng = np.random.default_rng(4471)


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header)
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


names = ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga")
L = {f: tga_read(os.path.join(BASE, f)) for f in names}
reg, hei, gro, cli, fea = (L[f][0] for f in names)
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
SEA_R, SETTLE, PORT = (41, 140, 233), (0, 0, 0), (255, 255, 255)
SPARSE = (0, 128, 128)
WILD, HILLS, MNT_HI, MNT_LO, DENSE, IMPASS = (0, 0, 0), (128, 128, 64), (196, 128, 128), (98, 65, 65), (0, 64, 0), (64, 64, 64)
ALPINE, SNOWMT = (57, 181, 74), (237, 20, 91)
UFA, EMBI = (992, 167), (990, 265)                       # settlement tiles (x, image row)


def nz(sigma, shape=(VH, VW)):
    a = ndimage.gaussian_filter(rng.standard_normal(shape), sigma)
    return a / a.std()


def is_(a, col):
    return (a == np.array(col, np.uint8)).all(-1)


vwater = (hei[..., 0] == 0) & (hei[..., 1] == 0)
vy, vx = np.mgrid[0:VH, 0:VW]

# ---------------------------------------------------------------- 1. the south wall
# crest in tile coords (x, row): continues the existing wall centre and runs into the Aral's north shore
crest_pts = [(1001.0, 218), (1001.5, 240), (1002.5, 258), (1004.5, 274), (1008.0, 288), (1012.5, 300), (1015.5, 312)]
rows = np.arange(218, 313)
cx = np.interp(rows, [r for x, r in crest_pts], [x for x, r in crest_pts])
cx = cx + 1.0 * ndimage.gaussian_filter1d(rng.standard_normal(len(rows)), 6) / 0.16   # gentle wander (~1 tile)
line = np.zeros((VH, VW), bool)
for r, x in zip(rows, cx):
    for sub in (0, 1):
        line[2 * r + sub, int(round(2 * x + 1))] = True
line = ndimage.binary_dilation(line, structure=np.ones((3, 3)))   # no gaps between rows
d = ndimage.distance_transform_edt(~line)                         # vertex units
hw = 14.0 + 2.5 * nz(10)                                          # half-width ~7 tiles, wandering edges
R = np.clip(1 - (d / hw) ** 2, 0, 1) ** 0.6
# keep-out: settlements +-5 tiles, strat objects +-3, rivers +-1 -> fade over 10 vertices
keep = np.zeros((TH, TW), bool)
for y, x in zip(*np.where(is_(reg, SETTLE) | is_(reg, PORT))):
    keep[max(0, y - 5):y + 6, max(0, x - 5):x + 6] = True
keep[TH - 1 - 418, 986 - 3:986 + 4] = True                       # iron (986, 418)
keep |= ndimage.binary_dilation(fea.any(-1), iterations=1)
kv = keep.repeat(2, 0).repeat(2, 1)
kv = np.pad(kv, ((0, VH - kv.shape[0]), (0, VW - kv.shape[1])), mode="edge")
R *= np.clip(ndimage.distance_transform_edt(~kv) / 10.0, 0, 1)
R[vwater] = 0
rn = 1 - np.abs(np.clip(nz(2.5) * 0.35 + 0.5, 0, 1) * 2 - 1)      # ridged noise 0..1
RH = 150 + 95 * rn
h0 = hei[..., 0].astype(float)
h1 = np.where(R > 0.02, np.maximum(h0, h0 * (1 - R) + RH * R), h0)
# cliffs down into the lake
dw = ndimage.distance_transform_edt(~vwater)
h1 = np.where((R > 0.02) & ~vwater, np.minimum(h1, 3 + 28 * dw), h1)
wall_lo, wall_hi = (R > 0.12) & ~vwater, (R > 0.35) & ~vwater
gro[wall_lo & ~is_(gro, MNT_HI)] = MNT_LO; cli[wall_lo & ~is_(gro, MNT_HI)] = ALPINE
gro[wall_hi] = MNT_HI; cli[wall_hi] = SNOWMT

# ---------------------------------------------------------------- 2. the gates
tile_land = ~is_(reg, SEA_R)
IMP = (MNT_HI, MNT_LO, DENSE, IMPASS)


def passable():
    cg = gro[1::2, 1::2][:TH, :TW]
    imp = np.zeros((TH, TW), bool)
    for c in IMP:
        imp |= is_(cg, c)
    return tile_land & ~imp


gate_rows = {}


def gate(name, sett, x_from, seed):
    g_rng = np.random.default_rng(seed)
    x0, row0 = sett
    cg = gro[1::2, 1::2][:TH, :TW]
    mt = is_(cg, MNT_HI) | is_(cg, MNT_LO)
    # the wall's east edge: last mountain column of the run that starts at the settlement (rows row0-2..row0+2)
    band = mt[row0 - 2:row0 + 3].any(0)
    x, seen = x_from, False
    while x < x_from + 45 and (band[x] or not seen):
        seen |= band[x]; x += 1
    x_to = x + 1
    c, cs = row0, []
    for x in range(x_from, x_to + 1):                # meander: the floor drifts by a row now and then (max +-2)
        if x > x_from + 2 and g_rng.random() < 0.22:
            c = int(np.clip(c + g_rng.choice((-1, 1)), row0 - 2, row0 + 1))
        cs.append(c)
    cs[0] = cs[1] = row0
    floor = np.zeros((VH, VW), bool)
    for x, c in zip(range(x_from, x_to + 1), cs):
        floor[2 * c:2 * c + 5, 2 * x:2 * x + 3] = True
    # floor heights: from the ground at the west end to the east end, rising to a saddle in the middle
    hwst = float(h1[2 * row0 + 1, 2 * (x_from - 1) + 1]); hest = float(h1[2 * row0 + 1, 2 * (x_to + 1) + 1])
    t = np.clip((vx / 2.0 - x_from) / (x_to - x_from), 0, 1)
    hf = hwst * (1 - t) + hest * t + 45 * np.sin(np.pi * t) + 3 * nz(1.5)
    box = np.zeros((VH, VW), bool)
    box[2 * (row0 - 8):2 * (row0 + 10), 2 * (x_from - 2):2 * (x_to + 3)] = True
    dfl, (iy, ix) = ndimage.distance_transform_edt(~floor, return_indices=True)
    hnear = hf[iy, ix]
    mnt = is_(gro, MNT_HI) | is_(gro, MNT_LO)
    sh = box & ~floor & (dfl <= 8) & mnt                         # shoulders: steep, impassable walls of the gorge
    s = np.clip(dfl / 8.0, 0, 1); s = s * s * (3 - 2 * s)
    h1[sh] = hnear[sh] + (np.maximum(h1[sh], hnear[sh] + 60) - hnear[sh]) * s[sh]
    gro[sh & (dfl <= 3.5)] = MNT_LO; cli[sh & (dfl <= 3.5)] = ALPINE
    h1[floor] = hf[floor]
    fl_ground = np.where((nz(1.2) > 0.3)[..., None], np.array(HILLS, np.uint8), np.array(WILD, np.uint8))
    gro[floor] = fl_ground[floor]; cli[floor] = ALPINE
    # past the mountains: a sparse-forest track through any dense forest until open ground
    pas, c, x, track = passable(), cs[-1], x_to + 1, 0
    while x < x_to + 14 and not pas[c - 1:c + 3, x:x + 2].all():
        blk = (slice(2 * c, 2 * c + 5), slice(2 * x, 2 * x + 3))
        bad = is_(gro[blk], DENSE) | is_(gro[blk], IMPASS) | is_(gro[blk], MNT_HI) | is_(gro[blk], MNT_LO)
        gro[blk][bad] = SPARSE
        x += 1; track += 1
    gate_rows[name] = (x_from, x_to, cs)
    return f"{name} gate: x {x_from}..{x_to} (+{track} forest track), rows {min(cs)}..{max(cs) + 1}, saddle ~{int(hf[floor].max())}"


report = [gate("Ufa", UFA, UFA[0] + 2, 11), gate("Embi", EMBI, EMBI[0] + 2, 12)]

# ---------------------------------------------------------------- 3. checks
pas = passable()


def west_east_links(p):
    p = p.copy(); p[322:, :] = False                              # cut south of the Aral's north half
    lab, _ = ndimage.label(p, structure=np.ones((3, 3)))
    w = lab[UFA[1], UFA[0] + 1]
    east = lab[:322, 1040:1100]
    return w, int((east == w).sum())


w, n_e = west_east_links(pas)
report.append(f"west (Ufa) component reaches {n_e} east tiles north of the Aral (must be > 0)")
for nm in gate_rows:                                              # close one gate at a time: the other must still work
    x_from, x_to, cs = gate_rows[nm]
    p = pas.copy()
    for x, c in zip(range(x_from, x_to + 1), cs):
        if x == (x_from + x_to) // 2:
            p[c - 1:c + 3, x] = False
    report.append(f"  gate {nm} closed -> east tiles reached {west_east_links(p)[1]}")
p = pas.copy()
for nm in gate_rows:
    x_from, x_to, cs = gate_rows[nm]
    x = (x_from + x_to) // 2; c = cs[x - x_from]
    p[c - 1:c + 3, x] = False
_, n_closed = west_east_links(p)
report.append(f"both gates closed -> east tiles reached {n_closed} (must be 0)")
lab, _ = ndimage.label(pas, structure=np.ones((3, 3)))
for nm, (x, r) in (("Ufa", UFA), ("Embi", EMBI)):
    report.append(f"{nm} settlement tile on the passable component: {lab[r, x + 1] == w}")
print("\n".join(report))

assert n_e > 0 and n_closed == 0, "wall not sealed / gates not open"
hv = np.clip(np.round(h1), 1, 255).astype(np.uint8)
for k in range(3):
    hei[..., k] = np.where(vwater, hei[..., k], hv)               # water vertices keep their (0, 0, blue)
if not DRY:
    for f, a in zip(names[1:4], (hei, gro, cli)):
        tga_write(os.path.join(BASE, f), a, L[f][1], L[f][2])
    print("written")
