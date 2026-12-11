"""Break up the flat Kazakh steppe / Kyzylkum north-east of Khorezm (2026-11-13) with real features.
usage: python kazakh_detail.py <base_dir> [--dry]
Works on the EAST STRIP only (x >= 1020), in its projection  lon = 61 + (x - 1019.5)/10,  lat = 58 - (row - 119)/14.8.
- Karatau ridge (low mountains + hills, 67.6E 44.4N -> 70.3E 42.7N)
- Ulytau and the Kazakh Uplands / Saryarka: hills and low-mountain knots
- Betpak-Dala: stony rocky-desert plateau
- dune seas (Kyzylkum north, Aral Karakum, Muyunkum, Saryesik-Atyrau): NE-SW ridged dunes, impassable crests, saxaul scrub
- salt lakes (Tengiz, Kushmurun) + the end lakes of the Chu and Sarysu, with marsh rims; the Chu and Sarysu rivers
- gentle multi-scale relief and climate patchwork everywhere in the area
Every colour used already exists on the map. River paths are 4-connected without 2x2 blocks and end in a lake.
"""
import sys, os
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
rng = np.random.default_rng(4401)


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


L = {f: tga_read(os.path.join(BASE, f)) for f in ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga")}
reg, hei, gro, cli, fea = (L[f][0] for f in ("map_regions.tga", "map_heights.tga", "map_ground_types.tga", "map_climates.tga", "map_features.tga"))
g0, c0 = set(map(tuple, gro.reshape(-1, 3).tolist())), set(map(tuple, cli.reshape(-1, 3).tolist()))
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
SEA_R, WASTE = (41, 140, 233), (1, 1, 1)
WILD, SPARSE, HILLS, LOWF, IMPASS, SWAMP, MNT_LO, MNT_HI = (0, 0, 0), (0, 128, 128), (128, 128, 64), (101, 124, 0), (64, 64, 64), (0, 255, 128), (98, 65, 65), (196, 128, 128)
STEPPE, SANDY, ROCKY, SEMI, HIGHL, SEA_SH, SEA_CLI = (237, 28, 36), (102, 45, 145), (146, 39, 143), (0, 114, 188), (141, 198, 63), (196, 0, 0), (0, 0, 249)

VY, VX = np.mgrid[0:VH, 0:VW]
lon = 61 + (VX / 2.0 - 1019.5) / 10.0
lat = 58 - (VY / 2.0 - 119) / 14.8
hv = hei[..., 0].astype(float)
sea = (hei[..., 0] == 0) & (hei[..., 1] == 0)
cm = lambda a, c: (a == np.array(c, np.uint8)).all(-1)
mountains = cm(gro, MNT_HI) | cm(gro, MNT_LO)
area = (VX >= 2 * 1020 + 6) & (lon >= 61.8) & (lat >= 41.0) & (lat <= 52.6) & ~sea
flat = area & ~mountains & (hv < 70)


def n2(sigma, shape=(VH, VW)):
    a = ndimage.gaussian_filter(rng.random(shape), sigma)
    return (a - a.min()) / np.ptp(a)


# warped coordinates for every shape: no rectangles, circles or straight bars
def nz(sigma):
    """zero-mean, unit-std smooth noise (real local variation, unlike min-max scaled n2)"""
    a = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), sigma)
    return a / a.std()


lonw = lon + 0.65 * nz(28) + 0.22 * nz(7)
latw = lat + 0.40 * nz(28) + 0.14 * nz(7)


def soft_box(lo0, lo1, la0, la1, fade=0.6):
    """1 inside the warped box, fading to 0 over `fade` degrees, then thinned by noise -> irregular coverage"""
    dx = np.minimum(lonw - lo0, lo1 - lonw); dy = np.minimum(latw - la0, la1 - latw) * 1.48
    s = np.clip(np.minimum(dx, dy) / fade, 0, 1)
    return s * (0.55 + 0.45 * np.clip(nz(9) * 0.5 + 0.5, 0, 1)) > 0.45


def blob(lo, la, rlo, rla):
    return ((lonw - lo) / rlo) ** 2 + ((latw - la) / rla) ** 2


def seg_dist(p0, p1):
    """distance (in degrees of lon, lat scaled by 1) from each vertex to the segment p0-p1"""
    ax, ay = p0; bx, by = p1
    px, py = lonw - ax, latw - ay; vx_, vy_ = bx - ax, by - ay
    t = np.clip((px * vx_ + py * vy_) / (vx_ * vx_ + vy_ * vy_), 0, 1)
    return np.hypot(px - t * vx_, py - t * vy_)


report = []
newh = hv.copy()
# 0. gentle relief everywhere flat in the area: rolling land instead of a plate
roll = (n2(14) - 0.5) * 14 + (n2(5) - 0.5) * 7 + (n2(1.5) - 0.5) * 3
newh = np.where(flat, np.maximum(2, newh + roll), newh)

# 1. Karatau: a NW-SE ridge
d = seg_dist((67.6, 44.4), (70.3, 42.7))
kr = np.clip(1 - d / (0.32 + 0.25 * n2(6)), 0, 1) * (area & ~sea)
kr_r = 1 - np.abs(n2(2) * 2 - 1)
newh = np.where(kr > 0, np.maximum(newh, newh * (1 - kr) + (70 + 55 * kr_r) * kr), newh)
gro[(kr > 0.25) & area] = HILLS; gro[(kr > 0.6) & area] = MNT_LO
cli[(kr > 0.25) & area] = HIGHL
report.append(f"Karatau: {int((kr > 0.25).sum())} px")

# 2. Ulytau + Kazakh Uplands (Saryarka): hill fields with low-mountain knots
up = np.zeros((VH, VW))
up = np.maximum(up, np.clip(1 - blob(67.0, 48.3, 1.1, 0.8), 0, 1) * np.clip(0.3 + 1.2 * n2(3), 0, 1.2))   # Ulytau
sary = soft_box(70.0, 80.5, 47.0, 51.0, 1.2)
up = np.maximum(up, sary * np.clip((n2(6) - 0.45) * 3.0, 0, 1))                        # Saryarka hills
for lo, la in ((75.5, 49.4), (75.7, 50.6), (73.2, 48.6), (78.3, 49.2), (67.3, 48.5)):  # Karkaraly, Bayanaul, Kyzyltas...
    up = np.maximum(up, np.clip(1 - blob(lo, la, 0.45, 0.3), 0, 1) * (0.5 + n2(2)))
up = up * area * ~sea
ur = 1 - np.abs(n2(2.5) * 2 - 1)
newh = np.where(up > 0, np.maximum(newh, newh + up * (25 + 45 * ur)), newh)
gro[(up > 0.3) & ~mountains] = HILLS; gro[(up > 0.75) & ~mountains] = MNT_LO
cli[(up > 0.62) & ~mountains] = HIGHL      # low hills keep the steppe look
report.append(f"uplands: {int((up > 0.3).sum())} px hills")

# 3. Betpak-Dala: stony plateau
bp = area & soft_box(66.0, 72.5, 44.6, 46.6, 0.8) & ~mountains & (up < 0.3) & (kr < 0.25)
cli[bp] = ROCKY; gro[bp] = WILD; gro[bp & (n2(1.5) > 0.78)] = HILLS
newh = np.where(bp, newh + 6, newh)
report.append(f"Betpak-Dala: {int(bp.sum())} px")

# 4. dune seas with NE-SW ridges, impassable crests, saxaul scrub in the troughs
th = np.deg2rad(35)                                                          # dune ridges run NE-SW
u_ = lonw * np.cos(th) + latw * 1.48 * np.sin(th)
v_ = -lonw * np.sin(th) + latw * 1.48 * np.cos(th)
wav = np.sin(v_ * 2 * np.pi / 0.2 + 1.2 * nz(14) + 0.4 * nz(4)) * 0.5 + 0.5      # dune rhythm, gently irregular
wav = wav * (0.6 + 0.4 * n2(3))
dunes = np.zeros((VH, VW), bool)
for lo0, lo1, la0, la1 in ((61.8, 66.5, 41.0, 44.6), (61.8, 63.4, 46.0, 47.6), (69.5, 73.6, 43.5, 45.2), (74.0, 78.2, 44.8, 46.3)):
    dunes |= soft_box(lo0, lo1, la0, la1, 0.7)
dunes &= area & ~mountains & (up < 0.3) & (kr < 0.25) & ~bp
newh = np.where(dunes, newh + wav * 9, newh)
cli[dunes] = SANDY
gro[dunes] = WILD
gro[dunes & (wav > 0.7) & (n2(3) > 0.45)] = IMPASS                           # dune crests
scrub = dunes & (wav < 0.25) & (n2(2) > 0.62)
gro[scrub] = SPARSE; cli[scrub] = SEMI                                         # saxaul (semi-arid scrub trees)
report.append(f"dunes: {int(dunes.sum())} px, crests {int((dunes & cm(gro, IMPASS)).sum())}, saxaul {int(scrub.sum())}")

# 5. climate patchwork at the steppe / desert transition
pw = area & ~mountains & ~dunes & ~bp & (up < 0.3) & (kr < 0.25) & (lat > 43.5) & (lat < 48.5)
pn = n2(5)
cli[pw & (pn > 0.68)] = SEMI
cli[pw & (pn < 0.22)] = SANDY
gro[pw & (pn > 0.68) & (n2(2) > 0.6)] = LOWF

# 6. salt lakes + river-end lakes with marsh rims
lakes = {"Tengiz": (69.0, 50.4, 0.32, 0.14), "Kushmurun": (64.6, 52.4, 0.22, 0.09), "Akzhaykyn (Chu end)": (68.0, 45.45, 0.22, 0.1),
         "Telikol (Sarysu end)": (66.65, 45.75, 0.2, 0.09)}
lake = np.zeros((VH, VW), bool)
for nm, (lo, la, rlo, rla) in lakes.items():
    m = (blob(lo, la, rlo, rla) + 0.35 * (n2(2) - 0.5)) < 1
    lake |= m & area
waste_t = (reg == np.array(WASTE, np.uint8)).all(-1)
waste_v = np.zeros((VH, VW), bool)
waste_v[:2 * TH, :2 * TW] = waste_t.repeat(2, 0).repeat(2, 1)
lake &= ndimage.binary_erosion(waste_v, iterations=3)          # lakes only inside wasteland (no region tile turns to water)
rim = ndimage.binary_dilation(lake, iterations=3) & ~lake & area
gro[rim] = SWAMP; cli[rim] = SEMI
hei_lake = np.array([0, 0, 245], np.uint8)
newh = np.where(lake, 0, newh)
report.append(f"lakes: {int(lake.sum())} px, marsh {int(rim.sum())}")

# 7. rivers: Chu and Sarysu, from their end lakes up to sources (tile grid, main axis walk)
def tile_of(lo, la):
    return int(round(119 + (58 - la) * 14.8 - 0.5)), int(round(1019.5 + (lo - 61) * 10 - 0.5))


def walk(wps):
    tg = [tile_of(lo, la) for lo, la in wps]
    ys, xs = np.array([p[0] for p in tg], float), np.array([p[1] for p in tg], float)
    xmajor = np.ptp(xs) >= np.ptp(ys)
    maj, mnr = (xs, ys) if xmajor else (ys, xs)
    step = 1 if maj[-1] >= maj[0] else -1
    order = np.argsort(maj * step)
    cur = int(round(mnr[0])); cells, last, since = [], 0, 2
    for mm in range(int(round(maj[0])), int(round(maj[-1])) + step, step):
        target = int(round(np.interp(mm * step, maj[order] * step, mnr[order])))
        cells.append((cur, mm) if xmajor else (mm, cur))
        dd = (target > cur) - (target < cur)
        if dd and (dd == last or since >= 2):
            while cur != target:
                cur += dd; cells.append((cur, mm) if xmajor else (mm, cur))
            last, since = dd, 0
        else:
            since += 1
    return cells


tlake = lake[2 * np.arange(TH) + 1][:, 1::2][:, :TW]
rivers = {"Chu": [(68.0, 45.45), (69.5, 45.2), (71.5, 44.6), (73.5, 43.6), (74.6, 43.0)],
          "Sarysu": [(66.65, 45.75), (67.6, 46.6), (68.8, 47.9), (70.3, 48.7)]}
RIV, SRC = (0, 0, 255), (255, 255, 255)
fe = fea.copy()
river_tiles = []
lab_l, nl_ = ndimage.label(tlake, structure=np.ones((3, 3)))
for nm, wps in rivers.items():
    # start from the actual end lake (its shape is warped): the lake tile nearest the nominal mouth
    my, mx = tile_of(*wps[0])
    ly, lx = np.where(tlake)
    k = int(np.argmin((ly - my) ** 2 + (lx - mx) ** 2))
    comp = lab_l == lab_l[ly[k], lx[k]]
    cy, cx = np.argwhere(comp).mean(0)
    wps = [(61 + (cx + 0.5 - 1019.5) / 10.0, 58 - (cy + 0.5 - 119) / 14.8)] + wps[1:]
    cells = walk(wps)
    k0 = next(k for k, (y, x) in enumerate(cells) if not tlake[y, x])   # first land tile after the lake
    cells = cells[k0:]
    for (y, x) in cells:
        fe[y, x] = RIV
    fe[cells[-1]] = SRC
    river_tiles += cells
    report.append(f"river {nm}: {len(cells)} tiles, mouth at tile {cells[0]} (lake next to it: {any(tlake[cells[0][0] + a, cells[0][1] + b] for a, b in ((1,0),(-1,0),(0,1),(0,-1)))})")
rv = fe.any(-1)
assert not (rv[:-1, :-1] & rv[1:, :-1] & rv[:-1, 1:] & rv[1:, 1:])[:, 1020:].any(), "2x2 river block"
_nb = sum(np.roll(np.roll(rv, a, 0), b, 1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
assert not (rv & (_nb > 2))[:, 1022:].any(), "river branches"
rvv = np.zeros((VH, VW), bool)
for y, x in river_tiles:
    rvv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
tug = ndimage.binary_dilation(rvv, iterations=4) & area & ~lake                       # tugai: green river banks
gro[tug & ~mountains] = LOWF; gro[tug & ~mountains & (n2(1.5) > 0.6)] = SPARSE
cli[tug & ~mountains] = SEMI
gro[rvv & ~lake] = WILD
newh = np.where(rvv & ~lake, np.minimum(newh, 30), newh)

# ---------------------------------------------------------------- write back
newh = np.clip(np.round(newh), 1, 255).astype(np.uint8)
land_ch = area & ~lake
hei[land_ch] = np.stack([newh, newh, newh], -1)[land_ch]
hei[lake] = hei_lake; gro[lake] = SEA_SH; cli[lake] = SEA_CLI
reg[tlake & ((reg == np.array(WASTE, np.uint8)).all(-1))] = SEA_R               # lake tiles (only in wasteland)
assert set(map(tuple, gro.reshape(-1, 3).tolist())) <= g0, "new ground colour"
assert set(map(tuple, cli.reshape(-1, 3).tolist())) <= c0, "new climate colour"
print("\n".join(report))
if not DRY:
    for f, a in (("map_regions.tga", reg), ("map_heights.tga", hei), ("map_ground_types.tga", gro), ("map_climates.tga", cli), ("map_features.tga", fe)):
        tga_write(os.path.join(BASE, f), a, L[f][1], L[f][2])
    print("written")
