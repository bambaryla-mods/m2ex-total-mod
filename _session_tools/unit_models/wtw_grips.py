"""Make Warcraft Total War soldiers hold what they carry. Called by wtw_polish.py after the skeleton fit.

grips.json (wtw_grips.json) has per model a list of steps, done in order on the mesh in rest pose (T-pose, x right, y up, z forward):
  {"take": <start of the group names>, "side": "r"|"l"|null, "bone": <bone to hang it on>, "turn": [x, y, z degrees],
   "about": [x, y, z], "scale": k, "move": [x, y, z], "only": <bone>}   shift, turn, rebind a weapon or shield ("only" what hangs there)
  {"arm": "r"|"l"|"rl", "knots": [[x, outward, up, forward], ...]}      slide the arm, its hand and what that holds; between knots it stretches
  {"bones": "rl", "cuts": [[x, "upperarm"], [x, "elbow"], [9, "hand"]]}  every loose piece of an arm follows one bone, by where its middle is
  {"slim": "rl", "knots": [[x, x after, thickness], ...]}               thinner or shorter arms: along the arm x goes to "x after", its
                                                                        cross-section is scaled; what the hand holds goes with the palm
  {"cape": "rider"|"foot"}                                              hang the cape like SS6.3's own (wtw_capes.py)
  {"fist": "r"|"rl", "round": <weapon group>, "radius": r}              close the fingers round the weapon's shaft (the left hand: round
                                                                        the same spot of the palm)
"""
import json
from array import array
from pathlib import Path

import numpy as np

import wtw_capes
import wtw_fit as X

GRIPS = json.loads(Path(__file__).with_suffix(".json").read_text())


def turn(deg):
    a, b, c = np.radians(deg)
    rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def groups(m, take):
    return [g for g in m.groups if g.name.lower().startswith(take) or take == "shield" and X.is_arm(g.name) and "shield" in g.name.lower()]


def verts(m, take):
    g = groups(m, take)
    assert g, take
    return np.unique(np.concatenate([np.array(x.indices, int) for x in g]))


def body_verts(m):
    k = np.zeros(len(m.positions) // 3, bool)
    for g in m.groups:
        if not X.is_arm(g.name):
            k[np.array(g.indices, int)] = True
    return k


def fist(P, hand, at, r, thick=.016, start=12.):
    """wrap the fingers round the shaft: what lies beyond the knuckles goes round it at one distance, keeping its length"""
    d = P[hand][:, :2] * (np.sign(np.median(P[hand, 0])), 1) - at
    rho = np.hypot(*d.T)
    th = np.degrees(np.arctan2(d[:, 0], d[:, 1]))              # 0 = above the shaft, 90 = fingertips side, 180 = below
    f = (th > start) & (th < 175) & (d[:, 0] > 0)
    if not f.any():
        return
    c = np.polyval(np.polyfit(th[f], rho[f], 2), th)           # the middle of the finger at that angle
    q = np.linspace(start, 175, 60)
    len_ = np.cumsum(np.r_[0, np.hypot(np.diff(np.polyval(np.polyfit(th[f], rho[f], 2), q) * np.sin(np.radians(q))),
                                       np.diff(np.polyval(np.polyfit(th[f], rho[f], 2), q) * np.cos(np.radians(q))))])
    R = r + thick
    new = start + np.degrees(np.interp(th, q, len_) / R)
    e = X.step(th, start, start + 35)
    rr = (c * (1 - e) + R * e) + np.clip(rho - c, -thick, thick)
    new = th * (1 - e) + np.minimum(new, 215) * e
    sg = np.sign(np.median(P[hand, 0]))
    out = np.stack([sg * (at[0] + rr * np.sin(np.radians(new))), at[1] + rr * np.cos(np.radians(new))], 1)
    P[hand[f], :2] = out[f]


def shaft(m, P, take, z):
    """middle of a weapon's cross-section at depth z"""
    g = groups(m, take)[0]
    T = np.array(g.indices, int).reshape(-1, 3)
    c = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        A, B = P[T[:, a]], P[T[:, b]]
        k = (A[:, 2] - z) * (B[:, 2] - z) < 0
        c.append(A[k] + ((z - A[k, 2]) / (B[k, 2] - A[k, 2]))[:, None] * (B[k] - A[k]))
    c = np.concatenate(c)
    return (c.min(0) + c.max(0))[:2] / 2


def apply(m, name):
    P0 = np.array(m.positions, "f8").reshape(-1, 3)
    P, N = P0.copy(), np.array(m.normals, "f8").reshape(-1, 3)
    low, W, raw, main = X.labels(m)
    body, at = body_verts(m), X.weld(P0)
    T = np.concatenate([np.array(g.indices, int).reshape(-1, 3) for g in m.groups])
    for s in GRIPS[name]:
        if "take" in s:
            v = verts(m, s["take"])
            if s.get("side"):
                v = v[(P[v, 0] > 0) == (s["side"] == "r")]
            if "only" in s:
                v = v[main[v] == "bone_" + s["only"]]
            assert len(v), (name, s)
            M, o = turn(s.get("turn", (0, 0, 0))), np.array(s.get("about", (0, 0, 0)), "f8")
            P[v] = (P[v] - o) @ M.T * s.get("scale", 1) + o + np.array(s.get("move", (0, 0, 0)))
            N[v] = N[v] @ M.T
            if "bone" in s:
                raw[v, 2], raw[v, 1], W[v] = low.index("bone_" + s["bone"]), 255, (1, 0)
        if "cape" in s:
            wtw_capes.apply(m, s["cape"], P, W, raw, low)
        for sd in s.get("arm", ""):
            sg = 1 if sd == "r" else -1
            held = np.isin(main, [f"bone_{sd}{b}" for b in ("hand", "elbow", "upperarm")]) | ((main == "bone_weapon01") & (sd == "r"))
            k = held & (sg * P[:, 0] > 0)
            kn = np.array(s["knots"], "f8").T
            P[k & body] += np.stack([np.interp(sg * P[k & body, 0], kn[0], c) for c in kn[1:]], 1) * (sg, 1, 1)
            P[k & ~body] += kn[1:, -1] * (sg, 1, 1)            # what the hand holds goes with it in one piece
        for sd in s.get("slim", ""):
            sg = 1 if sd == "r" else -1
            x, (k0, k1, thick) = sg * P[:, 0], np.array(s["knots"], "f8").T
            k = np.isin(main, [f"bone_{sd}{b}" for b in ("hand", "elbow", "upperarm")]) & (x > k0[0])
            at_x = np.linspace(k0[0], x[k & body].max(), 12)
            mid = np.array([X.middle(P[k & body & (np.abs(x - v) < .05)])[1:] for v in at_x])   # the limb's own middle line
            thin = lambda q, v: np.column_stack([sg * (np.interp(v, k0, k1) + np.maximum(v - k0[-1], 0)),
                                                 *[c + (q[:, i] - c) * np.interp(v, k0, thick)
                                                   for i, c in ((1, np.interp(v, at_x, mid[:, 0])), (2, np.interp(v, at_x, mid[:, 1])))]])
            palm = X.middle(P[k & body & (main == f"bone_{sd}hand")])[None]
            P[(k | (main == "bone_weapon01") & (x > 0) & (sd == "r")) & ~body] += (thin(palm, sg * palm[:, 0]) - palm)[0]
            P[k & body] = thin(P[k & body], x[k & body])
        for sd in s.get("bones", ""):
            k = body & np.isin(main, [f"bone_{sd}{b}" for b in ("hand", "elbow", "upperarm")])
            piece = X.components(at[np.array([t for t in T if k[t].all()])], at.max() + 1)[at]
            for c in np.unique(piece[k]):
                v = np.where(k & (piece == c))[0]
                mid = np.abs(X.middle(P[v])[0])
                raw[v, 2], raw[v, 1], W[v] = low.index(f"bone_{sd}" + next(b for x, b in s["cuts"] if mid < x)), 255, (1, 0)
            main = np.array(low + ["none"])[np.minimum(raw[:, 2], len(low))]
        for sd in s.get("fist", ""):
            hand = {b: np.where(body & (main == f"bone_{b}hand") & (np.abs(P[:, 2]) < .2))[0] for b in "rl"}
            if sd == "r":
                rest = X.middle(P[hand["r"]])                  # before its fingers move
            at_ = shaft(m, P, s["round"], P[hand["r"], 2].mean())
            if sd == "l":                                      # the other hand, the other way round
                at_ = at_ + (X.middle(P[hand["l"]]) * (-1, 1, 1) - rest)[:2]
            fist(P, hand[sd], at_, s["radius"])
    moved = np.abs(P - P0).max(1) > 1e-6
    k = body & moved
    N[k] += (X.soft_normals(P, T, at) - X.soft_normals(P0, T, at))[at][k]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    m.positions, m.normals = array("f", P.ravel().tolist()), array("f", N.ravel().tolist())
    m.weights, m.bone_ids = array("f", W.ravel().tolist()), raw.tobytes()
