"""Build the Tanarukk orc models out of the Warcraft orcs of UnitLibrary/WTW (user 2026-12-13).

    <toolkit>/runtime/python.exe tanarukk_orcs/models.py [--out DIR]     (default DIR = _stage_tanarukk)

Four bodies = the armour levels of one militia line (orc_spearmens, orc_spearmensu, orc_warriors_new, korkron), each in four
kits: great axe (orc_warriors_new), axe + shield (korkron axe), spear + shield (orc_spearmens), javelins + hand axe
(orc_spearthrowers). Shields = the ones the spearmen carry on their backs, moved onto the left forearm;
the korkron level has the Korkron general's big shield.
Plus korkron_general (officer), orc_shamans (general), blackrock_destroyers / _general (professionals), orc_peons (gun crews).

Bodies start from the original meshes with the sharpened sheets' UVs and are fitted to the man-sized rig: on the 1.1 rigs the
source used, these bodies stand 10-13 cm above the ground. Body art = the source's own sheet (main texture); all kit art
= one shared sheet (attachment texture, tan_arms.texture).
"""
import json
import sys
from array import array
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models")]
import wtw_fit  # noqa: E402
import wtw_polish as W  # noqa: E402
from unittransfer import mesh  # noqa: E402
from unittransfer import modeldb as mdb  # noqa: E402

K, texio = W.K, W.texio
STAGE = TOOLS / "_stage_tanarukk"
RIG = "Warhammer_Axe_Thrower"                  # a man-sized rig: same joints as SS6.3's MTW2_*
SHEET, PAD = (2048, 2048), 5
BODIES = ["orc_spearmens", "orc_spearmensu", "orc_warriors_new", "korkron"]
NOT_BODY = {"tgna", "axum", "trivalis", "fellex", "choppa", "speers", "bshi"}        # kit the source draws as "body"
SPEAR = (2.1, .75)                             # the spear is 4.1 m: the shaft behind its head (z > 2.1) is squeezed so that the head starts at .75
SHIELD_X, SHIELD_GAP = -.70, .012


def entries():
    t = W.DB.read_text(encoding=mdb.ENCODING)
    return {x.name.lower(): x for x in reversed(mdb.parse_text(t).entries)}


DBE = entries()


class Model:
    """a mesh as numpy arrays, fitted (P, main bone) and as the source had it (P0, main0: weapons are taken from there, the
    fitter moves their loose pieces one by one); groups = [type, mesh name, triangles, flag]"""

    def __init__(s, name):
        e = DBE[name]
        p = W.DATA / e.lods[0][0]
        m = mesh.read_mesh(W.src(p), layout=True)
        m.uvs = mesh.read_mesh(p).uvs                              # the sharpened sheet's layout
        s.P0, s.main0 = np.array(m.positions, "f8").reshape(-1, 3), wtw_fit.labels(m)[3]
        r = W.FIT["rigs"][RIG]
        wtw_fit.fit(m, r["names"], r["pivots"], chest=False)
        W.smooth(m)
        s.m, s.name = m, name
        s.tex = [e.main_textures[0].texture, e.main_textures[0].normal]
        s.P = np.array(m.positions, "f8").reshape(-1, 3)
        s.N = np.array(m.normals, "f8").reshape(-1, 3)
        s.uv = np.array(m.uvs, "f8").reshape(-1, 2)
        s.low, s.W, s.B, s.main = wtw_fit.labels(m)
        s.G = [[g.name, g.texture_group, np.array(g.indices, int).reshape(-1, 3), g.flag] for g in m.groups]
        for g in s.G:                                               # hidden variants of the source: painted see-through
            if len(g[2]) > 4:
                g[2] = g[2][s.opaque(g[2])]

    def opaque(s, T):
        """per triangle: does any of it show? (the game cuts away texels with low alpha)"""
        if not hasattr(s, "alpha"):
            s.alpha = np.asarray(texio.load(str(W.DATA / s.tex[0]))[0].convert("RGBA"))[..., 3]
        H, Wd = s.alpha.shape
        n = 8
        bary = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)]) / n
        q = np.einsum("bk,tkc->tbc", bary, s.uv[T]) % 1
        return (s.alpha[(q[..., 1] * H).astype(int) % H, (q[..., 0] * Wd).astype(int) % Wd] > 100).any(1)

    def group(s, *names):
        return np.concatenate([g[2] for g in s.G if g[1] in names])

    def body(s):
        """visible body groups. A type keeps an empty variant (some soldiers go without); types with nothing to show go"""
        img = np.asarray(texio.load(str(W.DATA / s.tex[0]))[0].convert("RGBA"))[..., 3]
        H, Wd = img.shape
        out = []
        for g in s.G:
            c = s.uv[g[2]].mean(1) % 1
            seen = (img[(c[:, 1] * H).astype(int) % H, (c[:, 0] * Wd).astype(int) % Wd] > 100).any()
            if g[0].lower() in NOT_BODY or wtw_fit.is_arm(g[0]) or (len(g[2]) > 4 and not seen):
                continue
            out.append(g)
        real = {g[0] for g in out if len(g[2]) > 4}
        return [g for g in out if g[0] in real]

    def palm(s, side, P=None):
        """middle of the hand; P = s.P0: the same hand before the fit"""
        P = s.P if P is None else P
        v = np.unique(np.concatenate([g[2] for g in s.body()]))
        v = v[s.main[v] == f"bone_{side}hand"]
        return (P[v].min(0) + P[v].max(0)) / 2

    def arm_top(s):
        """highest point of the left forearm's skin (the arm itself, not a pauldron) where a shield sits"""
        v = np.unique(np.concatenate([g[2] for g in s.body()]))
        v = v[np.isin(s.main[v], ["bone_lelbow", "bone_lhand"]) & (np.abs(s.P[v, 0] - SHIELD_X) < .14)]
        return np.percentile(s.P[v, 1], 98)


class Piece:
    """one weapon or shield: triangles of a source model, its art, and how it is hung"""

    def __init__(s, src, names, bone, side="r", keep=None):
        T = src.group(*names)
        if keep is not None:
            T = T[keep(src, T)]
        v, i = np.unique(T, return_inverse=True)
        s.T, s.P, s.N, s.uv = i.reshape(-1, 3), src.P0[v].copy(), src.N[v].copy(), src.uv[v].copy()
        s.tex, s.bone, s.side, s.name = src.tex, bone, side, names[0]
        s.from_palm = src.palm(side, src.P0)

    def to(s, body):
        """positions on another body"""
        if s.side == "shield":
            return s.P + (0, body.arm_top() + SHIELD_GAP, 0)
        return s.P + body.palm(s.side) - s.from_palm


def shield(src, name):
    """a shield off the back: face turned from backwards to outwards (T-pose: up), its top towards the fingers"""
    s = Piece(src, [name], "bone_lelbow", "l")
    c = (s.P.min(0) + s.P.max(0)) / 2
    q, n = s.P - c, s.N
    R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], "f8")         # up -> forwards, backwards -> up
    s.P, s.N = q @ R.T, n @ R.T
    back = np.percentile(s.P[:, 1], 5)
    s.P += (SHIELD_X, -back, 0)
    s.side, s.name = "shield", name
    return s


def shorten(p):
    z1, to = SPEAR
    p.P[:, 2] = np.interp(p.P[:, 2], [-.9, z1, z1 + 5], [-.9, to, to + 5])
    return p


def kit(src):
    k = src["korkron"]
    g = src["korkron_general"]
    right = lambda m, T: m.P0[T, 0].mean(1) > .3
    big = Piece(g, ["Axeandshield"], "bone_lelbow", "l", keep=lambda m, T: m.main0[T[:, 0]] == "bone_lelbow")
    big.P += (SHIELD_X - (big.P[:, 0].min() + big.P[:, 0].max()) / 2, -np.percentile(big.P[:, 1], 5), 0)
    big.side, big.name = "shield", "korkronshield"
    return {
        "great_axe": [Piece(src["orc_warriors_new"], [n], "bone_rhand") for n in ("axe1", "axe2")],
        "axe": [Piece(k, ["Axe1"], "bone_rhand", keep=right), Piece(g, ["Axeandshield"], "bone_rhand", keep=right)],
        "spear": [shorten(Piece(src["orc_spearmens"], [n], "bone_rhand")) for n in ("spears01", "spears02")],
        "javelin": [Piece(src["orc_spearthrowers"], [f"spears{i}"], "bone_rhand") for i in (1, 2, 3, 4)],
        "hatchet": [Piece(src["orc_spearthrowers"], [f"axes{i}"], "bone_rhand") for i in (1, 2, 3, 4, 5)],
        "shield": [shield(src["orc_spearmens"], "backshield2"), shield(src["orc_spearmens"], "backshield1")],
        "korkron_shield": [big],                     # the general's own shield (user 2026-12-13): the top armour level
    }


def islands(p):
    """per vertex: the UV island it is in"""
    at = wtw_fit.weld(np.c_[np.round(p.uv, 5), np.zeros(len(p.uv))])
    return wtw_fit.components(at[p.T], at.max() + 1)[at]


def pack(pieces, out):
    """one sheet with the art of every piece; their UVs move onto it (u + 1 = attachment half)"""
    art, boxes = {}, {}
    for p in pieces:
        t = p.tex[0].lower()
        if t not in art:
            art[t] = [texio.load(str(W.DATA / x))[0].convert("RGBA") for x in p.tex]
        size = np.array(art[t][0].size)
        p.isle = islands(p)
        for c in np.unique(p.isle):
            v = p.isle == c
            f = np.floor((p.uv[v].min(0) + p.uv[v].max(0)) / 2)
            p.uv[v] -= f
            q = p.uv[v] * size
            boxes.setdefault(t, []).append([*(q.min(0) - PAD), *(q.max(0) + PAD)])
    rects = [(t, tuple(int(x) for x in (np.floor(b[0]), np.floor(b[1]), np.ceil(b[2]), np.ceil(b[3])))) for t in boxes for b in W.merge(boxes[t])]
    got = W.best_fit([(b[2] - b[0], b[3] - b[1]) for _, b in rects], SHEET, 1.)
    assert got, "the kit does not fit the sheet"
    k, A, at = got
    sheets, hdrs = [], []
    for i in (0, 1):
        a = np.zeros((A[1], A[0], 4), np.uint8)
        a[:] = (90, 80, 70, 255) if i == 0 else (128, 128, 255, 255)
        for (t, b), (x, y) in zip(rects, at):
            im = np.asarray(art[t][i].resize(art[t][0].size, Image.LANCZOS))
            H, Wd = im.shape[:2]
            a[y:y + b[3] - b[1], x:x + b[2] - b[0]] = im[np.arange(b[1], b[3])[:, None] % H, np.arange(b[0], b[2])[None] % Wd]
        sheets.append(K.resize(Image.fromarray(a), SHEET if i == 0 else (SHEET[0] // 2, SHEET[1] // 2)))
    for p in pieces:
        t = p.tex[0].lower()
        q = p.uv * art[t][0].size
        new = np.full_like(q, np.nan)
        for c in np.unique(p.isle):
            v = p.isle == c
            for (t2, b), (x, y) in zip(rects, at):
                if t2 == t and (q[v] >= (b[0], b[1])).all() and (q[v] <= (b[2], b[3])).all():
                    new[v] = (q[v] - b[:2] + (x, y)) / A
                    break
        assert np.isfinite(new).all(), p.name
        p.uv = new + (1, 0)
    hdr = texio.load(str(W.DATA / pieces[0].tex[0]))[1], texio.load(str(W.DATA / pieces[0].tex[1]))[1]
    K.save_texture(out / "tan_arms.texture", sheets[0], hdr[0])
    K.save_texture(out / "tan_arms_n.texture", sheets[1], hdr[1])
    print(f"kit sheet: {len(rects)} patches at scale {k:.2f}")


def put_together(b, arms, path, extra=()):
    """body b + [(group type, piece)] -> mesh file. Arms positions are b's unless the piece brings its own"""
    low = b.low
    keep = list(b.body()) + list(extra)
    used = np.unique(np.concatenate([g[2] for g in keep]))
    new = np.full(len(b.P), -1)
    new[used] = np.arange(len(used))
    uv = b.uv[used].copy()
    for g in keep:                                                 # body art on the main half, whole islands
        t = new[g[2]]
        f = np.floor(uv[t][:, :, 0].mean(1) + 1e-9)
        if len(g[2]) > 4:
            for v in np.unique(f):
                uv[np.unique(t[f == v]), 0] -= v if v else 0
    P, N, Wt, B, U = [b.P[used]], [b.N[used]], [b.W[used]], [b.B[used]], [uv]
    G = [(g[0], g[1], new[g[2]], g[3]) for g in keep]
    n = len(used)
    for typ, p in arms:
        q = p.to(b)
        raw = np.zeros((len(q), 4), "u1")
        raw[:, 2], raw[:, 1] = low.index(p.bone), 255
        raw[:, 0], raw[:, 3] = b.B[used][0, 0], b.B[used][0, 3]
        P.append(q), N.append(p.N), Wt.append(np.tile((1., 0.), (len(q), 1))), B.append(raw), U.append(p.uv)
        G.append((typ, p.name, p.T + n, 0))
        n += len(q)
    assert n < 65536, n
    m = b.m
    P, N, Wt, B, U = (np.concatenate(x) for x in (P, N, Wt, B, U))
    assert np.isfinite(P).all() and U[:len(used), 0].min() > -.02 and U[:len(used), 0].max() < 1.02, (U[:len(used), 0].min(), U[:len(used), 0].max())
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    m.positions, m.normals, m.uvs = (array("f", x.ravel().tolist()) for x in (P, N, U))
    m.weights, m.bone_ids = array("f", Wt.ravel().tolist()), B.tobytes()
    m.groups = [mesh.MeshGroup(name=t, texture_group=k, indices=array("H", T.ravel().tolist()), flag=f) for t, k, T, f in G]
    mesh.write_mesh(m, path)
    r = mesh.read_mesh(path)
    assert len(r.positions) == 3 * n and [g.name for g in r.groups] == [g[0] for g in G]
    return n, sum(len(g[2]) for g in G)


KITS = {                      # kit: [(group type, pieces)]
    "great_axe": [("primaryactive0", "great_axe")],
    "axe": [("primaryactive0", "axe"), ("shield0", "shield")],
    "spear": [("primaryactive0", "spear"), ("shield0", "shield")],
    "javelin": [("primaryactive0", "javelin"), ("secondaryactive0", "hatchet")],
}


SINGLES = {                   # new name: source (kit stays as the source has it, on the body's own sheet)
    "tan_officer": "korkron_general",
    "tan_general": "orc_shamans",
    "tan_blackrock_0": "blackrock_destroyers",
    "tan_blackrock_1": "blackrock_general",
    "tan_peon": "orc_peons",
}


def single(src, path):
    b = Model(src)
    b.G = [g for g in b.G if g[1] != "Axe1backshield"]             # the officer always has his shield on the arm
    for g in (g for g in b.G if g[0].lower() in NOT_BODY):         # weapons go with the palm, spare ones stay put
        v = np.unique(g[2])
        for sd in "rl":
            k = v[np.isin(b.main0[v], [f"bone_{sd}hand", f"bone_{sd}elbow"])]
            b.P[k] = b.P0[k] + b.palm(sd) - b.palm(sd, b.P0)
        k = v[~np.isin(b.main0[v], ["bone_rhand", "bone_relbow", "bone_lhand", "bone_lelbow"])]
        b.P[k] = b.P0[k]
        hip = k[b.P0[k, 1] < .5] if g[1] == "Axeandshield" else k[:0]
        for i, bone in ((k, "bone_torso"), (hip, "bone_pelvis")):
            b.B[i, 2], b.B[i, 1], b.W[i] = b.low.index(bone), 255, (1, 0)
    m = b.m
    keep = [g for g in b.G if len(g[2]) > 4 or any(len(h[2]) > 4 for h in b.G if h[0] == g[0])]
    m.positions, m.weights, m.bone_ids = array("f", b.P.ravel().tolist()), array("f", b.W.ravel().tolist()), b.B.tobytes()
    m.groups = [mesh.MeshGroup(name=g[0], texture_group=g[1], indices=array("H", g[2].ravel().tolist()), flag=g[3]) for g in keep]
    mesh.write_mesh(m, path)
    return len(b.P), sum(len(g[2]) for g in keep)


def build(out=STAGE):
    out = Path(out)
    out.mkdir(exist_ok=True)
    src = {n: Model(n) for n in BODIES + ["korkron_general", "orc_spearthrowers"]}
    P = kit(src)
    pack([p for v in P.values() for p in v], out)
    made = {}
    for i, n in enumerate(BODIES):
        for k, parts in KITS.items():
            name = f"tan_militia_{k}_{i}"
            b = Model(n)
            arms = [(t, p) for t, ps in parts for p in P["korkron_shield" if ps == "shield" and n == "korkron" else ps]]
            made[name] = dict(src=n, kit=k, verts=put_together(b, arms, out / f"{name}.mesh"))
            print(name, made[name]["verts"])
    for name, n in SINGLES.items():
        made[name] = dict(src=n, kit=None, verts=single(n, out / f"{name}.mesh"))
        print(name, made[name]["verts"])
    (out / "made.json").write_text(json.dumps(made, indent=1))
    return made


if __name__ == "__main__":
    build(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else STAGE)
