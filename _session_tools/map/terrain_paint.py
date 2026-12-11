"""Terrain repaint (2026-11-13), 2x map. Only heights / ground / climate pixels change; no region tiles.
usage: python terrain_paint.py <base_dir> [--dry] [--only libya,nile,scandi]
- libya : greener Libyan coast (Gulf of Gabes -> Benghazi): semi-arid climate band ~6 tiles deep, mediterranean at
          the shore, wilderness/impassable ground near the sea turned into low/medium fertility patches
- nile  : a wider green valley: tropical climate within ~3 tiles of the Nile, mediterranean to ~5, fertile ground
- scandi: a mountain wall along the northern map edge of Norway/Sweden: raised heights with ridged noise, high/low
          mountain ground, alpine/highland climate; keeps 4 tiles clear of settlements, ports, armies and resources
Every colour written is one the map already uses (M2EX treats unknown ground colours as fatal).
"""
import sys, os, re
import numpy as np
from scipy import ndimage

BASE = sys.argv[1]
DRY = "--dry" in sys.argv
ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else {"libya", "nile", "scandi", "hejaz", "oasis"}
MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def tga_read(path):
    raw = open(path, "rb").read()
    idlen = raw[0]
    assert raw[1] == 0 and raw[2] == 2 and raw[16] == 24, path
    w, h = raw[12] | raw[13] << 8, raw[14] | raw[15] << 8
    top = bool(raw[17] & 0x20); off = 18 + idlen
    a = np.frombuffer(raw[off:off + w * h * 3], np.uint8).reshape(h, w, 3)[:, :, ::-1]
    return (a.copy() if top else a[::-1].copy()), raw[:off], raw[off + w * h * 3:]


def tga_write(path, a, header, tail):
    hdr = bytearray(header); h, w = a.shape[:2]
    b = a if hdr[17] & 0x20 else a[::-1]
    open(path, "wb").write(bytes(hdr) + np.ascontiguousarray(b[:, :, ::-1]).tobytes() + tail)


reg = tga_read(os.path.join(BASE, "map_regions.tga"))[0].astype(int)
fea = tga_read(os.path.join(BASE, "map_features.tga"))[0].astype(int)
hei, hh, ht = tga_read(os.path.join(BASE, "map_heights.tga"))
gro, gh, gt = tga_read(os.path.join(BASE, "map_ground_types.tga"))
cli, ch, ct = tga_read(os.path.join(BASE, "map_climates.tga"))
g0, c0 = set(map(tuple, gro.reshape(-1, 3).tolist())), set(map(tuple, cli.reshape(-1, 3).tolist()))
TH, TW = reg.shape[:2]; VH, VW = hei.shape[:2]
hi = hei.astype(int)
sea = (hi[..., 0] == 0) & (hi[..., 1] == 0)
land = ~sea
rng = np.random.default_rng(7)


def noise(sigma, amp=1.0):
    n = ndimage.gaussian_filter(rng.random((VH, VW)), sigma)
    return (n - n.min()) / np.ptp(n) * amp


def colmask(a, c):
    return (a == c).all(-1)


VY, VX = np.mgrid[0:VH, 0:VW]   # vertex coords; tile = vertex // 2
WILD, IMPASS, HILLS, LOWF, MEDF, SPARSE, DENSE = (0, 0, 0), (64, 64, 64), (128, 128, 64), (101, 124, 0), (96, 160, 64), (0, 128, 128), (0, 64, 0)
MNT_HI, MNT_LO, BEACH = (196, 128, 128), (98, 65, 65), (255, 255, 255)
MEDIT, SEMI, TROP, ALPINE, HIGHLAND = (236, 0, 140), (0, 114, 188), (0, 166, 81), (57, 181, 74), (141, 198, 63)
report = []

if "libya" in ONLY:
    # Gulf of Gabes -> Benghazi, south of Tunisia's green
    win = (VX >= 2 * 296) & (VX <= 2 * 585) & (VY >= 2 * 388) & (VY <= 2 * 466)   # Gabes -> Marmarica, incl. the Sirte gulf bottom
    d = ndimage.distance_transform_edt(land)            # distance (vertices) from the sea
    n1, n2 = noise(4), noise(2.5)
    band = win & land & (d <= 16 + 10 * n1)             # 16..26 vertices = ~8-13 tiles
    shore = win & land & (d <= 5 + 5 * n1)
    cli[band & ~colmask(cli, MEDIT)] = SEMI
    cli[shore] = MEDIT
    soft = colmask(gro, WILD) | colmask(gro, IMPASS) | colmask(gro, HILLS)
    near = win & land & (d <= 11 + 9 * n1) & soft
    gro[near & (n2 > 0.55)] = MEDF
    gro[near & (n2 <= 0.55) & (n2 > 0.25)] = LOWF
    gro[near & (n2 <= 0.25) & colmask(gro, IMPASS)] = WILD    # no impassable rock on the green coast
    report.append(f"libya: climate band {int(band.sum())} px, ground repainted {int(near.sum())} px")

if "nile" in ONLY:
    nile_t = np.zeros((TH, TW), bool)
    lab, n = ndimage.label(fea.any(-1) & ~colmask(fea, (255, 0, 0)), structure=np.ones((3, 3)))
    # the Nile = the river component through Cairo's neighbourhood (tile ~604,453 in rows)
    ids = set(np.unique(lab[440:466, 592:616])) - {0}
    nile_t = np.isin(lab, list(ids))
    nv = np.zeros((VH, VW), bool)
    for y, x in zip(*np.where(nile_t)):
        nv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
    d = ndimage.distance_transform_edt(~nv)
    n1, n2 = noise(3), noise(2)
    valley = land & (d <= 8 + 4 * n1)                    # ~4-6 tiles each side
    core = land & (d <= 5 + 2 * n1)
    keep_c = colmask(cli, (0, 0, 249)) | colmask(cli, (0, 0, 252))
    cli[valley & ~keep_c & ~colmask(cli, TROP)] = MEDIT
    cli[core & ~keep_c] = TROP
    soft = colmask(gro, WILD) | colmask(gro, IMPASS) | colmask(gro, HILLS) | colmask(gro, MNT_LO) | colmask(gro, MNT_HI)
    fert = land & (d <= 7 + 3 * n1) & soft
    gro[fert & (n2 > 0.6)] = MEDF
    gro[fert & (n2 <= 0.6)] = LOWF
    report.append(f"nile: {int(nile_t.sum())} river tiles, climate valley {int(valley.sum())} px, fertile ground {int(fert.sum())} px")

if "hejaz" in ONLY:
    # Red Sea coast of Arabia, Al Aqaba -> south of Mecca: the same green band as Libya
    win = (VX >= 2 * 660) & (VX <= 2 * 760) & (VY >= 2 * 452) & (VY <= 2 * 600)
    d = ndimage.distance_transform_edt(land)
    n1, n2 = noise(4), noise(2.5)
    band = win & land & (d <= 14 + 10 * n1)
    shore = win & land & (d <= 5 + 4 * n1)
    cli[band & ~colmask(cli, MEDIT)] = SEMI
    cli[shore] = MEDIT
    soft = colmask(gro, WILD) | colmask(gro, IMPASS) | colmask(gro, HILLS)
    near = win & land & (d <= 10 + 8 * n1) & soft
    gro[near & (n2 > 0.55)] = MEDF
    gro[near & (n2 <= 0.55) & (n2 > 0.25)] = LOWF
    gro[near & (n2 <= 0.25) & colmask(gro, IMPASS)] = WILD
    report.append(f"hejaz: climate band {int(band.sum())} px, ground repainted {int(near.sum())} px")

if "oasis" in ONLY:
    # the two small desert lakes near tile (240, 393): a green oasis ring around each
    lakes_t = np.zeros((TH, TW), bool)
    seat = colmask(reg, (41, 140, 233))
    lab, n = ndimage.label(seat, structure=np.ones((3, 3)))
    for i in set(np.unique(lab[386:402, 232:250])) - {0}:
        if (lab == i).sum() < 40:
            lakes_t |= lab == i
    lv = np.zeros((VH, VW), bool)
    for y, x in zip(*np.where(lakes_t)):
        lv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
    d = ndimage.distance_transform_edt(~lv)
    n1, n2 = noise(2), noise(1.5)
    ring = land & (d <= 9 + 5 * n1)
    inner = land & (d <= 5 + 3 * n1)
    cli[ring & ~colmask(cli, TROP)] = MEDIT
    cli[inner] = TROP
    soft = colmask(gro, WILD) | colmask(gro, IMPASS) | colmask(gro, HILLS)
    g_ = land & (d <= 7 + 4 * n1) & soft
    gro[g_ & (n2 > 0.5)] = MEDF
    gro[g_ & (n2 <= 0.5)] = LOWF
    gro[land & (d <= 4) & (n2 > 0.6) & (colmask(gro, MEDF) | colmask(gro, LOWF))] = SPARSE   # palms
    report.append(f"oasis: {int(lakes_t.sum())} lake tiles, green ring {int(ring.sum())} px")

if "scandi" in ONLY:
    # keep-out: 4 tiles around settlements, ports, strat objects; rivers and 1 tile around them
    keep = np.zeros((TH, TW), bool)
    for y, x in zip(*np.where(colmask(reg, (0, 0, 0)) | colmask(reg, (255, 255, 255)))):
        keep[max(0, y - 4):y + 5, max(0, x - 4):x + 5] = True
    t = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
    pts = [(int(a), int(b)) for a, b in re.findall(r"\bx\s+(\d+)\s*,\s*y\s+(\d+)", t)] + \
          [(int(a), int(b)) for a, b in re.findall(r"(?m)^\s*resource\s+\w+,\s*(\d+),\s*(\d+)", t)]
    for x, gy in pts:
        y = TH - 1 - gy
        keep[max(0, y - 4):y + 5, max(0, x - 4):x + 5] = True
    keep |= ndimage.binary_dilation(fea.any(-1), iterations=1)
    keepv = np.zeros((VH, VW), bool)
    for y, x in zip(*np.where(keep)):
        keepv[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True
    keepv = ndimage.binary_dilation(keepv, iterations=2)
    # band depth from the top edge: 10..30 vertices (5..15 tiles), wavy at two scales (long ridges + short spurs)
    w1 = ndimage.gaussian_filter1d(rng.random(VW), 25); w1 = (w1 - w1.min()) / np.ptp(w1)
    w2 = ndimage.gaussian_filter1d(rng.random(VW), 4); w2 = (w2 - w2.min()) / np.ptp(w2)
    depth = 8 + 24 * w1 + 8 * w2
    xs = (VX >= 2 * 228) & (VX <= 2 * 470)
    f = np.clip(1.0 - VY / depth[None, :], 0, 1)        # 1 at the edge -> 0 at the band's foot
    xfade = np.clip((2 * 470 - VX) / 60.0, 0, 1) * np.clip((VX - 2 * 228) / 8.0, 0, 1)   # taper at both ends
    f = ndimage.gaussian_filter(f * xs * xfade, 1.0) * xs
    f = f * np.clip(ndimage.distance_transform_edt(~keepv) / 8.0, 0, 1)   # fade out towards keep-out zones
    ok = land & xs & (f > 0.02) & ~keepv
    ridge = 1.0 - np.abs(noise(3.0) * 2 - 1)            # ridged noise: crests and valleys
    ridge2 = 1.0 - np.abs(noise(1.5) * 2 - 1)
    f = f * (0.55 + 0.45 * ridge)                       # valleys bite into the range, crests reach further south
    peak = 90 + 150 * f * (0.6 + 0.4 * ridge2)          # ~90..240 grey
    cur = hi[..., 0]
    newh = np.where(ok, np.maximum(cur, (cur * (1 - f) + peak * f)).astype(int), cur).clip(1, 255)
    hei[ok] = np.stack([newh, newh, newh], -1)[ok]
    gn = noise(2.0)
    hi_m = ok & (f > 0.42 + 0.25 * gn)
    lo_m = ok & (f > 0.15 + 0.12 * gn) & ~hi_m
    gro[hi_m] = MNT_HI; gro[lo_m] = MNT_LO
    cli[ok & (f > 0.42)] = ALPINE
    cli[ok & (f <= 0.42) & (f > 0.12)] = HIGHLAND
    report.append(f"scandi: raised {int(ok.sum())} px, high mountains {int(hi_m.sum())}, low {int(lo_m.sum())}")

assert set(map(tuple, gro.reshape(-1, 3).tolist())) <= g0, "new ground colour!"
assert set(map(tuple, cli.reshape(-1, 3).tolist())) <= c0, "new climate colour!"
print("\n".join(report))
if not DRY:
    tga_write(os.path.join(BASE, "map_heights.tga"), hei, hh, ht)
    tga_write(os.path.join(BASE, "map_ground_types.tga"), gro, gh, gt)
    tga_write(os.path.join(BASE, "map_climates.tga"), cli, ch, ct)
    print("written")
