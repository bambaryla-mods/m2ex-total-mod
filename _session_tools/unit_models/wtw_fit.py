"""Fit a Warcraft Total War body to the skeleton it plays (generalised from wtw_refit.py and wtw_ogre_bonecrushers.py).

Those models were bound off their rigs: knees, ankles, elbows and wrists sit up to 15% of the body height from the
joints that bend them, the hips hang on the chest or stomach bone and every vertex follows one bone.
fit(m, names, pivots) changes a unittransfer mesh in place:
  1. finds the model's own joints (where its vertices change bone, else the middle of the limb there),
  2. slides each limb so those joints land on the rig's - the limb keeps its thickness, soles stay on the ground,
  3. gives the joints two-bone weights around the rig's pivots, hips on the pelvis; small loose pieces stay rigid.
Axes: x = left/right (right +x), y = up, z = forward; origin = pelvis; T-pose.
"""
from array import array
from collections import defaultdict

import numpy as np

ARMS = ("primary", "secondary", "shield")


def is_arm(name):
    """a weapon or shield group; LORDAERONSHIELD and the like too: one shield per kingdom, the others are see-through"""
    return name.lower().startswith(ARMS) or "shield" in name.lower()


def step(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def weld(P):
    return np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].ravel()


def components(T, n):
    up = list(range(n))

    def root(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for a, b, c in T:
        up[root(b)] = root(a)
        up[root(c)] = root(a)
    return np.array([root(i) for i in range(n)])


def soft_normals(P, T, at):
    """area-weighted normal per welded point"""
    F = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    G = np.zeros((at.max() + 1, 3))
    for k in range(3):
        np.add.at(G, at[T[:, k]], F)
    return G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-12)


def labels(m):
    low = [b.lower() for b in m.bones]
    W = np.array(m.weights, "f8").reshape(-1, 2)
    raw = np.frombuffer(m.bone_ids, "u1").reshape(-1, 4).copy()
    one = np.where((W[:, 0] >= W[:, 1]) | (raw[:, 1] == 255), raw[:, 2], raw[:, 1])
    return low, W, raw, np.array(low + ["none"])[np.minimum(one, len(low))]


def diffuse(v, E, n, rounds):
    """average over mesh neighbours"""
    deg = np.maximum(np.bincount(E.ravel(), minlength=n), 1)
    for _ in range(rounds):
        s = np.zeros(n)
        np.add.at(s, E[:, 0], v[E[:, 1]])
        np.add.at(s, E[:, 1], v[E[:, 0]])
        v = .5 * v + .5 * s / deg
    return v


def middle(P):
    return (P.min(0) + P.max(0)) / 2


def fit(m, names, pivots, **o):
    """o: knee_y, ankle_y, elbow_x, wrist_x = the model's own joint (metres) when the search gets it wrong;
    arms=False / legs=False leaves those where they are; upper=False keeps everything above the belt as it was;
    chest=False fits the arms but keeps a broad back or hump from being pulled along by them; cloth=<0..1> how much skirts follow the thighs;
    keep=<group name> a part that was bound well stays as it was, only off the stomach bone and onto the pelvis like the belt"""
    R = dict(zip([n.lower().replace("bone_", "") for n in names], np.asarray(pivots, "f8")))
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    n = len(P)
    low, W, raw, main = labels(m)
    W0, raw0 = W.copy(), raw.copy()
    bone = {b.replace("bone_", ""): i for i, b in enumerate(low)}
    body = [g for g in m.groups if not is_arm(g.name)]
    arms = [g for g in m.groups if is_arm(g.name)]
    T = np.concatenate([np.array(g.indices, int).reshape(-1, 3) for g in body])
    used = np.zeros(n, bool)
    used[T.ravel()] = True
    H = np.ptp(P[used, 1])
    f = abs(R["rlowerleg"][1]) / .649                          # every width below was set on the ogre rig
    at = weld(P)
    nw = at.max() + 1
    Tw = at[T]
    E = np.unique(np.sort(np.concatenate([Tw[:, [0, 1]], Tw[:, [1, 2]], Tw[:, [2, 0]]]), 1), axis=0)
    E = E[E[:, 0] != E[:, 1]]
    comp = components(Tw, nw)[at]

    has = lambda *k: used & np.any([np.char.find(main, b) >= 0 for b in k], 0)
    held = used & has("weapon", "shield")                      # pieces of the body group that hang on a weapon bone
    for c in np.unique(comp[used & has("hand")]):              # ... or a loose one that only the hand carries: a hammer
        k = used & (comp == c)
        if np.ptp(P[k], axis=0).max() > .22 * H and has("hand", "weapon")[k].all():
            held |= k
    limp = np.zeros(n, bool)                                   # ... or hangs on some other arm bone, well off the arm
    for c in np.unique(comp[used & has("arm", "elbow")]) if o.get("upper", True) else ():
        k = used & (comp == c)
        off = np.hypot(P[k, 1] - R["rhand"][1], P[k, 2] - R["rhand"][2])
        if has("arm", "elbow", "hand")[k].all() and (off.mean() > .35 * H or np.ptp(P[k, 2]) > .3 * H):
            limp |= k
    held |= limp
    arm_, leg_, head_ = has("arm", "elbow", "hand") & ~held, has("thigh", "leg", "foot"), has("head", "jaw", "eyebrow")
    tor_ = used & ~arm_ & ~leg_ & ~head_ & ~held
    x, y, z = P.T
    s = np.abs(x)
    side = np.where(x >= 0, "r", "l")                          # a limb's own side, also where it crosses the middle
    for sd in "rl":
        side[np.any([main == f"bone_{sd}{b}" for b in ("thigh", "lowerleg", "foot", "upperarm", "elbow", "hand")], 0)] = sd

    def seam(a, b):
        """middle of the ring where bone a meets bone b, or None"""
        wa, wb = np.zeros(nw, bool), np.zeros(nw, bool)
        wa[at[used & (main == "bone_" + a)]] = True
        wb[at[used & (main == "bone_" + b)]] = True
        e = E[(wa[E[:, 0]] & wb[E[:, 1]]) | (wb[E[:, 0]] & wa[E[:, 1]])]
        if len(e) < 5:
            return None
        Pw = np.zeros((nw, 3))
        Pw[at] = P
        return middle((Pw[e[:, 0]] + Pw[e[:, 1]]) / 2)

    def slice_mid(sel, axis, v, width):
        for w in (width, 2 * width, 4 * width):
            k = sel & (np.abs(P[:, axis] - v) < w)
            if len(np.unique(at[k])) >= 6:
                return middle(P[k])
        return None

    sole = {sd: P[used & (side == sd) & has("foot"), 1].min() if (used & (side == sd) & has("foot")).any()
            else P[used, 1].min() for sd in "rl"}
    D, log = {}, {}
    if o.get("upper") is False:
        o["arms"] = False
        w0 = np.zeros((n, len(low)))
        for c, col in ((0, 2), (1, 1)):
            k = raw[:, col] < len(low)
            w0[np.where(k)[0], raw[k, col]] += W[k, c]
    for sd, sg in (("r", 1), ("l", -1)):
        mine = side == sd
        # legs: up/down only as far as the shape allows (the rest is solved by where the weights change)
        kn, an, hp = R[sd + "lowerleg"], R[sd + "foot"].copy(), R[sd + "thigh"]
        an[1] = max(an[1], sole[sd] + .06 * H)                 # legs shorter than the rig's: the foot must not be squashed
        j = seam(sd + "thigh", sd + "lowerleg")
        ky = o.get("knee_y", j[1] if j is not None else kn[1])
        ky = np.clip(ky, kn[1] - .06 * H, kn[1] + .06 * H)
        mid = slice_mid((has(sd + "thigh") | has(sd + "lowerleg")) & mine, 1, ky, .03 * H)
        D[sd + "kn"] = np.zeros(3) if mid is None or o.get("legs") is False else kn - np.array([mid[0], ky, mid[2]])
        j2 = seam(sd + "lowerleg", sd + "foot")
        ay = o.get("ankle_y", j2[1] if j2 is not None else an[1])
        ay = np.clip(ay, an[1] - .025 * H, an[1] + .025 * H)
        mid2 = slice_mid((has(sd + "lowerleg") | has(sd + "foot")) & mine, 1, ay + .02 * H, .025 * H)
        D[sd + "an"] = np.zeros(3) if mid2 is None or o.get("legs") is False else an - np.array([mid2[0], ay, mid2[2]])
        if mid is not None and mid2 is not None:
            D[sd + "an"][2] = np.clip(D[sd + "an"][2], -.05 * H, .05 * H)
        D[sd + "ky"], D[sd + "ay"] = ky, ay
        for key, v in (("kn", ky), ("an", ay)):                # thick legs may come closer, not run into each other
            k = leg_ & mine & (np.abs(y - v) < .04 * H)
            gap = np.percentile(sg * x[k], 4) - .012 * H if k.any() else 0
            d = sg * D[sd + key][0]                            # (a sideways offset hardly shows: knees swing forward)
            D[sd + key][0] = sg * (d if d > 0 else max(.35 * d, -max(gap, 0)))
        # arms: along the arm all the way, hands have to meet the weapon
        sh, el, ha = R[sd + "upperarm"], R[sd + "elbow"], R[sd + "hand"]
        a = arm_ & mine
        j, j2 = seam(sd + "upperarm", sd + "elbow"), seam(sd + "elbow", sd + "hand")
        ex = sg * o["elbow_x"] if "elbow_x" in o else j[0] if j is not None else el[0]
        hx = sg * o["wrist_x"] if "wrist_x" in o else j2[0] if j2 is not None else ha[0]
        for key, p, v in (("el", el, ex), ("wr", ha, hx), ("sh", sh, sh[0])):
            c = slice_mid(a, 0, v, .03 * H)
            d = np.zeros(3) if c is None or o.get("arms") is False else p - np.array([v, c[1], c[2]])
            D[sd + key] = np.clip(d, -.13 * H, .13 * H)
        D[sd + "sh"] = np.clip(D[sd + "sh"], -.04 * H, .04 * H)
        D[sd + "sh"][0] = .4 * D[sd + "el"][0]
        if o.get("arms") is False:
            D[sd + "sh"] = np.zeros(3)
        D[sd + "ex"], D[sd + "hx"] = abs(ex), abs(hx)
        log[sd] = {k: (100 * D[sd + k]).round().astype(int).tolist() for k in ("kn", "an", "sh", "el", "wr")}

    def along(v, knots, vals):
        order = np.argsort(knots)
        return np.stack([np.interp(v, np.array(knots)[order], np.array(vals)[order][:, i]) for i in range(3)], 1)

    shx = abs(R["rupperarm"][0])
    move_arm, move_leg = np.zeros((n, 3)), np.zeros((n, 3))
    for sd in "rl":
        k = side == sd
        move_arm[k] = along(s[k], [.9 * shx, D[sd + "ex"], D[sd + "hx"]], [D[sd + "sh"], D[sd + "el"], D[sd + "wr"]])
        flat = D[sd + "an"] * (1, 0, 1)
        move_leg[k] = along(y[k], [-.02 * H, D[sd + "ky"], D[sd + "ay"], min(sole[sd], D[sd + "ay"] - .01)],
                            [np.zeros(3), D[sd + "kn"], D[sd + "an"], flat])
    shin_ = has("lowerleg", "foot")
    sw = np.zeros(nw)
    sw[at[shin_]] = 1
    shin_near = shin_ | (diffuse(sw, E, nw, 3)[at] > .02)
    inner = np.where(shin_near, 1, np.clip(s / (.06 * f), 0, 1))[:, None]
    up = step(y, R["torso"][1] * .8, R["rupperarm"][1])        # only the top of the chest goes with the shoulders
    a = np.where(arm_, step(s, .62 * shx, .95 * shx), np.where(tor_, step(s, .62 * shx, 1.1 * shx) * up, 0))[:, None]
    Q = P + move_arm * a + move_leg * inner * leg_[:, None]
    low_tor = tor_ & (y < -.02 * H)                            # trousers and skirts that hung on the chest bone
    Q[low_tor] += (move_leg * inner)[low_tor] * step(-y[low_tor], .02 * H, .12 * H)[:, None] * step(s[low_tor], .04 * f, .2 * f)[:, None]
    # what is held moves with the fist
    for g in arms + [None]:
        v = np.unique(np.array(g.indices, int)) if g is not None else np.where(held)[0]
        if len(v):
            for sd in "rl":
                k = v[np.char.find(main[v], "shield") >= 0] if sd == "l" else v[np.char.find(main[v], "shield") < 0]
                if g is not None and sd == "r":                # a left-hand weapon: bone names say which side it is on
                    left = bool(len(k)) and (np.char.find(main[k], 'lhand') >= 0).mean() > .5 or bool(len(k)) and P[k, 0].mean() < -.3 * H
                    Q[k] = P[k] + D[("l" if left else "r") + "wr"]
                else:
                    Q[k] = P[k] + D[sd + "wr"]

    # one welded point moves as one
    for i in range(3):
        c = np.bincount(at[used], minlength=nw)
        mean = np.bincount(at[used], Q[used, i], minlength=nw) / np.maximum(c, 1)
        Q[used, i] = mean[at[used]]

    for sd in "rl":
        k = limp & (side == sd)
        raw[k, 2], raw[k, 1], W[k] = bone[sd + "hand"], 255, (1, 0)

    # weights
    x, y, z = Q.T
    s = np.abs(x)
    w = np.zeros((n, len(low)))

    def add(sel, name, v):
        for sd in "rl" if "?" in name else " ":
            c = sel & (side == sd) if sd != " " else sel
            w[c, bone[name.replace("?", sd)]] += np.broadcast_to(v, n)[c]

    per = lambda key, i: np.where(side == "r", R["r" + key][i], R["l" + key][i])
    ab, to = R["abs"][1], R["torso"][1]
    up1, up2 = step(y, .07 * ab, 1.15 * ab), step(y, 1.15 * ab, 1.10 * to)
    arm = step(s, .80 * shx, 1.35 * shx)
    if o.get("chest") is False:                                # only the few rings next to the arms give way
        aw = np.zeros(nw)
        aw[at[arm_]] = 1
        arm = np.where(tor_, np.minimum(arm, diffuse(aw, E, nw, 2)[at]), arm)
    hip = np.where(leg_, np.maximum(1 - step(y, -.46 * f, -.16 * f), .5) * np.where(shin_near, 1, step(s, 0, .07 * f)),
                   (1 - step(y, -.40 * f, -.05 * f)) * step(s, .05 * f, .20 * f) * o.get("cloth", .6))
    add(tor_, "pelvis", (1 - up1) * (1 - hip))
    add(tor_, "?thigh", (1 - up1) * hip)
    add(tor_, "abs", up1 * (1 - up2))
    add(tor_, "torso", up1 * up2 * (1 - arm))
    add(tor_, "?upperarm", up1 * up2 * arm)
    ex, hx = np.abs(per("elbow", 0)), np.abs(per("hand", 0))
    el, wr = step(s, ex - .11 * f, ex + .11 * f), step(s, hx - .06 * f, hx + .06 * f)
    add(arm_, "torso", 1 - arm)
    add(arm_, "?upperarm", arm * (1 - el))
    add(arm_, "?elbow", arm * el * (1 - wr))
    add(arm_, "?hand", arm * wr)
    ky, ay = per("lowerleg", 1), np.maximum(per("foot", 1), np.where(side == "r", sole["r"], sole["l"]) + .06 * H)
    # a skirt or apron that never followed the shins still does not: shins are bound within reach of the leg's axis
    axis = np.zeros(n)
    for sd in "rl":
        k = side == sd
        kn, an, hp = R[sd + "lowerleg"], R[sd + "foot"], R[sd + "thigh"]
        c = along(y[k], [hp[1], kn[1], an[1]], [hp, kn, an])
        axis[k] = np.hypot(x[k] - c[:, 0], z[k] - c[:, 2])
    near = shin_near | (axis < 1.15 * (np.percentile(axis[shin_], 60) if shin_.any() else .1))
    kn = np.where(near, 1 - step(y, ky - .11 * f, ky + .10 * f), 0)
    an = np.where(near, 1 - step(y, ay - .05 * f, ay + .06 * f), 0)
    add(leg_, "pelvis", 1 - hip)
    add(leg_, "?thigh", hip * (1 - kn))
    add(leg_, "?lowerleg", hip * kn * (1 - an))
    add(leg_, "?foot", hip * kn * an)
    add(head_, "head", 1)
    # the neck: a soft ring where the head meets the rest, wherever the head hangs
    edge = np.median(np.linalg.norm(Q[T[:, 1]] - Q[T[:, 0]], axis=1))
    rounds = int(np.clip(round((.035 * H / max(edge, 1e-4)) ** 2), 2, 40))
    hw = np.zeros(nw)
    hw[at[head_]] = 1
    hw = diffuse(hw, E, nw, rounds)[at]
    k = used & ~held & (hw > .02) & (hw < .98)
    other = w.copy()
    other[:, bone["head"]] = 0
    none = other.sum(1) < 1e-6
    other[none, bone["torso"]] = 1
    other /= np.maximum(other.sum(1, keepdims=True), 1e-9)
    w[k] = other[k] * (1 - hw[k, None])
    w[k, bone["head"]] = hw[k]

    if o.get("upper") is False:
        k = used & ~leg_ & ((y > .07 * ab) | arm_ | head_)
        t = (up1 * tor_ + (arm_ | head_))[k, None]
        w[k] = w0[k] * t + w[k] * (1 - t)

    # loose small pieces (pauldrons, pouches, knee guards) keep their shape: one blend for the whole piece
    size = defaultdict(list)
    for i in np.where(used & ~held)[0]:
        size[comp[i]].append(i)
    big = max(len(v) for v in size.values())
    for v in size.values():
        v = np.array(v)
        if o.get("upper") is False and not leg_[v].any():
            continue
        if len(v) < .25 * big and np.ptp(Q[v], axis=0).max() < o.get("rigid", .24) * H:
            w[v] = w[v].mean(0)
            Q[v] = P[v] + (Q[v] - P[v]).mean(0)                # and is moved as one

    c = used & ~held & (w.sum(1) > 0)
    order = np.argsort(-w, 1)[:, :2]
    v = np.take_along_axis(w, order, 1)
    v /= np.maximum(v.sum(1, keepdims=True), 1e-9)
    one = v[:, 1] < .03
    v[one] = (1, 0)
    raw[c, 2], raw[c, 1], W[c] = order[c, 0], np.where(one, 255, order[:, 1])[c], v[c]

    if "keep" in o:
        k = np.unique(np.concatenate([np.array(g.indices, int) for g in body if g.name.lower() == o["keep"]]))
        raw0[:, 1:3][raw0[:, 1:3] == bone["abs"]] = bone["pelvis"]
        Q[k], W[k], raw[k] = P[k] * (1, 1, 1.07), W0[k], raw0[k]   # a finger off the hips, which now bend under it

    N = N + (soft_normals(Q, T, at) - soft_normals(P, T, at))[at] * used[:, None]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    m.positions, m.normals = array("f", Q.ravel().tolist()), array("f", N.ravel().tolist())
    m.weights, m.bone_ids = array("f", W.ravel().tolist()), raw.tobytes()
    return log


LEGS = [("rightarm", "rightforearm", "righthand", "rightfingerbase"), ("leftarm", "leftforearm", "lefthand", "leftfingerbase"),
        ("rightupleg", "rightleg", "rightfoot", "righttoebase"), ("leftupleg", "leftleg", "leftfoot", "lefttoebase")]


def fit_mount(m, names, pivots, **o):
    """the same for a beast on a horse rig. Its bone NUMBERS count in the rig's list (several meshes carry a human's
    bone names by mistake). Legs are only shifted forwards/backwards onto the joints; where they bend comes from height."""
    nm = [n.lower().replace("bone_", "") for n in names]
    B = np.asarray(pivots, "f8")
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    W = np.array(m.weights, "f8").reshape(-1, 2)
    raw = np.frombuffer(m.bone_ids, "u1").reshape(-1, 4).copy()
    n = len(P)
    main = raw[:, 2].astype(int)
    body = [g for g in m.groups if not is_arm(g.name)]
    T = np.concatenate([np.array(g.indices, int).reshape(-1, 3) for g in body])
    used = np.zeros(n, bool)
    used[T.ravel()] = True
    H = np.ptp(P[used, 1])
    at = weld(P)
    nw = at.max() + 1
    Tw = at[T]
    E = np.unique(np.sort(np.concatenate([Tw[:, [0, 1]], Tw[:, [1, 2]], Tw[:, [2, 0]]]), 1), axis=0)
    E = E[E[:, 0] != E[:, 1]]
    w = np.zeros((n, max(len(nm), main.max() + 1)))
    w[np.arange(n), main] = 1
    Q, y, log = P.copy(), P[:, 1], {}
    for leg in LEGS:
        ids = [nm.index(b) for b in leg]
        own = used & np.isin(main, ids)
        if own.sum() < 20:
            continue
        piv = B[ids]
        sole = P[own, 1].min()
        ky = piv[1:, 1].copy()                                 # the three joints, the lowest one kept above the sole
        ky[2] = max(ky[2], sole + .05 * H)
        ky[1] = max(ky[1], ky[2] + .06 * H)
        dz = []
        for v, p in zip(ky, piv[1:]):
            k = own & (np.abs(y - v) < .05 * H)
            dz.append(np.clip(p[2] - middle(P[k])[2], -.07 * H, .07 * H) if k.any() else 0.)
        top = P[own, 1].max()
        knots = [sole, *ky[::-1], max(top, ky[0] + .02)]
        soft = np.zeros(nw)
        soft[at[own]] = 1
        soft = np.where(own, np.maximum(diffuse(soft, E, nw, 3)[at], .5), diffuse(soft, E, nw, 3)[at])
        soft[y < ky[0]] = own[y < ky[0]]                       # a soft ring at the top only, never across to another leg
        Q[:, 2] += np.interp(y, knots, [dz[2], *dz[::-1], 0]) * soft
        h = o.get("soft", .05) * H
        a = [1 - step(y, v - h, v + h) for v in (ky[0], ky[1])] + [1 - step(y, ky[2] - .6 * h, ky[2] + .6 * h)]
        parts = [1 - a[0], a[0] * (1 - a[1]), a[0] * a[1] * (1 - a[2]), a[0] * a[1] * a[2]]
        k = used & (soft > .02)
        rest = w[k].copy()
        rest[:, ids] = 0
        none = rest.sum(1) < 1e-6                              # where the leg meets the trunk
        rest[none, nm.index("spine1" if "arm" in leg[0] else nm[0])] = 1
        rest /= rest.sum(1, keepdims=True)
        w[k] = rest * (1 - soft[k, None])
        for i, v in zip(ids, parts):
            w[k, i] += v[k] * soft[k]
        log[leg[0]] = (100 * np.array(dz)).round().astype(int).tolist()
    for i in range(3):                                         # one welded point moves as one
        c = np.bincount(at[used], minlength=nw)
        Q[used, i] = (np.bincount(at[used], Q[used, i], minlength=nw) / np.maximum(c, 1))[at[used]]
    order = np.argsort(-w, 1)[:, :2]
    v = np.take_along_axis(w, order, 1)
    v /= np.maximum(v.sum(1, keepdims=True), 1e-9)
    one = v[:, 1] < .03
    v[one] = (1, 0)
    raw[used, 2], raw[used, 1], W[used] = order[used, 0], np.where(one, 255, order[:, 1])[used], v[used]
    N = N + (soft_normals(Q, T, at) - soft_normals(P, T, at))[at] * used[:, None]
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    m.positions, m.normals = array("f", Q.ravel().tolist()), array("f", N.ravel().tolist())
    m.weights, m.bone_ids = array("f", W.ravel().tolist()), raw.tobytes()
    return log
