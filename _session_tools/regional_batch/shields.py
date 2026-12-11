"""Regional batch shields (user 2026-11-28): shieldless generic-look units get a shield from a donor model of the same
source mod (on the BACK = decoration, stats unchanged; HELD on the arm for lancers = counts), and every shield gets the
nation's flag painted on. Playbook: .claude/skills/editing-unit-models (never add groups; texture rule u < 0.5 body).
How: the donor's shield triangles (one shield variant per target body variant, rotating) are appended - vertices copied
with their own bone weights, so the shield sits where the donor wore it - to every 'body' variant group of the target.
Their art is packed 1:1 (or smaller) into free texels of a COPY of the target's attachment sheet (u = 0.5 + x / 2W),
then the flag is laid over each packed island, keeping the island's shading."""
import os, re, sys, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import modeldb as mdb
import texio
import guns_mesh
from build_gunmen import coverage, islands, paste_norm

SD = os.path.abspath(os.path.join(ST, "..", "data"))
FLAGS = os.path.join(ST, "unit_models", "flag_sources", "countries")
BS = chr(92)
PAD = 3


def _p(rel):
    return os.path.join(SD, rel.replace(BS, "/"))


def flag_image(nid):
    from regional_batch import rules
    key = {"aragon": "senyera"}.get(nid, f"{nid}_user")
    for d in (FLAGS, os.path.join(ST, "unit_models", "flag_sources", "officers")):
        p = os.path.join(d, key + ".png")
        if os.path.exists(p):
            return Image.open(p).convert("RGB")
    raise FileNotFoundError(key)


UPSCALE, MAX_SIDE = 2, 4096


def upscale(img):
    """2x a sheet before painting/packing (user 2026-11-29: the shields were 'VERY crunchy'; earlier shield rounds
    upscaled their sheets too) - UVs are normalised, so nothing else changes; sheets already past 2048 stay"""
    from build_officer_flags_lib import rs
    w, h = img.size
    if max(w, h) * UPSCALE > MAX_SIDE:
        return img
    return rs(img, (w * UPSCALE, h * UPSCALE))


def sheet_islands(rects):
    """[x0, y0, x1, y1, verts, half] triangle boxes -> [(merged island, half)]: boxes merge only within one sheet
    (half 0 = body, 1 = attachment); a vertex used on both sheets cannot get one UV -> ValueError (final review minor
    2026-11-29: islands() used to merge across sheets and give the whole island one sheet's UVs)"""
    out, seen = [], {}
    for half in (0, 1):
        for r in islands([x[:5] for x in rects if x[5] == half]):
            for v in r[4]:
                if seen.setdefault(v, half) != half:
                    raise ValueError(f"vertex {v} is used on both texture sheets")
            out.append((r, half))
    return out


def shield_groups(mesh, cat_re):
    return [g for g in mesh.groups if re.fullmatch(cat_re, g.cat, re.I) and len(g.tris) > 1]


def body_groups(mesh):
    """the torso variant groups every soldier draws one of: category 'body', else the category with the most
    triangles bound mainly to the spine/chest bones (4, 5) - 'armour', 'Hauberk2', 'Tunic'..."""
    gs = [g for g in mesh.groups if g.cat.lower() == "body" and len(g.tris) > 1]
    if gs:
        return gs
    B = np.asarray(mesh.bone_idx())
    tot, any_ = {}, {}
    for g in mesh.groups:
        if len(g.tris) <= 1 or re.search(r"shield|primary|secondary|weapon|head|helm|face|faccia|occhio|eye|hand|leg|scabbard",
                                         g.cat, re.I):
            continue
        vs = sorted({i for t in g.tris for i in t})
        any_[g.cat] = any_.get(g.cat, 0) + len(g.tris)
        if np.isin(B[vs, 2], (4, 5)).mean() >= 0.4:
            tot[g.cat] = tot.get(g.cat, 0) + len(g.tris)
    tot = tot or any_                                 # torso bound mostly elsewhere ('armour' on a lancer): the largest
    assert tot, [g.cat for g in mesh.groups]          # remaining group
    best = max(tot, key=tot.get)
    return [g for g in mesh.groups if g.cat == best and len(g.tris) > 1]


def paint(img, box, flag):
    """lay the flag over box (x0, y0, x1, y1) of img, keeping the box's shading (lightness / mean)"""
    x0, y0, x1, y1 = box
    reg = np.asarray(img.crop(box).convert("RGBA")).astype(np.float32)
    lum = reg[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32) / 255.0
    sh = np.clip(lum / max(1e-3, float(lum.mean())), 0.45, 1.5)[..., None]
    f = np.asarray(flag.resize((x1 - x0, y1 - y0))).astype(np.float32)
    reg[..., :3] = np.clip(f * sh, 0, 255)
    img.paste(Image.fromarray(reg.astype(np.uint8), "RGBA"), (x0, y0))


CHEST = 5            # upper back / chest bone of the human skeleton (bone 4 = lower spine, 6 = head, 0 = pelvis)


def _tex_up(tris, uv, pos, n):
    """the shield's artwork-up direction in 3D (shields are unwrapped upright: up = decreasing v), from per-triangle
    gradients of the faces looking along +-n (separate front/back islands agree); None when they don't agree"""
    P = np.asarray(pos, np.float64)
    acc, wsum = np.zeros(3), 0.0
    for t in tris:
        p = P[list(t)]
        e1, e2 = p[1] - p[0], p[2] - p[0]
        tn = np.cross(e1, e2)
        area = np.linalg.norm(tn)
        if area < 1e-12 or abs(np.dot(tn, n)) / area < 0.5:
            continue
        dv1, dv2 = uv[t[1]][1] - uv[t[0]][1], uv[t[2]][1] - uv[t[0]][1]
        G = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
        if abs(np.linalg.det(G)) < 1e-18:
            continue
        ab = np.linalg.solve(G, [dv1, dv2])
        g = -(ab[0] * e1 + ab[1] * e2)
        g -= np.dot(g, n) * n
        gl = np.linalg.norm(g)
        if gl > 1e-12:
            acc += area * g / gl
            wsum += area
    if wsum > 0 and np.linalg.norm(acc) / wsum > 0.6:
        return acc / np.linalg.norm(acc)
    return None


def _bulge_sign(Q, n):
    """+1 when the shield's centre stands out along +n (a domed face), -1 along -n, 0 when flat"""
    c = Q.mean(0)
    d = (Q - c) @ n
    r = np.linalg.norm((Q - c) - np.outer(d, n), axis=1)
    if d.std() < 1e-6 or r.std() < 1e-6:
        return 0
    k = -np.corrcoef(d, r)[0, 1]
    return 0 if abs(k) < 0.2 else (1 if k > 0 else -1)


def _back_pose(tm, sm, need, tris=None, suv=None):
    """re-seat donor shield vertices flat on the target's back (T-pose: y up, back = -z) by a pure ROTATION (a mirror
    would flip the triangle winding and the game culls back faces): the shield's longest axis -> y (artwork top up),
    its thinnest -> z with the domed face outward (-z); top at the shoulders, just behind the torso. Bone/weight
    bytes = a full-weight chest vertex of the target; normal/tangent/binormal bytes = the target's own upper-back
    vertex (lit like the cloth behind it)."""
    TP, SP = tm.positions(), sm.positions()
    TB = np.asarray(tm.bone_idx())
    W = np.frombuffer(tm.array(1), "<f4").reshape(-1, 2)
    used = sorted({i for g in tm.groups for t in g.tris for i in t})
    chest = [i for i in used if TB[i, 2] == CHEST and W[i, 0] > 0.99]
    torso = [i for i in chest if 0.25 < TP[i, 1] < 0.65 and abs(TP[i, 0]) < 0.2] or chest
    back_v = min(torso, key=lambda i: TP[i, 2])
    S = SP[need].astype(np.float64)
    c = S.mean(0)
    _, _, vt = np.linalg.svd(S - c, full_matrices=False)          # rows: longest, middle, thinnest axis
    ey, ex, ez = vt[0].copy(), vt[1].copy(), vt[2].copy()
    if tris is not None and suv is not None:
        up = _tex_up(tris, suv, SP, ez)
        if up is not None and np.dot(up, ey) < 0:
            ey = -ey
    if _bulge_sign(S, ez) > 0:                                     # outward (bulging) face must end up at -z
        ez = -ez
    if np.dot(np.cross(ex, ey), ez) < 0:                           # right-handed basis = rotation, no mirror
        ex = -ex
    M = np.stack([ex, ey, ez])                                     # rows: new x, y, z
    out = (S - c) @ M.T
    top_y = 0.72
    out[:, 1] += top_y - out[:, 1].max()
    out[:, 2] += (TP[back_v, 2] - 0.03) - out[:, 2].max()
    out[:, 0] -= out[:, 0].mean()
    fixed = {k: tm.vertex_bytes(back_v)[k] for k in (3, 4, 5, 6)}
    fixed[1] = tm.vertex_bytes(back_v)[1]
    return {v: out[k].astype("<f4").tobytes() for k, v in enumerate(need)}, fixed


def back_gap(P, body, shield):
    """how far a back shield stands off the body: torso surface behind it (10th percentile of the body vertices inside
    the shield's footprint, back side) minus the shield's 90th-percentile depth; > 0 = a gap, < 0 = overlapping"""
    P = np.asarray(P, np.float64)
    S = P[shield]
    x0, x1 = np.percentile(S[:, 0], [15, 85])
    y0, y1 = np.percentile(S[:, 1], [15, 85])
    Bd = P[body]
    m = (Bd[:, 0] > x0) & (Bd[:, 0] < x1) & (Bd[:, 1] > y0) & (Bd[:, 1] < y1) & (Bd[:, 2] < 0.05)
    if not m.any():
        return 0.0
    return float(np.percentile(Bd[m, 2], 10) - np.percentile(S[:, 2], 90))


def snug_own_back(tm, limit=0.02):
    """a model's OWN back-worn shield groups that stand off the body by more than 'limit' are moved in depth only, to
    touch (user 2026-11-29: Genoese Light Crossbows' pavise stood ~6 cm off). Vertices other groups also use are never
    moved. -> number of vertices moved (tm changed in place)"""
    P = tm.positions().astype(np.float64)
    B = np.asarray(tm.bone_idx())
    body = sorted({i for g in body_groups(tm) for t in g.tris for i in t})
    shields_ = all_shields(tm)
    mine = {tuple(t) for g in shields_ for t in g.tris}
    others = {i for g in tm.groups for t in g.tris if tuple(t) not in mine for i in t}
    moves = {}
    for g in shields_:
        vs = sorted({i for t in g.tris for i in t})
        if shield_hints(P, B, vs)[0] is None or set(vs) & others:
            continue
        gap = back_gap(P, body, vs)
        if gap > limit:
            for v in vs:
                moves[v] = gap
    if moves:
        rest = bytearray(tm.rest)
        a = tm.arr_offs[2] + 4
        for v, dz in moves.items():
            q = P[v].copy()
            q[2] += dz
            rest[a + 12 * v:a + 12 * v + 12] = q.astype("<f4").tobytes()
        tm.rest = bytes(rest)
    return len(moves)


def _back_seat(tm, sm, need):
    """the donor's own back-slung shield, moved only in depth (user 2026-11-29: 'very far from their shield' / 'a bit
    closer'): as snug on the target as on the donor, never standing off (gap <= 0). Bone/weight bytes = a full-weight
    chest vertex of the target; the donor's normals stay (its orientation is kept)."""
    TP, SP = tm.positions().astype(np.float64), sm.positions().astype(np.float64)
    TB = np.asarray(tm.bone_idx())
    W = np.frombuffer(tm.array(1), "<f4").reshape(-1, 2)
    used = sorted({i for g in tm.groups for t in g.tris for i in t})
    chest = [i for i in used if TB[i, 2] == CHEST and W[i, 0] > 0.99]
    torso = [i for i in chest if 0.25 < TP[i, 1] < 0.65 and abs(TP[i, 0]) < 0.2] or chest
    back_v = min(torso, key=lambda i: TP[i, 2])
    tbody = sorted({i for g in body_groups(tm) for t in g.tris for i in t})
    sbody = sorted({i for g in body_groups(sm) for t in g.tris for i in t})
    want = min(back_gap(SP, sbody, need), 0.0)
    now = back_gap(TP.tolist() + SP[need].tolist(), tbody, list(range(len(TP), len(TP) + len(need))))
    dz = now - want                                   # move toward the body (+z) by the excess gap
    posed = {}
    for v in need:
        q = SP[v].copy()
        q[2] += dz
        posed[v] = q.astype("<f4").tobytes()
    vb = tm.vertex_bytes(back_v)
    return posed, {1: vb[1], 3: vb[3]}


def paint_boxes(img, boxes, flag):
    """one shield face = one big island: the whole flag on it, the rest (rim, back) in the flag's main colour.
    A face cut into many slices (round shields): every slice in the main colour (a flag per slice = colour wheel)."""
    if not boxes:
        return
    area = lambda b: (b[2] - b[0]) * (b[3] - b[1])
    big = max(boxes, key=area)
    main = flag.resize((32, 32)).quantize(3)
    pal = main.getpalette()[:9]
    cnt = sorted(main.getcolors(), reverse=True)
    col = next((tuple(pal[3 * i:3 * i + 3]) for _, i in cnt if max(pal[3 * i:3 * i + 3]) - min(pal[3 * i:3 * i + 3]) > 40),
               tuple(pal[3 * cnt[0][1]:3 * cnt[0][1] + 3]))
    solid = Image.new("RGB", (8, 8), col)
    one_face = area(big) >= 0.5 * sum(area(b) for b in boxes)
    for b in boxes:
        paint(img, b, flag if (one_face and b == big) else solid)


def end_widths(a, b, f=0.15):
    """widths (spread along b) of the two ends of a shape, each = the last f of its length along a (by distance, so
    dense bosses and rims don't skew it) -> (width at +a end, width at -a end)"""
    L = np.ptp(a)
    return np.ptp(b[a >= a.max() - f * L]), np.ptp(b[a <= a.min() + f * L])


def shield_frame(tris, uv, pos, out=None, up=None):
    """(centre, up axis, viewer's-right axis, outward normal) of the shield made of 'tris'. Model space: soldiers face
    +z, the sword hand is at +x, y is up, so for a viewer looking at the face along -n the right-hand direction is
    n x up. n points OUTWARD: along the 'out' hint when given (back shields: -z), else to the side the face bulges
    (a domed shield's centre stands proud of its rim), else away from the body's axis.
    Up = model y for a back shield. A HELD shield lies flat along the arm in the rest pose, so its up comes from its
    own artwork (shields are unwrapped upright: texture-up = -v; per-triangle gradients, so separate front/back
    islands agree) when the outward triangles agree on it, else from model y, else from its longest axis."""
    vs = sorted({i for t in tris for i in t})
    P = np.asarray(pos, np.float64)
    Q = P[vs]
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    n = vt[2]
    if out is not None:
        s = np.dot(n, out)
    else:
        s = _bulge_sign(Q, n)
        if s == 0:
            s = np.dot(n, c - np.array([0.0, c[1], 0.0]))
    if s < 0:
        n = -n
    # up (user 2026-11-29: Albanian lancers' logo upside down, Papal lancers' sideways - the artwork/texture guess was
    # wrong on flipped or rotated atlas islands): a fixed direction per where the shield is worn - the 'up' hint
    # (shield_hints: ARM shields lie flat in the rest pose and every one whose top is certain points +z there; back and
    # hip shields hang upright = model y). A long shield keeps its long axis, turned to agree with the hint.
    want = np.asarray(up if up is not None else (0.0, 1.0, 0.0), np.float64)
    b1 = vt[0] - np.dot(vt[0], n) * n
    b1 /= np.linalg.norm(b1)
    b2 = np.cross(n, b1)
    a, b = (Q - c) @ b1, (Q - c) @ b2
    proj = want - np.dot(want, n) * n
    if np.ptp(a) > 1.25 * max(np.ptp(b), 1e-9) and abs(np.dot(b1, want)) > 0.3:
        a1 = b1 if np.dot(b1, want) > 0 else -b1
    elif np.linalg.norm(proj) > 0.3:
        a1 = proj / np.linalg.norm(proj)
    else:
        a1 = b1
    return c, a1, np.cross(n, a1), n


def shield_hints(P, B, vs):
    """(out, up) for a shield made of vertices vs: worn on the back -> out -z, up y; on the shield arm (bones 15/16)
    -> up +z (forward in the rest pose); anywhere else (a hip shield on the pelvis) -> up y"""
    c = P[vs].mean(0)
    if abs(c[0]) < 0.35 and c[2] < -0.05:
        return (0, 0, -1), (0, 1, 0)
    if np.isin(B[vs, 2], SHIELD_BONES).mean() >= 0.5:
        return None, (0, 0, 1)
    return None, (0, 1, 0)


def paint_projected(img, tris, uv, pos, flag, half, out=None, protect=None, up=None):
    """Lay the flag on the shield like a decal: every texel the shield's triangles cover finds its 3D point (barycentric),
    which is projected onto the shield's face (shield_frame: upright, as seen from outside) and takes the flag colour
    there, shaded by the texel's own lightness. Works whatever the UV layout (radial round shields, split pavises).
    The frame comes from ALL tris; only the triangles on sheet 'half' are painted. protect = HxW bool mask of texels
    other parts of the model use: the 1-texel bleed stays off them (final review minor 2026-11-29)."""
    W, H = img.size
    P = np.asarray(pos, np.float64)
    c, a1, a2, _ = shield_frame(tris, uv, P, out, up)
    vs = sorted({i for t in tris for i in t})
    L = np.zeros((len(P), 2))
    L[vs] = (P[vs] - c) @ np.stack([a1, a2], 1)
    lo, hi = L[vs].min(0), L[vs].max(0)
    F = np.asarray(flag.convert("RGB")).astype(np.float32)
    FH, FW = F.shape[:2]
    arr = np.asarray(img.convert("RGBA")).astype(np.float32)
    # shading = the old art's lightness, SMOOTHED: the dome / rim / bevel come through, its grain and old painted design
    # do not (user 2026-11-29: 'VERY crunchy')
    from PIL import ImageFilter
    lum8 = Image.fromarray(np.clip(arr[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32), 0, 255).astype(np.uint8))
    lum = np.asarray(lum8.filter(ImageFilter.GaussianBlur(max(1.5, W / 1024.0)))).astype(np.float32) / 255.0
    done = np.zeros((H, W), bool)
    for t in tris:
        t = list(t)
        if any((uv[i][0] >= 0.5) != bool(half) for i in t):
            continue
        q = np.array([[(2 * uv[i][0] - half) * W, uv[i][1] * H] for i in t])
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0:
            continue
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        px, py = xs.ravel() + 0.5, ys.ravel() + 0.5
        d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9:
            continue
        l1 = ((q[1, 1] - q[2, 1]) * (px - q[2, 0]) + (q[2, 0] - q[1, 0]) * (py - q[2, 1])) / d
        l2 = ((q[2, 1] - q[0, 1]) * (px - q[2, 0]) + (q[0, 0] - q[2, 0]) * (py - q[2, 1])) / d
        l3 = 1 - l1 - l2
        # inside, or at most 1 texel outside an edge (bleed for filtering; never into a neighbouring island):
        # distance to the edge opposite vertex k in texels = l_k * |d| / |edge k|
        e_len = [np.hypot(*(q[2] - q[1])), np.hypot(*(q[0] - q[2])), np.hypot(*(q[1] - q[0]))]
        ins = ((l1 * abs(d) / max(e_len[0], 1e-9) >= -1.0) & (l2 * abs(d) / max(e_len[1], 1e-9) >= -1.0)
               & (l3 * abs(d) / max(e_len[2], 1e-9) >= -1.0))
        if protect is not None:                       # the bleed never paints another island's texels
            strict = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            ins &= strict | ~protect[ys.ravel(), xs.ravel()]
        if not ins.any():
            continue
        Lt = L[t]
        pl = l1[ins, None] * Lt[0] + l2[ins, None] * Lt[1] + l3[ins, None] * Lt[2]
        fx = ((pl[:, 1] - lo[1]) / max(1e-6, hi[1] - lo[1]) * (FW - 1)).astype(int).clip(0, FW - 1)
        fy = ((hi[0] - pl[:, 0]) / max(1e-6, hi[0] - lo[0]) * (FH - 1)).astype(int).clip(0, FH - 1)
        X, Y = xs.ravel()[ins], ys.ravel()[ins]
        done[Y, X] = True
        arr[Y, X, :3] = F[fy, fx]
    m = done
    if m.any():
        # keep the wood/metal shading but not the donor's old painted design: a softened lightness ratio
        sh = np.clip(0.45 + 0.55 * lum[m] / max(1e-3, float(lum[m].mean())), 0.65, 1.25)[:, None]
        arr[..., :3][m] = np.clip(arr[..., :3][m] * sh, 0, 255)
    img.paste(Image.fromarray(arr.astype(np.uint8), "RGBA"), (0, 0))


def add_shield(E, target, donor, donor_cat, flag, mode="held"):
    """-> (mesh, att diffuse, att normal, placements) for the target with the donor's shield on every body variant.
    mode 'held' keeps the donor's bone binding (same skeleton family); 'back' re-seats it on the back (decoration)."""
    te, de = E[target], E[donor]
    tm = guns_mesh.Mesh(_p(te["lods"][0][0]))
    sm = guns_mesh.Mesh(_p(de["lods"][0][0]))
    assert tm.narr == sm.narr, (target, donor, "vertex layouts differ")
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    dg = shield_groups(sm, donor_cat)
    bodies = body_groups(tm)
    assert dg and bodies, (target, donor, [g.cat for g in tm.groups])
    att = te["att"][0]
    A, ahdr = texio.load(_p(att[1]))
    N, nhdr = texio.load(_p(att[2]))
    A, N = upscale(A), upscale(N)                      # crisp flags (user 2026-11-29: "VERY crunchy")
    TW, TH = A.size
    free = coverage(tm, TUV, 1, TW, TH)
    sheets = {0: (texio.load(_p(de["tex"][0][1]))[0], texio.load(_p(de["tex"][0][2]))[0] if de["tex"][0][2] else None),
              1: (texio.load(_p(de["att"][0][1]))[0], texio.load(_p(de["att"][0][2]))[0])}
    used_variants = sorted({k % len(dg) for k in range(len(bodies))})      # by index: deterministic order
    remap, placed = {}, []
    for gid in used_variants:
        g = dg[gid]
        need = sorted({i for t in g.tris for i in t})
        rects = []
        for tr in g.tris:
            uv = SUV[list(tr)]
            if (uv[:, 0] >= 0.5).any() and (uv[:, 0] < 0.5).any():
                raise ValueError(f"{donor}: a shield triangle straddles the body and attachment sheets {tuple(tr)}")
            half = 1 if (uv[:, 0] >= 0.5).all() else 0
            W, H = sheets[half][0].size
            x = (2 * uv[:, 0] - half) * W
            y = uv[:, 1] * H
            rects.append([x.min(), y.min(), x.max(), y.max(), set(tr), half])
        place = {}
        for r, half in sorted(sheet_islands(rects), key=lambda rh: -(rh[0][2] - rh[0][0]) * (rh[0][3] - rh[0][1])):
            S, SN = sheets[half]
            sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
            sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
            for scale in (2.0, 1.5, 1.0, 0.75, 0.6, 0.5, 0.4):      # 2x first: the sheet is 2x too
                w, h = max(4, int((sx1 - sx0) * scale)), max(4, int((sy1 - sy0) * scale))
                spot = next(((x, y) for y in range(0, TH - h, 4) for x in range(0, TW - w, 4)
                             if free[y:y + h, x:x + w].all()), None)
                if spot:
                    break
            assert spot, (target, "no room for a shield island")
            dx, dy = spot
            free[dy:dy + h, dx:dx + w] = False
            A.paste(S.crop((sx0, sy0, sx1, sy1)).resize((w, h)), (dx, dy))
            if SN is not None:
                paste_norm(SN, (sx0, sy0, sx1, sy1), S.size, N, (dx, dy), A.size, scale)
            placed.append((dx, dy, dx + w, dy + h))
            for v in r[4]:
                place[v] = (sx0, sy0, dx, dy, scale, half, S.size)
        arrays = [bytearray() for _ in range(tm.narr)]
        posed, fixed = _back_seat(tm, sm, need) if mode == "back" else (None, None)
        for v in need:
            parts = sm.vertex_bytes(v)
            if posed:
                parts[2] = posed[v]
                for k, b in fixed.items():
                    parts[k] = b
            u, vv = np.frombuffer(parts[0], "<f4")
            sx0, sy0, dx, dy, scale, half, (SW, SH) = place[v]
            px, py = (2 * u - half) * SW, vv * SH
            parts[0] = np.array([0.5 + (dx + (px - sx0) * scale) / TW / 2.0, (dy + (py - sy0) * scale) / TH], "<f4").tobytes()
            for i in range(tm.narr):
                arrays[i] += parts[i]
        first = tm.append_vertices([bytes(x) for x in arrays], len(need))
        if flag is not None:                              # the flag as a decal on the shield's real 3D face
            k_of = {v: k for k, v in enumerate(need)}
            fuv = [np.frombuffer(arrays[0][8 * k:8 * k + 8], "<f4") for k in range(len(need))]
            fpos = [np.frombuffer(arrays[2][12 * k:12 * k + 12], "<f4") for k in range(len(need))]
            ftris = [tuple(k_of[i] for i in t) for t in g.tris]
            paint_projected(A, ftris, fuv, fpos, flag, 1, out=(0, 0, -1) if mode == "back" else None,
                            up=(0, 1, 0) if mode == "back" else (0, 0, 1))
        remap[gid] = ({v: first + k for k, v in enumerate(need)}, g)
    assert tm.N < 65536
    for k, body in enumerate(bodies):
        gid = k % len(dg)
        rm, g = remap[gid]
        body.tris = list(body.tris) + [tuple(rm[i] for i in t) for t in g.tris]
    return tm, (A, ahdr), (N, nhdr), placed


def paint_existing(E, target, cat_re, flag, cache=None):
    """paint the flag (decal) over the target's OWN shield groups -> {sheet rel: (img, hdr)}; 'cache' = sheets already
    loaded/painted (several models of one nation share a sheet)"""
    te = E[target]
    tm = guns_mesh.Mesh(_p(te["lods"][0][0]))
    UV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
    P = np.frombuffer(tm.array(2), "<f4").reshape(-1, 3)
    B = np.asarray(tm.bone_idx())
    res = {} if cache is None else cache
    shields_ = all_shields(tm, cat_re)
    mine = {tuple(t) for g in shields_ for t in g.tris}
    masks = {}

    def protect(half, size):
        """texels of this sheet used by the model's NON-shield triangles (final review minor 2026-11-29: the bleed)"""
        if half not in masks:
            from PIL import ImageDraw
            W, H = size
            im = Image.new("L", (W, H), 0)
            dr = ImageDraw.Draw(im)
            for g in tm.groups:
                for t in g.tris:
                    if tuple(t) in mine:
                        continue
                    uv = UV[list(t)]
                    if ((uv[:, 0] >= 0.5).all()) == bool(half):
                        dr.polygon([((2 * u - half) * W, v * H) for u, v in uv], fill=255)
            masks[half] = np.asarray(im) > 0
        return masks[half]

    for g in shields_:
        vs = sorted({i for t in g.tris for i in t})
        out, up = shield_hints(P, B, vs)                # back: upright seen from behind; arm: forward; hip: upright
        for half, rel in ((1, te["att"][0][1]), (0, te["tex"][0][1])):
            if not any((UV[list(t)][:, 0] >= 0.5).all() == bool(half) for t in g.tris):
                continue
            if rel not in res:
                im0, h0 = texio.load(_p(rel))
                res[rel] = (upscale(im0), h0)
            img = res[rel][0]
            paint_projected(img, g.tris, UV, P, flag, half, out=out, protect=protect(half, img.size), up=up)
    return res


# ---------------------------------------------------------------- the area (replaces the cloth repaint) ----------
SS = os.path.abspath(os.path.join(ST, ".."))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
SHIELD_RE = r"shield(active|passive)?\d*"          # not 'shieldstrap', 'shieldbelts', 'Shield_handle'
# back donors: their OWN back-slung group (shieldactive0, chest bone, artist's orientation) - user 2026-11-29: my
# re-seated arm shields came out "back to back instead of back to front"
ROUND = ("rg_tsar_albanian_archers_albania", "shieldactive0")
PAVISE = {"naples": ("rg_tsar_italian_pavise_crossbowmen_genoa", "shieldactive0")}
PAVISE_DEFAULT = ("rg_tsar_hussite_pavise_crossbowmen_bohemia", "shieldactive0")
HELD = {"rg_tsar_condottieri_genoa": ("rg_tsar_sforzeschi_knights_ug1_milan", "shield0"),
        "rg_tsar_serbian_knights_ug0_serbia": ("rg_tsar_serbian_knights_ug2_serbia", "Shield0"),
        "rg_tsar_serbian_knights_ug1_serbia": ("rg_tsar_serbian_knights_ug2_serbia", "Shield0"),
        "rg_tsar_catalan_knights_ug0_trinacria": ("rg_tsar_catalan_knights_ug2_trinacria", "shield0"),
        "rg_tsar_catalan_knights_ug1_trinacria": ("rg_tsar_catalan_knights_ug2_trinacria", "shield0")}


def original_entries():
    """modeldb entries by name as they were before this area (and the retired cloth repaint) touched them"""
    from regional_batch.apply import load_manifest
    M = load_manifest(SS)
    db = open(DB, encoding="latin-1", newline="").read()
    for area in ("shields", "repaint"):
        orig = M.get(area, {}).get("originals", {})
        if orig:
            E = {e["name"]: e for e in mdb.parse(db)[2]}
            for n in sorted(orig, key=lambda n: -E[n]["span"][0] if n in E else 0):
                if n in E:
                    s0, s1 = E[n]["span"]
                    db = db[:s0] + orig[n] + db[s1:]
    return {e["name"]: e for e in mdb.parse(db)[2]}


class _Part:
    """a shield found INSIDE another group (same interface as a mesh group: cat, tris)"""
    def __init__(self, cat, tris):
        self.cat, self.tris = cat, tris


SHIELD_BONES = (15, 16)                            # the shield arm (bone 12 = sword hand)


def _islands(tris):
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for t in tris:
        for v in t[1:]:
            ra, rb = find(t[0]), find(v)
            if ra != rb:
                parent[ra] = rb
    out = {}
    for t in tris:
        out.setdefault(find(t[0]), []).append(t)
    return list(out.values())


def baked_shields(mesh):
    """shields modelled inside other groups (render check 2026-11-29: Serbian/Catalan knights carry theirs in 'Body'):
    connected pieces bound mainly to the shield-arm bones that are flat and shield-sized"""
    P = mesh.positions().astype(np.float64)
    B = np.asarray(mesh.bone_idx())
    out = []
    for g in mesh.groups:
        if len(g.tris) <= 1 or re.fullmatch(SHIELD_RE, g.cat, re.I) or re.search(r"primary|secondary|strap|belt", g.cat, re.I):
            continue
        for tris in _islands([tuple(t) for t in g.tris]):
            vs = sorted({i for t in tris for i in t})
            if len(vs) < 12 or np.isin(B[vs, 2], SHIELD_BONES).mean() < 0.8:
                continue
            Q = P[vs] - P[vs].mean(0)
            ext = np.ptp(Q @ np.linalg.svd(Q, full_matrices=False)[2].T, 0)
            if ext[1] > 0.25 and ext[2] < 0.35 * ext[1]:
                out.append(_Part(g.cat, tris))
    return out


def all_shields(mesh, cat_re=None):
    return shield_groups(mesh, cat_re or SHIELD_RE) + baked_shields(mesh)


def own_shields(e):
    return all_shields(guns_mesh.Mesh(_p(e["lods"][0][0])))


def jobs(R, E=None):
    """one job per model of the 30 generic-look units (repaint.targets): 'paint' its own shield, or add one:
    'held' (lancers with only a strap, Genoese heavy lancers), else 'back' - a pavise for foot crossbows/guns,
    a round shield otherwise (decoration: the shield stat stays 0)"""
    from regional_batch import repaint
    E = E or original_entries()
    out = []
    for t in repaint.targets(R):
        for m in t["models"]:
            e = E[m]
            j = {"nation": t["nation"], "unit": t["unit"], "kind": t["kind"], "index": t["index"], "model": m}
            if own_shields(e):
                j.update(mode="paint", donor=None, donor_cat=None)
            elif m in HELD:
                j.update(mode="held", donor=HELD[m][0], donor_cat=HELD[m][1])
            else:
                foot = e["mounts"][0]["type"].lower() == "none"
                gun = re.search(r"crossbow|handgun|gunner|arquebus", t["unit"], re.I)
                d = PAVISE.get(t["nation"], PAVISE_DEFAULT) if (foot and gun) else ROUND
                j.update(mode="back", donor=d[0], donor_cat=d[1])
            out.append(j)
    return out


def held_types(R, M=None):
    """EDU types of the units that now HOLD a shield (they keep a shield stat): only what the shields area APPLIED
    (its manifest jobs), so removing shields takes the stat back too (final review minor 2026-11-29)"""
    if M is None:
        from regional_batch.apply import load_manifest
        M = load_manifest(SS)
    applied = {j["model"] for j in M.get("shields", {}).get("jobs", []) if j.get("mode") == "held"}
    if not applied:
        return []
    held = {(j["nation"], j["kind"], j["index"]) for j in jobs(R) if j["mode"] == "held" and j["model"] in applied}
    mu = M.get("units", {})
    slot_of = {(mu["nations"][t], mu["slots"][t]): t for t in mu.get("types", [])}
    out = []
    for nid, kind, i in sorted(held):
        if kind == "slots":
            ty = slot_of.get((nid, R["nations"][nid]["slots"][i]["slot"]))
        else:
            ty = R["nations"][nid]["swaps"][i]["type"]
        if ty:
            out.append(ty)
    return out


def _suffix(rel, tag):
    base, ext = os.path.splitext(rel)
    return f"{base}_sh_{tag}{ext}"


def plan(R):
    E = original_entries()
    J = jobs(R, E)
    sheets, meshes, entries = {}, {}, {}
    painted = {}                                   # (rel, nation) -> (img, hdr), shared by a nation's models
    for j in J:
        e, nid = E[j["model"]], j["nation"]
        flag = flag_image(nid)
        ne = dict(e)
        if j["mode"] == "paint":
            cache = {rel: painted[(rel, nid)] for rel in {e["att"][0][1], e["tex"][0][1]} if (rel, nid) in painted}
            res = paint_existing(E, j["model"], SHIELD_RE, flag, cache)
            for rel, v in res.items():
                painted[(rel, nid)] = v
                sheets[_suffix(rel, nid)] = v
            ne["tex"] = [(f, _suffix(d, nid) if d in res else d, n, s) for f, d, n, s in e["tex"]]
            ne["att"] = [(f, _suffix(d, nid) if d in res else d, n, s) for f, d, n, s in e["att"]]
            if len(e["lods"]) == 1:                   # its own back shield standing off: pulled in (user 2026-11-29)
                tm = guns_mesh.Mesh(_p(e["lods"][0][0]))
                if snug_own_back(tm):
                    mrel = _suffix(e["lods"][0][0], j["model"])
                    meshes[mrel] = tm
                    ne["lods"] = [(mrel, e["lods"][0][1])]
        else:
            assert len(e["lods"]) == 1, j["model"]
            tm, (A, ah), (N, nh), _ = add_shield(E, j["model"], j["donor"], j["donor_cat"], flag, j["mode"])
            tag = j["model"]
            mrel = _suffix(e["lods"][0][0], tag)
            meshes[mrel] = tm
            arel, nrel = e["att"][0][1], e["att"][0][2]
            sheets[_suffix(arel, tag)] = (A, ah)
            sheets[_suffix(nrel, tag)] = (N, nh)
            ne["lods"] = [(mrel, e["lods"][0][1])]
            ne["att"] = [(f, _suffix(d, tag) if d == arel else d, _suffix(n, tag) if n == nrel else n, s)
                         for f, d, n, s in e["att"]]
        entries[j["model"]] = ne
    return {"jobs": J, "sheets": sheets, "meshes": meshes, "entries": entries}


def _splice(db, e):
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    from build_officer_flags_lib import save_tc
    M = load_manifest(SS)
    if M.get("repaint") and not dry:               # the shields replace the cloth repaint (user 2026-11-28)
        from regional_batch import repaint
        repaint.remove(root)
        M = load_manifest(SS)
    if M.get("shields") and not dry:
        remove(root)
        M = load_manifest(SS)
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    P = plan(R)
    modes = {}
    for j in P["jobs"]:
        modes[j["mode"]] = modes.get(j["mode"], 0) + 1
    msg = f"shields on {len(P['entries'])} models {modes}: {len(P['meshes'])} meshes, {len(P['sheets'])} sheets"
    if dry:
        return msg
    files = []
    for rel, (img, hdr) in P["sheets"].items():
        save_tc(_p(rel), img, hdr)
        files.append(rel)
    for rel, tm in P["meshes"].items():
        tm.save(_p(rel))
        files.append(rel)
    db, originals = splice_entries(open(DB, encoding="latin-1", newline="").read(), P["entries"])
    open(DB, "w", encoding="latin-1", newline="").write(db)
    M["shields"] = {"originals": originals, "files": files,
                    "jobs": [{k: j[k] for k in ("nation", "unit", "model", "mode", "donor")} for j in P["jobs"]]}
    save_manifest(SS, M)
    return msg + "; written"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    ms = M.get("shields")
    if not ms:
        return "nothing to remove"
    db = restore_entries(open(DB, encoding="latin-1", newline="").read(), ms["originals"])
    open(DB, "w", encoding="latin-1", newline="").write(db)
    for rel in ms["files"]:
        p = _p(rel)
        if os.path.exists(p):
            os.remove(p)
    M.pop("shields")
    save_manifest(SS, M)
    note = "; re-apply stats (--stats --apply): the held lancers keep their shield stat until then" if M.get("stats") else ""
    return f"restored {len(ms['originals'])} models{note}"


def splice_entries(db, entries):
    """modeldb text with each named entry replaced by its new version -> (new text, {name: original entry text})"""
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    originals = {n: db[E[n]["span"][0]:E[n]["span"][1]] for n in entries}
    for n in sorted(entries, key=lambda n: -E[n]["span"][0]):
        ne = dict(entries[n]); ne["span"] = E[n]["span"]
        db = _splice(db, ne)
    c, _, E2 = mdb.parse(db)
    assert len(E2) + 1 == c
    return db, originals


def restore_entries(db, originals):
    """inverse of splice_entries"""
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    for n in sorted(originals, key=lambda n: -E[n]["span"][0] if n in E else 0):
        if n in E:
            s0, s1 = E[n]["span"]
            db = db[:s0] + originals[n] + db[s1:]
    return db
