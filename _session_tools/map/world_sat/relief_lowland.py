"""The lowlands of the satellite map get shape and a medieval face (user 2026-12-18: "everything is so flaaaaaaat. compare for
example poland to old map's poland", then "yes, do all three across the whole map"). Called by world_relief.py.
  relief()  rolling country: the real hills of ETOPO1, made several times taller, with smaller ones between them, some
            districts hillier than others. Rivers keep their bed, so they run in shallow valleys; towns, ports and castle
            sites stand on level ground; shores, mountains and the fixed parts stay as they were.
  cover()   the satellite shows today's fields nearly everywhere. Fields now stay around towns and along rivers, the rest
            becomes woods, wild land and meadows in about the shares of the old map. Passability does not change here;
            relief_forests.py then plants dense forest in the hearts of the new woods."""
import numpy as np
from scipy import ndimage
from worldlib import *
edt = ndimage.distance_transform_edt; up = lambda t: np.pad(t.repeat(2, 0).repeat(2, 1), ((0, 1), (0, 1)), mode="edge")
SOFT = (SPARSE, MEDF, LOWF, WILD, HIGHF)
# shares of a climate's soft (walkable, not hilly) land: fields, open woods, wild land, poor grass; meadows are what is left
MIX = {"DECID": (.09, .44, .22, .10), "CONIF": (.02, 0, 0, 0), "MEDIT": (.10, .22, .30, .14), "HIGHL": (.03, .10, .45, .20), "SEMI": (.10, .12, .40, .18),
       "STEPPE": (.05, .08, .42, .28), "ROCKY": (.03, .02, .66, .24), "TROP": (.08, .52, .10, .08), "ALPINE": (.03, .30, .25, .22)}


def blur(a, s):
    """wide blurs on a small copy"""
    f = max(1, int(s // 4))
    if f == 1:
        return ndimage.gaussian_filter(a.astype(np.float32), s)
    H, W = a.shape; b = np.pad(a.astype(np.float32), ((0, -H % f), (0, -W % f)), mode="edge"); b = b.reshape(b.shape[0] // f, f, -1, f).mean((1, 3)); b = ndimage.gaussian_filter(b, s / f)
    y, x = (np.arange(H) + .5) / f - .5, (np.arange(W) + .5) / f - .5; return ndimage.map_coordinates(b, np.meshgrid(y, x, indexing="ij"), order=1, mode="nearest")


def relief(hei, gro, reg, fea, elev, fixed, meV, ice, sites, nz):
    h = hei[..., 0].astype(np.float32); sea = (h == 0) & (hei[..., 1] == 0); land = ~sea; mnt = np.any([is_(gro, c) for c in (MNT_HI, MNT_LO)], 0)
    e = ndimage.gaussian_filter(np.maximum(elev, 0), 1.0); w = land.astype(np.float32)
    loc = lambda a, s: blur(a * w, s) / np.maximum(blur(w, s), .05)
    a = e - loc(e, 11); z = a / (np.sqrt(np.maximum(loc(a * a, 30), 0)) + 14); z = np.clip(z, -2.2, 2.6)                                  # the real hills, evened between plain and upland
    n1, n2, n3 = nz(7), nz(3.2), nz(1.5); z = .75 * z + .62 * n1 + .42 * n2 + .08 * n3
    much = np.clip(11 + 3.6 * nz(45) + 2.4 * nz(18), 4.5, 19)                                                                          # hilly districts and calmer ones
    lift = much * np.log1p(np.exp(1.5 * (z + .15))) / 1.5; lift = np.where(lift > 24, 24 + 14 * np.tanh((lift - 24) / 22), lift)
    wet = up(np.any([is_(fea, c) for c in (RIVER, SOURCE, FORD)], 0)); dr = edt(~wet); lift = lift * (1 - np.exp(-(np.maximum(dr - 2, 0) / 6) ** 2)) + 3.5 * (1 - np.exp(-(np.maximum(dr - 2, 0) / 5) ** 2))
    lift *= np.clip((edt(land) - 1) / 9, 0, 1) * np.clip(edt(~meV) / 14, 0, 1) * np.clip(edt(~ice) / 10, 0, 1) * np.clip(1 - ndimage.gaussian_filter(mnt.astype(np.float32), 2.5) * 1.3, 0, 1)
    flat = up(is_(reg, SETTLE) | is_(reg, PORT) | sites); d, (iy, ix) = edt(~flat, return_indices=True); t_ = np.clip((d - 3.5) / 8, 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
    lift = t_ * lift + (1 - t_) * ndimage.gaussian_filter(lift, 4)[iy, ix]                                                               # level ground at the height of the country around
    lift *= np.clip((dr - 1) / 4, 0, 1); lift[fixed] = 0
    new = np.where(fixed, h, np.minimum(h + lift, np.maximum(h, 1 + 2.2 * edt(land)))); new = np.maximum(np.round(np.minimum(new, 252)), h).astype(np.uint8)
    hei[land] = new[land][:, None]; m = land & ~fixed & ~mnt & (h < 45); g0, g1 = (np.hypot(*np.gradient(q.astype(np.float32)))[m] for q in (h, new))
    print("lowland: slope mean %.2f -> %.2f, p90 %.2f -> %.2f, p99 %.2f -> %.2f, lift mean %.1f max %d" % (g0.mean(), g1.mean(), *(np.percentile(q, p) for p in (90, 99) for q in (g0, g1)), (new - h)[m].mean(), (new - h)[m].max()))


def cover(gro, cli, reg, fea, lcv, fixed, nz):
    """returns the new woods (vertices), for relief_forests"""
    soft = np.any([is_(gro, c) for c in SOFT], 0) & ~fixed; was = gro.copy(); wet = up(np.any([is_(fea, c) for c in (RIVER, SOURCE, FORD)], 0)); town = up(is_(reg, SETTLE))
    crop = blur(np.isin(lcv, (12, 13, 14)), 3); tree = blur(np.isin(lcv, (1, 2, 3, 4, 5)) + .6 * (lcv == 8), 3); dt, dr = edt(~town), edt(~wet)
    f1, f2, f3, f4, f5, f6 = nz(5), nz(12), nz(2.2), nz(26), nz(9), nz(4)
    farm = 1.5 * crop + 1.9 * np.exp(-(dt / 9) ** 2) + .8 * np.exp(-(dr / 6) ** 2) + .38 * f1 + .30 * f2 + .16 * f3
    wood = 1.0 * (tree - blur(tree, 40)) + .35 * tree + .55 * f5 + .20 * f4 + .38 * f6 + .16 * f3 - .9 * np.exp(-(dt / 6) ** 2)
    wild = .5 * nz(11) + .4 * nz(5) + .25 * nz(22) + .15 * f3 - .35 * crop; poor = .5 * nz(8) + .4 * nz(18) + .2 * nz(3); woods = np.zeros(soft.shape, bool)
    share = lambda m: {n: round(100 * (is_(gro, c) & m).sum() / max(m.sum(), 1)) for n, c in (("fields", HIGHF), ("woods", SPARSE), ("wild", WILD), ("poor", LOWF), ("meadow", MEDF))}
    for n, (a, b, c, d) in MIX.items():
        m = is_(cli, globals()[n]) & soft; k = m.sum()
        if k < 100:
            continue
        s0 = share(m); left = m.copy()

        def take(score, part):
            q = left & (score >= np.partition(score[left], -max(1, int(part * k)))[-max(1, int(part * k))]) if part * k >= 1 and left.sum() > part * k else left & False
            left[q] = False; return q
        if n == "CONIF":                                                     # the taiga is done by the forest step; only its few fields shrink
            q = m & is_(gro, HIGHF) & (farm < 1.6); gro[q] = np.where((f5 > 0)[q][:, None], SPARSE, MEDF)
        else:
            fields, trees, wl_, pr = take(farm, a), take(wood, b), take(wild, c), take(poor, d)
            for q, col in ((fields, HIGHF), (trees, SPARSE), (wl_, WILD), (pr, LOWF), (left, MEDF)):
                gro[q] = col
            woods |= trees
        print(f"cover {n:7s}", s0, "->", share(m))
    ok = lambda a: np.any([is_(a, c) for c in IMPG], 0); assert (ok(gro) == ok(was)).all() and (gro[~soft] == was[~soft]).all()
    return woods
