"""The two gates of the Ural wall as real valleys (user 2026-12-18: "ufa and embi passes are very bad, they need to be
normalised"): world_ural.py cut straight trenches with ledges, running all the way from the town. Called by world_relief.py."""
import numpy as np
from scipy import ndimage
from worldlib import *
edt = ndimage.distance_transform_edt
FLOOR, RISE = 5.0, 24.0          # vertices: half the valley floor, then the climb to the crest


def near(a, ok, jit=None):
    iy, ix = edt(~ok, return_distances=False, return_indices=True)
    if jit is not None:                                        # a colour layer: ragged patches, not streaks
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; y = (yy + jit[0]).astype(int).clip(0, a.shape[0] - 1); x = (xx + jit[1]).astype(int).clip(0, a.shape[1] - 1)
        iy, ix = np.where(ok, iy, iy[y, x]), np.where(ok, ix, ix[y, x])
    return a[iy, ix]


def carve(hei, gro, cli, towns, nz, names=("Ufa", "Embi")):
    """edits the vertex layers in place -> tile mask of the two valley floors"""
    TH, TW = hei.shape[0] // 2, hei.shape[1] // 2; gates = np.zeros((TH, TW), bool); n1, n2 = nz(2.5), nz(7); ja, jb = 9 * nz(4), 9 * nz(4)
    for n in names:
        x0, r0 = towns[n]["x"], towns[n]["y"]
        s = (slice(2 * (r0 - 34), 2 * (r0 + 34) + 1), slice(2 * (x0 - 4), 2 * (x0 + 80) + 1)); oy, ox = s[0].start, s[1].start
        h = hei[s][..., 0].astype(np.float32); g = gro[s].copy(); c = cli[s].copy(); sea = (hei[s][..., 0] == 0) & (hei[s][..., 1] == 0)
        mt = is_(g, MNT_HI) | is_(g, MNT_LO); yy, xx = np.mgrid[0:h.shape[0], 0:h.shape[1]]; cy = 2 * r0 + 1 - oy
        share = mt[cy - 26:cy + 27].mean(0) > .3; lb, _ = ndimage.label(ndimage.binary_closing(share, iterations=4)); big = np.bincount(lb)[1:].argmax() + 1
        xa, xb = np.where(lb == big)[0][[0, -1]]
        # the old trench goes: heights, ground and climate come from beside it
        tr = (abs(yy - cy) <= 9) & (xx >= 2 * 6) & (xx <= xb + 8) & ~sea
        wall = ndimage.binary_closing(np.pad(mt & ~tr, 24, mode="edge"), iterations=14)[24:-24, 24:-24]
        flat = near(h, ~tr & ~sea); sm = ndimage.gaussian_filter(flat, 3); h = np.where(tr, sm + np.where(wall, 10 * n1[s], 0), h)
        g = np.where(tr[..., None], near(g, ~tr & ~sea & ~mt, (ja[s], jb[s])), g); g[tr & is_(g, DENSE)] = SPARSE; plain = ~tr & ~sea & ~mt & ~is_(c, ALPINE) & ~is_(c, SNOWMT)
        c = np.where(tr[..., None], near(c, plain), c); m = tr & wall; g[m] = MNT_HI; c[m] = SNOWMT; mt = is_(g, MNT_HI) | is_(g, MNT_LO)
        # a winding valley line through the wall
        xs = np.arange(xa - 14, xb + 15); t = (xs - xs[0]) / (xs[-1] - xs[0]); line = cy + 7 * np.sin(2 * np.pi * (t * 1.15 + .1)) * np.sin(np.pi * t) + 2.5 * np.interp(xs, np.arange(h.shape[1]), n2[s][h.shape[0] // 2]) * np.sin(np.pi * t)
        on = np.zeros(h.shape, bool); on[np.round(line).astype(int).clip(0, h.shape[0] - 1), xs.clip(0, h.shape[1] - 1)] = True
        d, (ly, lx) = edt(~on, return_indices=True); d = np.maximum(d + 1.3 * n1[s], np.minimum(d, 2))
        low = ndimage.gaussian_filter(np.where(mt, np.nan_to_num(near(h, ~mt & ~sea)), h), 6)
        a_, b_ = low[cy, max(0, xs[0])], low[cy, min(h.shape[1] - 1, xs[-1])]
        fl = np.interp(lx, [xs[0], xs[-1]], [a_, b_]) + 12 * np.sin(np.pi * np.clip((lx - xs[0]) / (xs[-1] - xs[0]), 0, 1)) ** 2 + .8 * n1[s]
        q = np.clip((d - FLOOR + 1) / (RISE + 5 * n2[s]), 0, 1); q = q * q * (3 - 2 * q); ends = np.clip(np.minimum(xx - xs[0], xs[-1] - xx) / 12, 0, 1)
        h = np.where(mt | wall, np.minimum(h, fl + (h - fl) * q), h * (1 - ends * (1 - q)) + fl * ends * (1 - q))
        cov = near(g, plain & ~is_(g, DENSE) & ~is_(g, HILLS), (ja[s], jb[s])); cc = near(c, plain); rock = mt | wall
        f = d <= FLOOR; e = (d > FLOOR) & (d <= FLOOR + 2.6) & rock; lo = (d > FLOOR + 2.6) & (d <= FLOOR + 12) & rock
        g[f & (rock | is_(g, DENSE))] = cov[f & (rock | is_(g, DENSE))]; c[f | e] = cc[f | e]; g[e] = HILLS; g[lo] = MNT_LO; c[lo] = ALPINE
        ok = ~sea; hh = hei[s].copy(); hh[ok] = np.clip(np.round(h), 1, 255).astype(np.uint8)[ok][:, None]; hei[s] = hh
        gg = gro[s].copy(); gg[ok] = g[ok]; gro[s] = gg; c2 = cli[s].copy(); c2[ok] = c[ok]; cli[s] = c2
        ty, tx = np.where((d[1::2, 1::2] <= FLOOR + 2.6) & (xx[1::2, 1::2] >= xa - 6) & (xx[1::2, 1::2] <= xb + 6)); gates[ty + oy // 2, tx + ox // 2] = True
        print(f"gate {n}: wall tiles x {(xa + ox) // 2}..{(xb + ox) // 2}, floor heights {a_:.0f} -> {b_:.0f}")
    return gates
