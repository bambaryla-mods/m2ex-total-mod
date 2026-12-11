"""Ice edges (2026-12-04, user request). One pass over the whole map frame plus two southern fades:
  1. frame: the impassable border band (permafrost_border.py + later extensions) is re-drawn at VERTEX resolution
     from its own per-edge depth profile, smoothed (no tile stairs), so the shape stays. Every frame vertex becomes
     ice = impassable + permafrost climate (snow_thick texture; SNOW MOUNTAINS climate on impassable land showed
     coniferous grass), with a tall plateau (~225, the old southern band's height) ramping up from the inner edge.
  2. the open east edge of the Indian Ocean is closed by a synthetic ice-sheet band.
  3. east edge over land: a snow-mountain range (MNT_HI + unused1) inside the ice: inner part of the band plus a
     2-4 tile strip inward.
  4. north edge: where high mountains (Norwegian massif, Urals) meet the frame they continue to the map edge
     (mirrored relief, raised to the plateau).
  5. southern Middle-earth (from Umbar / Far Harad south) and the southern half of Sri Lanka fade into tundra
     (permafrost climate, fertility lowered) and then ice (impassable), with warped noisy borders; Sri Lanka's old
     straight permafrost band is replaced.
Settlements, ports (7x7), resources and every descr_strat coordinate (characters, watchtowers) are protected.
usage: python ice_edges.py <base_dir> [--dry] [--preview out.png]"""
import sys, os, re
import numpy as np
from scipy import ndimage
import worldlib as wl
from worldlib import *

base = sys.argv[1]
W = wl.World(base, seed=1204)
VH, VW, TH, TW = W.VH, W.VW, W.TH, W.TW
VY, VX = W.VY, W.VX
rng = np.random.default_rng(1204)


def nz1(n, s):
    a = ndimage.gaussian_filter1d(rng.standard_normal(n), s); return a / a.std()


def nz2(s):
    a = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), s); return a / a.std()


# ------------------------------------------------------------------ protection
sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "world", "maps", "campaign",
                  "imperial_campaign", "descr_strat.txt")
strat = open(sp, encoding="latin-1").read()
pts = [(int(x), TH - 1 - int(y)) for x, y in re.findall(r"\bx\s+(\d+),\s*y\s+(\d+)", strat)]
pts += [(int(x), TH - 1 - int(y)) for x, y in re.findall(r"(?m)^watchtower\s+(\d+)\s+(\d+)", strat)]
prot = W.protect(sett_r=3, port_r=3, res_r=1)
for x, r in pts:
    prot[max(0, r - 1):r + 2, max(0, x - 1):x + 2] = True
prot_v = W.tiles_to_v(prot)

g0, c0, h0, f0, r0 = W.gro.copy(), W.cli.copy(), W.hei.copy(), W.fea.copy(), W.reg.copy()
sea0 = W.vsea()
mnt0 = is_(g0, MNT_HI) | is_(g0, MNT_LO)

# ------------------------------------------------------------------ 1. old frame + its depth profiles
icy = is_(g0, IMPASS) & (is_(c0, PERMA) | is_(c0, SNOWMT))
dedge = np.minimum.reduce([VY, VH - 1 - VY, VX, VW - 1 - VX])
lb, _ = ndimage.label(icy)
ids = set(np.unique(np.concatenate([lb[0], lb[-1], lb[:, 0], lb[:, -1]]).tolist())) - {0}
F0 = np.isin(lb, list(ids)) & (dedge < 90)
# the old southern band had a snow-mountain rim on its sea side: part of the frame too
rim = mnt0 & (VY > VH - 90) & ndimage.binary_dilation(F0, iterations=10)
lr, _ = ndimage.label(rim | F0)
rim &= np.isin(lr, np.unique(lr[F0]))
# real land (Middle-earth's southern tip) is not rim: keep components that reach land outside the band
lm, _ = ndimage.label(mnt0 & ~F0)
ml = np.unique(lm[ndimage.binary_dilation(~sea0 & ~F0 & ~mnt0 & (VY < VH - 60), iterations=1) & (lm > 0)])
rim &= ~np.isin(lm, ml[ml > 0])
F0 |= rim
print("south rim vertices:", int(rim.sum()))


def depth(a):
    nf = ~a
    return np.where(nf.any(1), nf.argmax(1), a.shape[1]).astype(float)


def clean(p):
    p = p.copy(); p[(p > 60) | (p < 4)] = np.nan
    i = np.arange(len(p)); ok = ~np.isnan(p)
    return np.interp(i, i[ok], p[ok])


dn, ds = depth(F0[:120].T), depth(F0[::-1][:120].T)
dw, de = depth(F0[:, :120]), depth(F0[:, ::-1][:, :120])
# east: the run of open sea at the bottom (Indian Ocean) gets a synthetic ice sheet
open_e = de < 4
r_end = int(np.where(~open_e[:VH - 120])[0].max())
pn, ps, pw = clean(dn), clean(ds), clean(dw)
pe = clean(np.where(np.arange(VH) > r_end, np.nan, de))
synth = np.clip(22 + 7 * nz1(VH, 25), 12, 34)
wgt = np.clip((np.arange(VH) - r_end) / 60.0, 0, 1)
pe = (1 - wgt) * pe + wgt * synth


def smooth(p):
    return np.clip(ndimage.gaussian_filter1d(p, 4.0) + 0.6 * nz1(len(p), 5.0), 6, 70)


pn, ps, pw, pe = smooth(pn), smooth(ps), smooth(pw), smooth(pe)
F = (VY + 0.5 < pn[VX]) | (VH - 1 - VY + 0.5 < ps[VX]) | (VX + 0.5 < pw[VY]) | (VW - 1 - VX + 0.5 < pe[VY])
hit = F & prot_v
print("frame: old", int(F0.sum()), "new", int(F.sum()), "v; protected vertices inside (kept out):", int(hit.sum()))
F &= ~prot_v

# ------------------------------------------------------------------ 2. mountains: north continuation, east range
k = np.arange(2, 10)
rows = np.clip(np.round(pn)[None, :].astype(int) + k[:, None], 0, VH - 1)
frac = mnt0[rows, np.arange(VW)[None, :]].mean(0)
mcol = ndimage.gaussian_filter1d(frac, 3.0) > 0.5
MN = F & mcol[None, :] & (VY < 140)
cols = np.clip(VW - 1 - (np.round(pe)[:, None].astype(int) + k[None, :]), 0, VW - 1)
landfrac = (~sea0[np.arange(VH)[:, None], cols]).mean(1)
erow = (ndimage.gaussian_filter1d(landfrac, 4.0) > 0.5) & (np.arange(VH) <= r_end)
dist_e = VW - 1 - VX + 0.5
ext = np.clip(7 + 3 * nz1(VH, 15), 3, 12)
ice_w = np.clip(0.65 * pe + 3, 10, 20)
split = ice_w[VY] * (1 + 0.1 * nz2(4))
inner = np.maximum(pe, ice_w + 6)[VY] + ext[VY]
F |= erow[VY] & (dist_e < split) & ~prot_v
ME = erow[VY] & (dist_e >= split) & (dist_e < inner) & (VX > VW - 160) & (F | ~sea0) & ~prot_v & ~MN
print("north mountain columns:", int(mcol.sum()), "v; east mountain rows:", int(erow.sum()), "v")

# ------------------------------------------------------------------ 3. restore vertices that leave the old frame
IMP = F | MN | ME
R = F0 & ~IMP
src = ~(F0 | IMP)
_, (iy, ix) = ndimage.distance_transform_edt(~src, return_indices=True)
W.gro[R] = g0[iy[R], ix[R]]; W.cli[R] = c0[iy[R], ix[R]]; W.hei[R] = h0[iy[R], ix[R]]
print("restored", int(R.sum()), "v")

# ------------------------------------------------------------------ 4. paint ice + mountains
hloc = np.where(W.vsea(), 0, W.hei[..., 0]).astype(float)
P = np.clip(222 + 14 * nz2(10) + 6 * nz2(2), 190, 250)
dF = ndimage.distance_transform_edt(IMP)
ramp = np.clip(0.45 + 0.2 * dF, 0, 1)


def put_h(mask, h):
    hv = np.clip(np.round(h), 1, 252).astype(np.uint8)
    for ch in range(3):
        W.hei[..., ch][mask] = hv[mask]


ICE = F & ~MN & ~ME
W.gro[ICE] = IMPASS; W.cli[ICE] = PERMA
put_h(ICE, np.maximum(hloc, P * ramp))
# north: mirrored relief about the frame's inner edge, raised to the plateau
mir = np.clip(np.round(2 * pn[VX] - VY).astype(int), 0, VH - 1)
hm = np.where(sea0[mir, VX], 0, h0[mir, VX, 0]).astype(float)
W.gro[MN] = MNT_HI; W.cli[MN] = SNOWMT
put_h(MN, np.maximum(np.maximum(hm, P * (0.85 + 0.15 * np.clip(1 - VY / np.maximum(pn[VX], 1), 0, 1))),
                     hloc) + 8 * nz2(1.2))
# east: range rising from the local land to the ice
t = np.clip((inner - dist_e) / np.maximum(inner - split, 1), 0, 1)
rough = 16 * nz2(1.3) + 14 * np.abs(nz2(3.5))
W.gro[ME] = MNT_HI; W.cli[ME] = SNOWMT
put_h(ME, hloc + (P * 0.93 - hloc) * (0.35 + 0.65 * t) + rough)

# ------------------------------------------------------------------ 5. sea pockets the frame cut off -> ice
def tile_sea():
    return W.vsea()[1::2, 1::2][:TH, :TW]


ts0 = sea0[1::2, 1::2][:TH, :TW]
lab0, _ = ndimage.label(ts0)
lab1, n1 = ndimage.label(tile_sea())
fill_t = np.zeros((TH, TW), bool)
for j in range(1, n1 + 1):
    m = lab1 == j
    olds = np.unique(lab0[m]); olds = olds[olds > 0]
    # a pocket: smaller than the old component(s) it came from and small
    if m.sum() < 400 and len(olds) and (np.isin(lab0, olds).sum() > m.sum() + 50) and not (m & prot).any():
        fill_t |= m
if fill_t.any():
    fv = W.tiles_to_v(fill_t) & W.vsea()
    W.gro[fv] = IMPASS; W.cli[fv] = PERMA; put_h(fv, P * 0.9); IMP |= fv; F |= fv
print("sea pocket tiles filled:", int(fill_t.sum()))


# ------------------------------------------------------------------ 6. southern fades: tundra -> ice
def fade(name, x0, y0, x1, y1, row0, row1, tun_th, ice_th, coast_k, rnoise=6.0, snoise=0.25):
    vb = (VX >= 2 * x0) & (VX <= 2 * x1 + 2) & (VY >= 2 * y0) & (VY <= 2 * y1 + 2) & ~W.vsea() & ~IMP
    rowt = VY / 2.0 + rnoise * (nz2(18) + 0.33 * nz2(5))
    tt = (rowt - row0) / float(row1 - row0)
    s = tt + snoise * nz2(7)
    tun = (ndimage.gaussian_filter((vb & (s > tun_th)).astype(float), 1.2) > 0.5) & vb
    dco = ndimage.distance_transform_edt(~W.vsea())
    si = tt + 0.9 * snoise * nz2(5) + coast_k * np.exp(-dco / 6.0)
    ice = (ndimage.gaussian_filter((vb & (si > ice_th)).astype(float), 1.5) > 0.5) & vb & ~prot_v & tun
    # old permafrost outside the new tundra (Sri Lanka's straight band) takes the nearest other land climate
    oldp = vb & is_(W.cli, PERMA) & ~tun
    if oldp.any():
        okc = ~W.vsea() & ~is_(W.cli, PERMA) & ~IMP
        _, (cy, cx) = ndimage.distance_transform_edt(~okc, return_indices=True)
        W.cli[oldp] = W.cli[cy[oldp], cx[oldp]]
    W.cli[tun] = PERMA
    for a, b in ((HIGHF, LOWF), (MEDF, LOWF), (DENSE, SPARSE)):
        W.gro[tun & is_(W.gro, a)] = b
    W.gro[ice] = IMPASS
    wv = ndimage.gaussian_filter(ice.astype(float), 2.0)
    hh = W.hei[..., 0].astype(float)
    target = np.maximum(hh, 40 + 25 * np.clip(si - ice_th, 0, 1) + 10 * nz2(2))
    hn = np.minimum(hh + wv * (target - hh), 1 + 12 * dco)
    m = vb & (wv > 0.01)
    put_h(m, np.maximum(hn, 1))
    print(f"fade {name}: tundra {int(tun.sum())} v, ice {int(ice.sum())} v, old permafrost restored {int(oldp.sum())} v")
    return ice


ice_me = fade("Middle-earth south", 420, 868, 1010, 975, 899, 952, 0.0, 0.95, 0.35)


def taper_tip(x0, x1, y0, y1, length, seed=7):
    """the island's flat southern cut (tile rows y0..y1 = its last land rows) grows a tapering ice tongue"""
    land_t = ~tile_sea()
    rows = [r for r in range(y0, y1 + 1) if land_t[r, x0:x1].any()]
    rb = max(rows)
    xs = np.where(land_t[rb - 2:rb + 1, x0:x1].any(0))[0] + x0
    cx, hw0 = (xs.min() + xs.max() + 1) / 2.0, (xs.max() - xs.min() + 1) / 2.0
    d = (VY / 2.0 - (rb + 1)) / float(length)
    wob = 1.0 + 0.12 * nz2(3)
    cxs = cx + 1.5 * np.sin(d * 2.2) + 0.6 * nz2(4)
    hw = hw0 * np.clip(1 - d, 0, 1) ** 0.85 * wob
    tongue = (d >= -0.05) & (d <= 1) & (np.abs(VX / 2.0 - cxs) < hw) & W.vsea() & (VX > 2 * x0 - 20) & (VX < 2 * x1 + 20)
    tongue &= ~IMP
    W.gro[tongue] = IMPASS; W.cli[tongue] = PERMA; put_h(tongue, np.full((VH, VW), 20.0))
    # the old flat shoreline is inland now: smooth the relief across it (no ditch), coast stays low
    land = ~W.vsea()
    zone = ndimage.binary_dilation(tongue, iterations=6) & land
    hh = np.where(land, W.hei[..., 0], 0).astype(float)
    hs = ndimage.gaussian_filter(hh, 2.0) / np.maximum(ndimage.gaussian_filter(land.astype(float), 2.0), 0.2)
    dco = ndimage.distance_transform_edt(land)
    put_h(zone, np.minimum(np.maximum(hs, hh * (~tongue)), 1 + 10 * dco))
    print(f"taper: island cut at row {rb}, centre x {cx:.1f}, half-width {hw0:.1f} tiles, tongue {int(tongue.sum())} v")
    return tongue


tongue = taper_tip(1595, 1645, 840, 895, 9)
ice_sl = fade("Sri Lanka", 1590, 828, 1650, 905, 857, 890, -0.05, 0.62, 0.30, rnoise=2.5, snoise=0.15)

# shallow water along every coast this pass created (ice sheet, tongue), like the old coasts have
newland = ~W.vsea() & sea0
near = W.vsea() & (ndimage.distance_transform_edt(~newland) <= 5) & ~is_(W.gro, SEA_SH)
W.gro[near] = SEA_SH
print("shallow fringe:", int(near.sum()), "v")

# ------------------------------------------------------------------ 7. regions, rivers, connectivity
cen = lambda v: v[1::2, 1::2][:TH, :TW]
ci = cen(IMP) & ~prot
fe_cut = ci & W.fea.any(-1)
# province tiles keep their owner (impassable province land is fine; Siberia's provinces reach into the frame),
# sea and port-less water become Wasteland
cw = ci & (is_(W.reg, SEA_R) | is_(W.reg, WASTE))
W.reg[cw] = WASTE; W.fea[ci] = 0
ts = tile_sea()
# only tiles whose centre changed land/sea (lakes are province-coloured, coasts mix: leave those alone)
a = ts & ~ts0 & ~is_(W.reg, SEA_R) & ~is_(W.reg, PORT) & ~prot
W.reg[a] = SEA_R
b = ~ts & ts0 & is_(W.reg, SEA_R)
W.reg[b] = WASTE
# old frame tiles that are passable land now: nearest province within 3 tiles
fr = cen(F0) & ~ts & ~cen(IMP) & is_(W.reg, WASTE)
prov = W.prov_tiles()
dp, (py, px) = ndimage.distance_transform_edt(~prov, return_indices=True)
c3 = fr & (dp <= 3)
W.reg[c3] = W.reg[py[c3], px[c3]]


def whole_island(x0, y0, x1, y1):
    """every Wasteland land tile on an island joins the island's province (one region per island)"""
    box = np.zeros((TH, TW), bool); box[y0:y1, x0:x1] = True
    land = ~ts & box & ~is_(W.reg, SEA_R)
    lb, _ = ndimage.label(land, structure=np.ones((3, 3)))
    n = 0
    for j in np.unique(lb[land]):
        isl = lb == j
        own = isl & W.prov_tiles()
        if not own.any():
            continue
        cols, cnt = np.unique(W.reg[own].reshape(-1, W.reg.shape[-1]), axis=0, return_counts=True)
        w = isl & is_(W.reg, WASTE)
        W.reg[w] = cols[cnt.argmax()]; n += int(w.sum())
    return n


print("Sri Lanka: waste tiles joined to its province", whole_island(1600, 828, 1650, 900))
print("tiles: impassable", int(ci.sum()), "(province tiles kept", int((ci & ~cw).sum()), ")",
      "->sea", int(a.sum()), "sea->land", int(b.sum()), "freed frame tiles to provinces", int(c3.sum()),
      "river tiles cut", int(fe_cut.sum()))
# rivers cut by the new impassable land: their new upstream end gets a source pixel
if fe_cut.any():
    rv = W.fea.any(-1)
    lbr, nr = ndimage.label(rv)
    for j in range(1, nr + 1):
        m = lbr == j
        if (m & is_(W.fea, SOURCE)).any():
            continue
        # touching a cut tile -> its tile next to the cut becomes the source
        near = m & ndimage.binary_dilation(fe_cut, structure=np.ones((3, 3)))
        if near.any():
            y, x = np.argwhere(near)[0]
            W.fea[y, x] = SOURCE
            print("  new river source at tile", (int(x), int(y)))
moved = W.rehome_orphans(touched=ndimage.binary_dilation(cen(IMP) | cen(ice_me) | cen(ice_sl), iterations=2))
W.repair_connectivity(label="ice")
print("orphans re-homed:", moved, "|", "; ".join(W.report))
b2, wet = W.check_rivers()
print("river 2x2 blocks:", b2, "rivers on water:", wet)
assert b2 == 0, "river 2x2 block (crashes M2EX)"

if "--preview" in sys.argv:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from PIL import Image
    img = np.zeros((VH, VW, 3), np.uint8)
    sea = W.vsea(); img[sea] = (20, 60, 140)
    lnd = ~sea
    img[lnd] = (90, 120, 60)
    img[lnd & is_(W.cli, PERMA)] = (200, 210, 220)
    img[is_(W.gro, IMPASS) & is_(W.cli, PERMA)] = (255, 255, 255)
    img[is_(W.gro, MNT_HI)] = (150, 120, 110)
    img[is_(W.gro, MNT_HI) & (is_(W.cli, SNOWMT) | is_(W.cli, PERMA))] = (235, 200, 200)
    hv = W.hei[..., 0].astype(float)
    img = (img * np.clip(0.55 + hv / 400, 0.5, 1.2)[..., None]).clip(0, 255).astype(np.uint8)
    img[sea] = (20, 60, 140)
    Image.fromarray(img).save(sys.argv[sys.argv.index("--preview") + 1])
if "--dry" in sys.argv:
    print("dry run"); sys.exit()
W.write()
print("written", base)
