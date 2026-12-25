"""Refit a Warcraft Total War footman (footman_base / footman_upg_2..4) to the medieval soldier rig.

Those meshes play MTW2_Swordsman clips but were modelled off it: the torso and head sit ~10 cm in front of the spine,
shoulders/hands reach too far out, ankles are too high, the hips follow the stomach bone, every vertex follows ONE bone
and the cloak is glued to the chest. refit() moves each segment so its joints land on the rig's (all four levels share
one body, so one set of numbers does them all) and gives the joints two-bone weights.

Run by the toolkit's python (mods/Medieval2-GUI-Toolkit/runtime/python.exe); it needs numpy. Sources are only read:
    wtw_refit.py <src.mesh> <out.mesh> [--look warcraft|medieval]
Axes: x = left/right (right arm +x), y = up, z = forward; origin = pelvis. Numbers below are metres in the T-pose.
"""
import os
import sys
from array import array

import numpy as np

TK = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3, "Medieval2-GUI-Toolkit")
sys.path.insert(0, os.path.normpath(TK))
from unittransfer import mesh  # noqa: E402

#: what the two looks differ in
LOOKS = {
    # joints right, Warcraft bulk kept
    "warcraft": dict(hand=0.80, arm=1.0, chest=0.88, foot=0.88, sword=0.92, shield=0.92, head=1.0, pauldron=1.0),
    # joints right, proportions of the medieval models
    "medieval": dict(hand=0.62, arm=0.86, chest=0.80, foot=0.74, sword=0.80, shield=0.84, head=0.95, pauldron=0.88),
}


def step(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerpx(v, xs, ys):
    """np.interp that carries the end slopes on past the last knots."""
    r = np.interp(v, xs, ys)
    lo = (ys[1] - ys[0]) / (xs[1] - xs[0])
    hi = (ys[-1] - ys[-2]) / (xs[-1] - xs[-2])
    return np.where(v < xs[0], ys[0] + (v - xs[0]) * lo, np.where(v > xs[-1], ys[-1] + (v - xs[-1]) * hi, r))


def torso_map(p, L):
    x, y, z = p.T
    yk = [-.125, .182, .486, .649]
    ny = lerpx(y, yk, [-.155, .205, .488, .645])
    kx = np.interp(y, [-.125, .182, .40, .50, .649], [.96, .98, L["chest"], L["chest"], .95])
    cz = np.interp(y, yk, [.103, .123, .075, .115])
    tz = np.interp(y, yk, [.030, .035, .010, .000])
    return np.stack([x * kx, ny, tz + (z - cz) * .95], 1)


def arm_map(p, L):
    x, y, z = p.T
    s, sg, right = np.abs(x), np.sign(x), x > 0
    sk = [.30, .522, .806, 1.11]
    wrist = .768
    ns = lerpx(s, sk, [.30 * L["chest"], .478, wrist, wrist + (1.11 - .806) * L["hand"]])
    cy = np.where(right, np.interp(s, sk, [.484, .488, .486, .465]), np.interp(s, sk, [.484, .487, .472, .445]))
    ty = np.interp(s, sk, [.488, .497, .500, .494])
    cz = np.interp(s, sk, [.018, -.023, .001, .025])
    tz = np.interp(s, sk, [-.030, -.036, -.014, -.006])
    k = np.interp(s, [.30, .42, .70, .83], [.95, L["arm"], L["arm"], max(L["hand"], .72)])
    return np.stack([sg * ns, ty + (y - cy) * k, tz + (z - cz) * k], 1)


def leg_map(p, L):
    x, y, z = p.T
    a, sg = np.abs(x), np.sign(x)
    yk = [-.96, -.772, -.481, -.125]
    ny = lerpx(y, yk, [-.96, -.850, -.468, -.155])
    cx, tx = np.interp(y, yk, [.18, .18, .164, .125]), np.interp(y, yk, [.146, .144, .134, .120])
    cz, tz = np.interp(y, yk, [.0, -.001, .010, .103]), np.interp(y, yk, [-.015, -.017, .012, .030])
    kx = np.interp(y, yk, [L["foot"], L["foot"] + .04, .94, .96])
    kz = np.interp(y, yk, [L["foot"], L["foot"] + .06, .94, .95])
    return np.stack([sg * (tx + (a - cx) * kx), ny, tz + (z - cz) * kz], 1)


def head_map(p, L):
    x, y, z = p.T
    k = L["head"]
    return np.stack([x * k, .645 + (y - .649) * k, .0 + (z - .115) * k], 1)


def body_map(p, part, L):
    """part: 0 torso/hips, 1 arm, 2 leg, 3 head."""
    out = np.where((part == 3)[:, None], head_map(p, L), np.where((part == 2)[:, None], leg_map(p, L), torso_map(p, L)))
    a = np.where(part == 1, step(np.abs(p[:, 0]), .24, .34), np.where(part == 0, step(np.abs(p[:, 0]), .27, .36), 0))
    return out * (1 - a)[:, None] + arm_map(p, L) * a[:, None]


def around(p, src, dst, k):
    return (p - np.array(src)) * k + np.array(dst)


def refit(src, look="medieval", steps=("move", "weights"), **over):
    L = dict(LOOKS[look], **over)
    m = mesh.read_mesh(src, layout=True)
    n = m.vertices
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    W = np.array(m.weights, "f8").reshape(-1, 2)
    raw = np.frombuffer(m.bone_ids, "u1").reshape(-1, 4).copy()       # byte 2 = first bone, byte 1 = second (255 none)
    low = [b.lower() for b in m.bones]
    bone = {b: i for i, b in enumerate(low)}
    main = np.array(low)[np.where(W[:, 0] >= W[:, 1], raw[:, 2], np.where(raw[:, 1] == 255, raw[:, 2], raw[:, 1]))]
    kind = np.full(n, "", "U10")
    for g in m.groups:
        u = g.name.upper()
        k = ("sword" if u.startswith("PRIMARY") else "pauldron" if "SHOULDER" in u else "shield" if "SHIELD" in u
             else "helm" if "HELM" in u else "cloak" if u == "CLOAK" else "tabard" if u == "TABARD" else "body")
        kind[np.unique(np.array(g.indices, int))] = k
    part = np.zeros(n, int)
    for b, v in (("arm", 1), ("elbow", 1), ("hand", 1), ("thigh", 2), ("leg", 2), ("foot", 2), ("head", 3), ("jaw", 3)):
        part[np.char.find(main, b) >= 0] = v
    part[np.isin(kind, ["pauldron", "cloak"])] = 0
    part[kind == "tabard"] = 0

    def move(p):
        q = body_map(p, part, L)
        # gear is scaled evenly about the hand / forearm that carries it, so it keeps its shape
        grip = np.array([[.97, .465, .020]])
        q = np.where((kind == "sword")[:, None], around(p, grip[0], arm_map(grip, L)[0], L["sword"]), q)
        q = np.where((kind == "shield")[:, None], around(p, [-.80, .475, -.07], [-.715, .500, -.06], L["shield"]), q)
        # a pauldron keeps its shape too: it follows the point of the shoulder it sits on
        for sg in (1, -1):
            at = np.array([[sg * .27, .50, .06]])
            to = body_map(at, np.array([0]), L)[0]
            q = np.where(((kind == "pauldron") & (p[:, 0] * sg > 0))[:, None], around(p, at[0], to, L["pauldron"]), q)
        # cloak: hem kept off the ground when he crouches; tabard: a little clear of the thighs under it
        hem = np.where((kind == "cloak") & (p[:, 1] < -.125), (p[:, 1] + .125) * -.30, 0)
        fwd = np.where(kind == "tabard", np.where(p[:, 2] > .1, .05 + .06 * np.clip(1 - np.abs(p[:, 0]) / .14, 0, 1), -.02) * step(-p[:, 1], -.05, .25), 0)
        return q + np.stack([hem * 0, hem, fwd], 1)

    Q = move(P) if "move" in steps else P
    if "move" in steps:                                        # normals: inverse transpose of the move's slope
        e = 1e-4
        J = np.stack([(move(P + e * np.eye(3)[i]) - move(P - e * np.eye(3)[i])) / (2 * e) for i in range(3)], 2)
        N = np.einsum("nji,nj->ni", np.linalg.inv(J), N)
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    if "weights" in steps:
        x, y, z = Q.T
        s = np.abs(x)
        side = np.where(x > 0, "r", "l")
        chain = np.zeros((n, len(low)))                        # dense, the two strongest are kept

        def add(sel, name, w):
            """name may hold '?' = the vertex's own side"""
            for sd in ("r", "l") if "?" in name else ("",):
                c = sel & (side == sd) if sd else sel
                chain[c, bone[name.replace("?", sd)]] += w[c]

        body = np.isin(kind, ["body", "cloak", "tabard"]) & (part != 3)
        tor = body & (part == 0)
        up1, up2 = step(y, .10, .27), step(y, .29, .43)        # pelvis -> stomach -> chest
        arm = step(s, .30 * L["chest"] - .045, .30 * L["chest"] + .06) * (kind == "body") * (y > .3)
        neck = step(y, .60, .69) * (s < .14) * (kind == "body")
        leg = 1 - step(y, -.22, -.05)
        leg = np.where(part == 2, np.maximum(leg, .5), leg * step(s, .0, .07))      # inner thighs belong to the leg
        leg = np.where(kind == "cloak", (1 - step(y, -.60, .05)) * .55 * step(s, .0, .16), leg)
        tab = kind == "tabard"                                 # its own thigh weights are good, only its top was on the
        own = np.where(np.char.find(main, "thigh") >= 0, 1.0, 0.0)                      # stomach instead of the pelvis
        leg = np.where(tab, own, leg)
        up1 = np.where(tab, 0, up1)
        add(tor, "bone_pelvis", (1 - up1) * (1 - leg))
        add(tor, "bone_?thigh", (1 - up1) * leg)
        add(tor, "bone_abs", up1 * (1 - up2))
        add(tor, "bone_torso", up1 * up2 * (1 - arm) * (1 - neck))
        add(tor, "bone_head", up1 * up2 * neck)
        add(tor, "bone_?upperarm", up1 * up2 * arm)
        a = body & (part == 1)
        el, wr = step(s, .478 - .045, .478 + .045), step(s, .768 - .03, .768 + .025)
        add(a, "bone_torso", 1 - arm)
        add(a, "bone_?upperarm", arm * (1 - el))
        add(a, "bone_?elbow", arm * el * (1 - wr))
        add(a, "bone_?hand", arm * wr)
        lg = body & (part == 2)
        kn, an = 1 - step(y, -.468 - .06, -.468 + .05), 1 - step(y, -.850 - .03, -.850 + .03)
        add(lg, "bone_pelvis", 1 - leg)
        add(lg, "bone_?thigh", leg * (1 - kn))
        add(lg, "bone_?lowerleg", leg * kn * (1 - an))
        add(lg, "bone_?foot", leg * kn * an)
        hd = (kind == "body") & (part == 3)
        add(hd, "bone_head", np.maximum(step(y, .57, .66), .25))
        add(hd, "bone_torso", 1 - np.maximum(step(y, .57, .66), .25))
        pd = kind == "pauldron"                                # rides the collar bone, so it lifts with the arm
        add(pd, "bone_?clavical", step(s, .05, .20))
        add(pd, "bone_torso", 1 - step(s, .05, .20))
        c = chain.sum(1) > 0
        order = np.argsort(-chain, 1)[:, :2]
        w = np.take_along_axis(chain, order, 1)
        w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        one = w[:, 1] < .02
        w[one] = (1, 0)
        raw[c, 2] = order[c, 0]
        raw[c, 1] = np.where(one, 255, order[:, 1])[c]
        W[c] = w[c]
    m.positions, m.normals = array("f", Q.ravel().tolist()), array("f", N.ravel().tolist())
    m.weights, m.bone_ids = array("f", W.ravel().tolist()), raw.tobytes()
    return m


if __name__ == "__main__":
    look = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else "medieval"
    mesh.write_mesh(refit(sys.argv[1], look), sys.argv[2])
    print("wrote", sys.argv[2], "look", look)
