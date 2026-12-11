"""Permafrost wasteland frame around the whole map (2026-11-14, user: "the 4 map borders should become permafrost
wastelands"). A ragged band (BASE +- AMP tiles, smooth noise) along N, S, E and W becomes impassable land with the
permafrost climate (unused2, 255 242 0), an icy plateau heightmap, no rivers, region = wasteland. Sea inside the band
(the whole west edge is ocean) becomes land too. Settlements, ports and resources are protected (none are near).
usage: python permafrost_border.py <base_dir> [--dry]"""
import sys, numpy as np
import worldlib as wl
from worldlib import *
BASE_W, AMP = 10.0, 5.0
W = wl.World(sys.argv[1], seed=1114)
TH, TW = W.TH, W.TW
rng = np.random.default_rng(1114)
def edge_noise(n, sigma=14):
    a = ndimage.gaussian_filter1d(rng.standard_normal(n), sigma); a /= a.std()
    b = ndimage.gaussian_filter1d(rng.standard_normal(n), 3.0); b /= b.std()
    return BASE_W + AMP * np.clip(0.8 * a + 0.35 * b, -1.6, 1.6) / 1.6
wn, ws, ww, we = edge_noise(TW), edge_noise(TW), edge_noise(TH), edge_noise(TH)
R, X = np.mgrid[0:TH, 0:TW]
band = (R < wn[None, :]) | (TH - 1 - R < ws[None, :]) | (X < ww[:, None]) | (TW - 1 - X < we[:, None])
band &= ~W.protect(sett_r=3, port_r=4, res_r=1)
print("band tiles:", int(band.sum()), "of which sea:", int((band & ~W.tile_land()).sum()), "province tiles:", int((band & W.prov_tiles()).sum()))
vb = W.tiles_to_v(band)
# heights: icy plateau, grey 34..78, rough
h = 34 + 44 * W.n01(5.0) * 0.7 + 44 * W.n01(1.5) * 0.3
h = np.clip(h, 30, 90).astype(np.uint8)
for c in range(3):
    W.hei[..., c][vb] = h[vb]
W.gro[vb] = IMPASS
W.cli[vb] = PERMA
W.fea[band] = 0
W.reg[band] = WASTE
if "--dry" in sys.argv:
    print("dry run"); sys.exit()
W.write()
print("written", sys.argv[1])
