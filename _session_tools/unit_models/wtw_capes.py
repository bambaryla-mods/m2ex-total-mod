"""Hang the Warcraft capes the way SS6.3's own caped units wear theirs. Used by wtw_grips.py ({"cape": "rider"} / {"cape": "foot"}).

All human capes of Warcraft Total War are one piece of cloth (386 triangles, same order), on riders frozen in mid-flap and
hung on the chest, on foot hung on the hips like a board. Nothing in the game simulates cloth: shape and bones are all there is.
rider: shape and grip of the Arnor Knights (arkn_lod0.mesh) - down the back and onto the rump, the grip passing from chest to
       hips on the way. Where a point sits along the cloth comes from the pikemen's cape, which hangs straight (wtw_cape_hang.json).
foot:  like the Eriador general's (thighs below the hips, calves below the knees, so it swings with the stride), but at half
       strength with the hips: at full strength the hem tucks in under bent knees in the fighting stance.
Both can be run again on their own result.
"""
import json
from pathlib import Path

import numpy as np

HANG = Path(__file__).with_name("wtw_cape_hang.json")
TOP = .40                                                      # riders: above this the cape keeps its clasp and shoulders
#        y, z behind the cape's place at TOP (Arnor Knights, the hem carried on a little over the rump)
CURVE = np.array([[.40, 0], [.30, -.02], [.15, -.05], [.05, -.10], [-.05, -.17], [-.14, -.28], [-.20, -.42], [-.25, -.60]])
GRIP = np.array([[-.30, .1], [-.2, .2], [-.1, .4], [0, .6], [.15, .8], [.3, .9], [.36, 1]])     # y -> share of the chest


def capes(m):
    """vertex numbers of every full cape (not the loose collars)"""
    out = []
    for g in m.groups:
        t = np.array(g.indices, int)
        if "cloak" in g.name.lower() and len(t) == 386 * 3:
            out.append(np.unique(t))
    assert out
    return out


def put(W, raw, v, low, a, b, w):
    """bone a with weight w, the rest on bone b"""
    one = w > .97
    raw[v, 2], raw[v, 1] = [low.index("bone_" + x) for x in a], np.where(one, 255, [low.index("bone_" + x) for x in b])
    W[v] = np.where(one[:, None], (1, 0), np.stack([w, 1 - w], 1))


def rider(P, W, raw, low, v):
    hang = np.array(json.loads(HANG.read_text()))
    assert len(hang) == len(v)
    x, y, z = hang.T
    k = (y < TOP) & (z < 0)                                    # what hangs (the clasp on the chest stays)
    q = P[v]
    near = k & (y > TOP - .12)
    back = lambda Y, Z, sel: Z[sel & (np.abs(x) < .08)].min()
    z0 = back(y, q[:, 2], (y >= TOP) & (z < 0) & (y < .5))     # where this body's cape is at the top
    mid_y = np.unique(y[k & (np.abs(x) < .12)])
    mid = np.interp(y, mid_y, [z[k & (y == t)].min() for t in mid_y])      # the spine of the hanging cloth
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(CURVE, axis=0).T))]
    s = np.clip((TOP - y) / (TOP - y[k].min()), 0, 1) * L[-1]
    cy, cz = np.interp(s, L, CURVE[:, 0]), np.interp(s, L, CURVE[:, 1]) + z0
    ty, tz = np.interp(s + .02, L, CURVE[:, 0]) - np.interp(s - .02, L, CURVE[:, 0]), np.interp(s + .02, L, CURVE[:, 1]) - np.interp(s - .02, L, CURVE[:, 1])
    n = np.hypot(ty, tz)
    ny, nz = -tz / n, ty / n                                   # square to the cloth, outwards: back, then up
    fold = z - mid                                             # > 0: towards the body
    lie = np.clip(s / L[-1] * 1.6 - .5, 0, 1)                  # 1 = lies on the rump, its sides fall
    d = -fold * np.sign(-nz + 1e-9) * (1 - lie)
    new = np.stack([x * (1 + .06 * lie), cy + ny * d - .45 * lie * np.clip(np.abs(x) - .05, 0, 1) ** 1.5, cz + nz * d], 1)
    t = np.clip((TOP - y) / .12, 0, 1)[:, None]
    P[v[k]] = (q * (1 - t) + new * t)[k]
    w = np.interp(P[v, 1], GRIP[:, 0], GRIP[:, 1])
    b = v[k]
    put(W, raw, b, low, ["torso"] * len(b), ["pelvis"] * len(b), w[k])


def foot(P, W, raw, low, v, knee=-.6):
    x, y, z = P[v].T
    k = y < -.06                                               # the sides too, or they stay behind as spikes
    side = np.where(x >= 0, "r", "l")
    w = np.interp(y, [knee - .25, knee, -.06], [.45, .5, .3])
    part = np.where(y > knee, "thigh", "lowerleg")
    b = v[k]
    put(W, raw, b, low, [a + p for a, p in zip(side[k], part[k])], ["pelvis"] * len(b), (w * np.clip(np.abs(x) / .12, .35, 1))[k])


def apply(m, how, P, W, raw, low):
    for v in capes(m):
        (rider if how == "rider" else foot)(P, W, raw, low, v)
    for g in m.groups if how == "foot" else ():                # the back flap of a tabard under it swings along, or it comes out
        if g.name.lower() == "tabard":
            v = np.unique(np.array(g.indices, int))
            foot(P, W, raw, low, v[P[v, 2] < 0])
