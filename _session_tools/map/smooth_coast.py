"""Smooth blocky coastlines (2026-12-04, user request: Veracruz, Culiacan/Chihuahua, Calusa = Mound Key).
Inside each box the coast is re-drawn at vertex resolution: the signed distance to the coast is blurred (removes
tile stairs, straight diagonals and 1-2 tile slits), a little smooth noise is added (natural wiggle), and land
heights near the sea are capped by a slope so the old cliff walls become shores. Box edges are feathered.
Settlements, ports (7x7), resources and every descr_strat coordinate (characters, fleets, watchtowers) are kept.
NOT idempotent (each run blurs again): rerun only on the backup.
usage: python smooth_coast.py <base_dir> [--dry]"""
import sys, os, re
import numpy as np
from scipy import ndimage
import worldlib as wl
from worldlib import *

# name, tile box x0, row0, x1, row1 (rows from the top of map_regions.tga), wiggle amplitude (vertices), wiggle scale
# (small islands: low amplitude, or they swell / shrink; long ruler-straight coasts: larger, broader wiggle)
BOXES = [("Veracruz", 380, 500, 447, 580, 1.1, 7.0),
         ("Culiacan", 320, 585, 403, 672, 2.8, 12.0),
         ("Calusa", 338, 220, 416, 288, 5.0, 16.0)]
BLUR, FEATHER = 4.0, 10
BEACH = (255, 255, 255)   # ground type beach

base = sys.argv[1]
W = wl.World(base, seed=1205)
VH, VW, TH, TW = W.VH, W.VW, W.TH, W.TW
rng = np.random.default_rng(1205)


def nz2(s):
    a = ndimage.gaussian_filter(rng.standard_normal((VH, VW)), s); return a / a.std()


sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "world", "maps", "campaign",
                  "imperial_campaign", "descr_strat.txt")
strat = open(sp, encoding="latin-1").read()
pts = [(int(x), TH - 1 - int(y)) for x, y in re.findall(r"\bx\s+(\d+),\s*y\s+(\d+)", strat)]
pts += [(int(x), TH - 1 - int(y)) for x, y in re.findall(r"(?m)^watchtower\s+(\d+)\s+(\d+)", strat)]
prot = W.protect(sett_r=2, port_r=3, res_r=1)
for x, r in pts:
    prot[max(0, r - 1):r + 2, max(0, x - 1):x + 2] = True
prot_v = W.tiles_to_v(prot)

# feathered weight: 1 inside the boxes, fading to 0 over FEATHER vertices at their edges
box = np.zeros((VH, VW), bool)
noise = np.zeros((VH, VW))
for _, x0, r0, x1, r1, amp, sig in BOXES:
    sl = (slice(2 * r0, 2 * r1 + 1), slice(2 * x0, 2 * x1 + 1))
    box[sl] = True
    noise[sl] = (amp * (nz2(sig) + 0.3 * nz2(sig / 3)))[sl]
wgt = np.clip(ndimage.distance_transform_edt(box) / FEATHER, 0, 1)
wgt[prot_v] = 0
act = wgt > 0

sea0 = W.vsea(); land0 = ~sea0
g0, c0, h0, r0 = W.gro.copy(), W.cli.copy(), W.hei.copy(), W.reg.copy()
sd = ndimage.distance_transform_edt(land0) - ndimage.distance_transform_edt(sea0)
sds = ndimage.gaussian_filter(sd, BLUR) + noise
field = wgt * sds + (1 - wgt) * sd
nl = np.where(act, field > 0, land0)
# no crumbs: islets / ponds under 40 vertices the reshaping would leave
for tgt in (True, False):
    lb, _ = ndimage.label((nl == tgt) & act)
    sz = np.bincount(lb.ravel()); sz[0] = 10 ** 9
    nl = np.where((sz[lb] < 40) & (lb > 0) & (land0 != tgt), ~nl, nl)


# topology guard: every water body the boxes touch keeps exactly one piece, none merge, no new ponds;
# land the same way (no new land bridges between islands / shores, no island lost, no spit cut off)
lb0, _ = ndimage.label(sea0)
N8 = np.ones((3, 3), bool)
ll0, _ = ndimage.label(land0, N8)


def geo_path(allowed, src, dst):
    """vertex path inside `allowed` from the `src` piece to the `dst` set (constrained BFS), or None"""
    ys, xs = np.nonzero(allowed | src | dst)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    al, s, t = allowed[y0:y1, x0:x1] | dst[y0:y1, x0:x1], src[y0:y1, x0:x1], dst[y0:y1, x0:x1]
    dist = np.full(al.shape, -1, int); front = t.copy(); dist[front] = 0; k = 0
    while front.any() and not (front & ndimage.binary_dilation(s, N8)).any():
        k += 1
        front = ndimage.binary_dilation(front, N8) & al & (dist < 0); dist[front] = k
    if not front.any():
        return None
    y, x = np.argwhere(front & ndimage.binary_dilation(s, N8))[0]
    path = np.zeros(allowed.shape, bool)
    while dist[y, x] > 0:
        path[y0 + y, x0 + x] = True
        nb = [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
              if 0 <= y + dy < al.shape[0] and 0 <= x + dx < al.shape[1] and dist[y + dy, x + dx] == dist[y, x] - 1]
        y, x = nb[0]
    return path


bodies = np.unique(lb0[act & sea0]); bodies = bodies[bodies > 0]
for it in range(30):
    sea_n = ~nl
    lbn, _ = ndimage.label(sea_n)
    fixed = 0
    # new ponds made only of new sea: back to land
    keep = np.unique(lbn[sea_n & sea0])
    pond = sea_n & ~np.isin(lbn, keep)
    if pond.any():
        nl |= pond; fixed += 1; continue
    for i in bodies:
        mi = lb0 == i
        comps, cnt = np.unique(lbn[mi & sea_n], return_counts=True)
        # merged: this new component also holds another old body -> new sea near the smaller body back to land
        for c in comps:
            others = np.unique(lb0[(lbn == c) & sea0]); others = others[(others > 0) & (others != i)]
            for o in others:
                small = i if mi.sum() <= (lb0 == o).sum() else o
                near = ndimage.distance_transform_edt(lb0 != small) <= 12
                nl |= near & (lbn == c) & ~sea0; fixed += 1
        if fixed:
            break
        if len(comps) == 0:                       # vanished (small lake filled): restore it
            nl &= ~mi; fixed += 1; break
        if len(comps) > 1:                        # split: reconnect each extra piece along the old water
            main = lbn == comps[cnt.argmax()]
            for c in comps:
                if c == comps[cnt.argmax()]:
                    continue
                p = geo_path(mi & nl, lbn == c, main)
                if p is None:
                    nl &= ~mi; break
                nl &= ~(ndimage.binary_dilation(p, N8, iterations=1) & mi)
            fixed += 1; break
    if fixed:
        continue
    lln, _ = ndimage.label(nl, N8)
    for i in np.unique(ll0[act & land0]):
        if i == 0:
            continue
        mi = ll0 == i
        comps, cnt = np.unique(lln[mi & nl], return_counts=True); cnt = cnt[comps > 0]; comps = comps[comps > 0]
        for c in comps:                           # merged with another land body: new land near the smaller back to sea
            others = np.unique(ll0[(lln == c) & land0]); others = others[(others > 0) & (others != i)]
            for o in others:
                small = i if mi.sum() <= (ll0 == o).sum() else o
                near = ndimage.distance_transform_edt(ll0 != small) <= 12
                nl &= ~(near & (lln == c) & sea0); fixed += 1
        if fixed:
            break
        if len(comps) == 0:                       # vanished: comes back whole
            nl |= mi; fixed += 1; break
        if len(comps) > 1:                        # cut in pieces: its old land around the cut-off pieces comes back
            for c in comps[comps != comps[cnt.argmax()]]:
                nl |= mi & (ndimage.distance_transform_edt(lln != c) <= 6)
            fixed += 1; break
    if not fixed:
        break
else:
    raise SystemExit("topology guard did not converge")
nl = np.where(act, nl, land0)
print("topology guard passes:", it)
to_land = nl & sea0 & act
to_sea = ~nl & land0 & act
beach0 = is_(g0, BEACH) & land0
_, (ly, lx) = ndimage.distance_transform_edt(~(land0 & ~beach0), return_indices=True)   # nearest old non-beach land
_, (sy, sx) = ndimage.distance_transform_edt(land0, return_indices=True)    # nearest old sea
W.gro[to_land] = g0[ly[to_land], lx[to_land]]; W.cli[to_land] = c0[ly[to_land], lx[to_land]]
W.hei[to_land] = h0[ly[to_land], lx[to_land]]
W.gro[to_sea] = g0[sy[to_sea], sx[to_sea]]; W.cli[to_sea] = c0[sy[to_sea], sx[to_sea]]
W.hei[to_sea] = h0[sy[to_sea], sx[to_sea]]

# shore slope: land near the sea is capped so stair cliffs become shores; mountains right on the water -> hills
sea = W.vsea()
d = ndimage.distance_transform_edt(~sea)
cap = 1 + 1.5 * d + 0.6 * d * d
lnd = ~sea & act
hv = W.hei[..., 0].astype(float)
nh = np.clip(np.round(hv * (1 - wgt) + np.minimum(hv, cap) * wgt), 1, 255).astype(np.uint8)
W.hei[lnd] = np.stack([nh] * 3, -1)[lnd]
for c in (MNT_HI, MNT_LO):
    W.gro[lnd & (d <= 2) & is_(W.gro, c)] = HILLS
# beach: a one-vertex rim where the old coast had beach nearby; no beach left inland
oldb = ndimage.distance_transform_edt(~beach0) <= 6
inl = lnd & (d > 1.5) & is_(W.gro, BEACH)
_, (by, bx) = ndimage.distance_transform_edt(~(~sea & ~is_(W.gro, BEACH)), return_indices=True)
W.gro[inl] = W.gro[by[inl], bx[inl]]
W.gro[lnd & (d <= 1.5) & oldb] = BEACH
# new sea next to new land: shallow
seag = (W.gro[..., 1] == 0) & (W.gro[..., 2] == 0) & (W.gro[..., 0] > 0)
W.gro[sea & seag & (W.hei[..., 2] > 200) & act & (ndimage.distance_transform_edt(sea) <= 5)] = SEA_SH

# regions: only tiles whose centre changed land/sea (lakes are province-coloured: left alone)
cen = lambda v: v[1::2, 1::2][:TH, :TW]
ts0, ts = cen(sea0), cen(sea)
prov = W.prov_tiles() | is_(W.reg, WASTE)
_, (py, px) = ndimage.distance_transform_edt(~prov, return_indices=True)
a = ~ts & ts0 & is_(W.reg, SEA_R) & ~prot
W.reg[a] = W.reg[py[a], px[a]]
b = ts & ~ts0 & prov & ~prot & ~is_(W.reg, PORT) & ~is_(W.reg, SETTLE)
W.reg[b] = SEA_R
W.fea[b] = 0
print("vertices: to land", int(to_land.sum()), "to sea", int(to_sea.sum()),
      "| tiles: to land", int(a.sum()), "to sea", int(b.sum()))
for name, x0, r0_, x1, r1, *_ in BOXES:
    print(f"  {name}: tiles to land {int(a[r0_:r1, x0:x1].sum())}, to sea {int(b[r0_:r1, x0:x1].sum())}")
moved = W.rehome_orphans(touched=ndimage.binary_dilation(a | b, iterations=2))
# slivers of new tiles cut off from their province (only sea around them) go back to sea colour
so = W.sett_of(); sliv = 0
for c in {tuple(int(v) for v in q) for q in W.reg[a]}:
    if c not in so:
        continue
    lb, _ = ndimage.label(is_(W.reg, c), structure=np.ones((3, 3)))
    main = lb[so[c]]
    for j in np.unique(lb[a & is_(W.reg, c)]):
        pc = lb == j
        if j != main and not (pc & ~a).any():
            W.reg[pc] = SEA_R; sliv += int(pc.sum())
print("detached new tiles back to sea colour:", sliv)
W.repair_connectivity(label="coast")
print("orphans re-homed:", moved, "|", "; ".join(W.report))
b2, wet = W.check_rivers()
print("river 2x2 blocks:", b2, "rivers on water:", wet)
assert b2 == 0, "river 2x2 block (crashes M2EX)"
if "--dry" not in sys.argv:
    W.write(); print("written to", base)
