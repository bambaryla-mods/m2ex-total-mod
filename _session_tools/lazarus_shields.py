"""Lazarite shields (2026-12-07, user: om_lazarus_twoh_0's white shield with the green cross "has this red cross thing,
replace it with the green lazarus symbol and then give this shield to everyone in lazarus").
The design = slot B of the orders Lazarus attachment sheet (white field, green cross, red Maltese canton) with the red
cross swapped for the green Lazarus cross (lazarus_mail.lazarus_cross). It is then mapped triangle by triangle
(the slots differ by up to ~3 texels, so no plain copy) into all 5 heater-shield slots of every Lazarite heater sheet,
sheets upscaled to 2048 (the standard Lazarite body is 2048 now). Normals get the same mapping.
usage: python lazarus_shields.py [--apply]       (no flag: stage + previews in _stage_lazarus/shields)"""
import os, sys, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import texio
from m2mesh import Mesh
import lazarus_mail as lm

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
U = os.path.join(SD, "unit_models")
BAK = os.path.join(SD, "_backup_lazarus_2026-12-07", "shields")
STAGE = os.path.join(HERE, "_stage_lazarus", "shields")
N = 2048
ORD = "_Units/orders/AttachmentSets/SS_Final Special Heads_lazarus_"
# (attachment sheet stem, the lod0 mesh whose shield triangles define its slots); every sheet is Lazarite-only
SHEETS = [(ORD, "_Units/SS_Templars/SS_Dism_StLazarus_lod0.mesh"),                         # two-handers
          ("AttachmentSets/SS_Final Special Heads_lazarus_", "_Units/SS_Templars/SS_knights_stlazarus_lod0.mesh"),  # knights
          ("AttachmentSets/SS_Final Special Heads_templar_", "_Units/SS_Templars/SS_dism_templars_lod0.mesh"),      # sword, dism
          ("_Units/ss63_custom/oc_lazarus_lcav_att_", "_Units/ss63_custom/oc_lazarus_lcav_lod0.mesh")]            # light cav
SRC_SLOT = (2, 6)              # slot key of the design (att x .253, y .689) = the user's shield on the two-handers
RIM = 6                        # texels (2048) of original metal rim kept round the rebuilt face
CANTON_FILL = 0.95             # Lazarus cross size / the canton's smaller side


def stem_files(stem):
    return os.path.join(U, stem + "diff.texture"), os.path.join(U, stem + "norm.texture")


def original(path):
    b = os.path.join(BAK, os.path.relpath(path, U).replace(os.sep, "__").replace("/", "__"))
    return b if os.path.exists(b) else path


def load2048(path):
    img, hdr = texio.load(original(path))
    A = np.array(img).astype(float)
    if img.size[0] != N:
        A = np.dstack([np.array(Image.fromarray(A[..., c].astype(np.uint8)).resize((N, N), Image.LANCZOS))
                       for c in range(4)]).astype(float)        # RGB and A apart (PIL premultiplies RGBA)
    return A, hdr


def slots(mesh):
    """slot key -> (ntri, 3, 2) triangle corners in 2048 sheet pixels (attachment half, UV rule)"""
    m = Mesh(os.path.join(U, mesh))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    r = {}
    for g in m.groups:
        if g.cat != "shield0" or len(g.tris) <= 1:
            continue
        u = UV[np.array(g.tris)]
        att = np.stack([(2 * u[..., 0] - 1) * N, u[..., 1] * N], -1)
        r[(round(att[..., 0].min() / N * 8), round(att[..., 1].min() / N * 8))] = att
    return r


def warp(dst, src, T, S):
    """dst[pixels of target triangles T] = src sampled through the matching source triangles S (affine per tri)"""
    # first a translated copy of the whole slot box (covers the seams / texels next to the triangles for mips)
    d = (S.reshape(-1, 2).mean(0) - T.reshape(-1, 2).mean(0))
    x0, y0 = np.floor(T.reshape(-1, 2).min(0)).astype(int) - 6
    x1, y1 = np.ceil(T.reshape(-1, 2).max(0)).astype(int) + 6
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    for c in range(dst.shape[2]):
        dst[y0:y1, x0:x1, c] = nd.map_coordinates(src[..., c], [yy + d[1], xx + d[0]], order=1, mode="nearest")
    for t, s in zip(T, S):
        a = t - t.mean(0)
        tt = t.mean(0) + a * (1 + 2.0 / max(np.linalg.norm(a, axis=1).max(), 1))   # grow ~2 px: no seams
        bx0, by0 = np.floor(tt.min(0)).astype(int); bx1, by1 = np.ceil(tt.max(0)).astype(int) + 1
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(float) + 0.5
        M = np.array([[tt[0, 0], tt[1, 0], tt[2, 0]], [tt[0, 1], tt[1, 1], tt[2, 1]], [1, 1, 1]])
        if abs(np.linalg.det(M)) < 1e-6:
            continue
        bc = np.linalg.solve(M, np.stack([xx.ravel(), yy.ravel(), np.ones(xx.size)]))
        ins = (bc >= -1e-6).all(0)
        if not ins.any():
            continue
        # the same barycentrics on the (grown the same way) source triangle
        sa = s - s.mean(0)
        ss = s.mean(0) + sa * (1 + 2.0 / max(np.linalg.norm(a, axis=1).max(), 1))
        sx = bc[0] * ss[0, 0] + bc[1] * ss[1, 0] + bc[2] * ss[2, 0]
        sy = bc[0] * ss[0, 1] + bc[1] * ss[1, 1] + bc[2] * ss[2, 1]
        py, px = yy.ravel()[ins].astype(int), xx.ravel()[ins].astype(int)
        for c in range(dst.shape[2]):
            dst[py, px, c] = nd.map_coordinates(src[..., c], [sy[ins] - 0.5, sx[ins] - 0.5], order=1, mode="nearest")


def design():
    """the orders sheet at 2048 with slot B repainted: red Maltese canton -> green Lazarus cross"""
    dpath, npath = stem_files(ORD)
    D, _ = load2048(dpath)
    Nm, _ = load2048(npath)
    T = slots(SHEETS[0][1])[SRC_SLOT]
    x0, y0 = T.reshape(-1, 2).min(0).astype(int); x1, y1 = T.reshape(-1, 2).max(0).astype(int)
    box = D[y0:y1, x0:x1, :3]
    red = (box[..., 0] - np.maximum(box[..., 1], box[..., 2])) > 50
    lab, n = nd.label(nd.binary_closing(red, iterations=2))
    big = 1 + int(np.argmax(nd.sum(np.ones(red.shape), lab, range(1, n + 1))))
    hole = np.zeros(D.shape[:2], bool)
    hole[y0:y1, x0:x1] = nd.binary_dilation(lab == big, iterations=5)
    lum = D[..., :3].mean(2)
    sat = (D[..., :3].max(2) - D[..., :3].min(2)) / (D[..., :3].max(2) + 1)
    field = np.zeros_like(hole); field[y0:y1, x0:x1] = True
    w = (field & ~hole & (lum > 120) & (sat < 0.25)).astype(float)
    fill = nd.gaussian_filter(D[..., :3] * w[..., None], (6, 6, 0)) / np.maximum(nd.gaussian_filter(w, 6), 1e-3)[..., None]
    D[hole, :3] = fill[hole]
    # the canton's normals: flat (the old cross's relief would show through)
    nf = nd.gaussian_filter(Nm[..., :3] * w[..., None], (6, 6, 0)) / np.maximum(nd.gaussian_filter(w, 6), 1e-3)[..., None]
    Nm[hole, :3] = nf[hole]
    # rebuild the face clean: flat field + flat green cross under the original light (the 1024 sheet's DXT left
    # pink fringes along the arms); the metal rim stays
    box = D[y0:y1, x0:x1, :3]
    bl, bs = box.mean(2), (box.max(2) - box.min(2)) / (box.max(2) + 1)
    gr = (box[..., 1] - np.maximum(box[..., 0], box[..., 2])) > 30
    fld = (bs < 0.2) & (bl > 110)
    face = nd.binary_fill_holes(nd.binary_closing(gr | fld | hole[y0:y1, x0:x1], iterations=3))
    lab2, n2 = nd.label(face)
    face = lab2 == 1 + int(np.argmax(nd.sum(np.ones(face.shape), lab2, range(1, n2 + 1))))
    face0 = face
    face = nd.binary_erosion(face, iterations=RIM)            # keep the original metal rim
    # the cross = two exact bars, measured from the old arms (upright columns / crossbar rows)
    gc = gr & face
    cols = np.nonzero(gc.sum(0) > 0.5 * gc.sum(0).max())[0]
    rows = np.nonzero(gc.sum(1) > 0.5 * gc.sum(1).max())[0]
    bars = np.zeros_like(face)
    bars[:, cols.min():cols.max() + 1] = True
    bars[rows.min():rows.max() + 1, :] = True
    gcol = np.median(box[gc & bars], axis=0); fcol = np.median(box[fld & face & ~bars & ~hole[y0:y1, x0:x1]], axis=0)
    gsoft = nd.gaussian_filter(bars.astype(float), 0.8)
    expect = fcol.mean() * (1 - gsoft) + gcol.mean() * gsoft       # light = measured / what the colour alone gives
    sh = np.clip(nd.gaussian_filter(bl * face, 6) / np.maximum(nd.gaussian_filter(expect * face, 6), 1), 0.85, 1.1)[..., None]
    clean = (fcol * (1 - gsoft[..., None]) + gcol * gsoft[..., None]) * sh
    fw = nd.gaussian_filter(face.astype(float), 0.7)[..., None]
    box[:] = box * (1 - fw) + clean * fw
    # the rim: same metal, de-speckled (the 1024 original's DXT blocks showed as a crunchy edge)
    rim = nd.binary_dilation(face0, iterations=RIM + 4) & ~face
    sm = nd.gaussian_filter(np.dstack([nd.median_filter(box[..., c], size=5) for c in range(3)]), (1.0, 1.0, 0))
    rw = nd.gaussian_filter(rim.astype(float), 0.8)[..., None] * (1 - fw)
    box[:] = box * (1 - rw) + sm * rw
    # canton = the field left of the upright and above the crossbar: the cross goes in its middle (CANTON_FILL)
    cant = face & (gsoft < 0.1)
    cant[:, cols.min():] = False; cant[rows.min():, :] = False
    cant = nd.binary_erosion(cant, iterations=3)
    ys, xs = np.nonzero(cant)
    cy, cx = (ys.min() + ys.max()) / 2 + y0, (xs.min() + xs.max()) / 2 + x0
    size = int(round(min(np.ptp(ys), np.ptp(xs)) * CANTON_FILL)) | 1
    lum = D[..., :3].mean(2)
    shade = np.clip(nd.gaussian_filter(lum, 3) / np.maximum(nd.gaussian_filter(lum, 16), 1), 0.85, 1.08)
    cr = lm.lazarus_cross(size, edge=0)
    cr[..., :3] = gcol                                         # the bars' green: only green + field per DXT block
    oy, ox = int(round(cy - size / 2)), int(round(cx - size / 2))
    reg = D[oy:oy + size, ox:ox + size, :3]
    a = cr[..., 3:4] / 255
    reg[:] = reg * (1 - a) + cr[..., :3] * shade[oy:oy + size, ox:ox + size, None] * a
    print("design: Lazarus cross in the canton at", (int(cx), int(cy)), "size", size)
    return D, Nm, T, (fcol, gcol, (cols.max() - cols.min() + 1) / face.any(0).sum())


# Spearmen (om_lazarus_spear_0): 7 rounded-rect "rect oval eastern" shields on a sheet shared with noble_spearmen ->
# an own copy (ss63_custom/lazarus_spear_att_*), the painted area inside each riveted frame repainted
SPEAR_SRC = "AttachmentSets/SS_Final Special Heads_spearmen_"
SPEAR_DST = "_Units/ss63_custom/lazarus_spear_att_"
SPEAR_MESH = "_Units/SS_Templars/SS_Heavy_Spearmen_ug1_lod0.mesh"
SPEAR_MODEL = "om_lazarus_spear_0"
INSET = (21, 17, 20, 13)       # painted area inside the frame: left, top, right, bottom (2048 texels; measured
                               # edge - 3, so no sliver of the old designs shows)
RADIUS = 36                    # its corner radius
CROSSBAR = 0.38                # crossbar centre, share of the painted height from the top (heater: about the same)


def spear_faces():
    m = Mesh(os.path.join(U, SPEAR_MESH))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    r = []
    for g in m.groups:
        if g.cat != "shield0" or len(g.tris) <= 1:
            continue
        T = UV[np.array(g.tris)]
        T = np.stack([(2 * T[..., 0] - 1) * N, T[..., 1] * N], -1)
        cx = np.sort(T.mean(1)[:, 0]); k = int(np.argmax(np.diff(cx)))
        F = T[T.mean(1)[:, 0] < (cx[k] + cx[k + 1]) / 2]          # the front (left island); the back is right of it
        r.append((F.reshape(-1, 2).min(0), F.reshape(-1, 2).max(0)))
    return r


def spear(colours):
    fcol, gcol, bar_share = colours
    from PIL import ImageDraw
    A, ah = load2048(os.path.join(U, SPEAR_SRC + "diff.texture"))
    B, bh = load2048(os.path.join(U, SPEAR_SRC + "norm.texture"))
    for lo, hi in spear_faces():
        x0, y0 = int(round(lo[0])) + INSET[0], int(round(lo[1])) + INSET[1]
        x1, y1 = int(round(hi[0])) - INSET[2], int(round(hi[1])) - INSET[3]
        w, h = x1 - x0, y1 - y0
        ss = 4
        m = Image.new("L", (w * ss, h * ss), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], radius=RADIUS * ss, fill=255)
        msk = np.array(m.resize((w, h), Image.BOX)).astype(float) / 255
        yy, xx = np.mgrid[0:h, 0:w].astype(float)
        bw = bar_share * w
        cxm, cym = w / 2, CROSSBAR * h
        bars = np.clip(np.minimum(np.maximum(bw / 2 - np.abs(xx + 0.5 - cxm) + 0.5, 0), 1)
                       + np.minimum(np.maximum(bw / 2 - np.abs(yy + 0.5 - cym) + 0.5, 0), 1), 0, 1)
        r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
        sh = (1.04 - 0.10 * np.clip(r, 0, 1.4) ** 2)[..., None]   # gentle dome light
        paint = (fcol * (1 - bars[..., None]) + gcol * bars[..., None]) * sh
        # canton: left of the upright, above the crossbar
        cw_, ch_ = cxm - bw / 2, cym - bw / 2
        size = int(round(min(cw_, ch_) * CANTON_FILL)) | 1
        cr = lm.lazarus_cross(size, edge=0)
        cr[..., :3] = gcol
        oy, ox = int(round(ch_ / 2 - size / 2)), int(round(cw_ / 2 - size / 2))
        a = cr[..., 3:4] / 255
        paint[oy:oy + size, ox:ox + size] = paint[oy:oy + size, ox:ox + size] * (1 - a) + cr[..., :3] * sh[oy:oy + size, ox:ox + size] * a
        reg = A[y0:y1, x0:x1, :3]
        reg[:] = reg * (1 - msk[..., None]) + paint * msk[..., None]
        nreg = B[y0:y1, x0:x1, :3]                                  # the old designs' relief out: smooth normals
        nreg[:] = nreg * (1 - msk[..., None]) + nd.gaussian_filter(nreg, (6, 6, 0)) * msk[..., None]
    print("spear shields painted:", len(spear_faces()))
    return [(os.path.join(U, SPEAR_DST + "diff.texture"), A, ah), (os.path.join(U, SPEAR_DST + "norm.texture"), B, bh)]


def repoint_spear():
    """om_lazarus_spear_0's attachment lines -> the own copy (length-prefixed strings in its entry only)"""
    sys.path.insert(0, os.path.join(HERE, "unit_models"))
    import modeldb
    p = os.path.join(U, "battle_models.modeldb")
    b = os.path.join(BAK, "battle_models.modeldb")
    if not os.path.exists(b):
        shutil.copy2(p, b)
    t = open(p, "rb").read().decode("latin-1")
    _, _, E = modeldb.parse(t)
    e = [e for e in E if e["name"] == SPEAR_MODEL][0]
    s0, s1 = e["span"]
    seg = t[s0:s1]
    n = 0
    for kind in ("diff", "norm"):
        old = "unit_models/" + SPEAR_SRC + kind + ".texture"
        new = "unit_models/" + SPEAR_DST + kind + ".texture"
        k = seg.count("%d %s" % (len(old), old))
        seg = seg.replace("%d %s" % (len(old), old), "%d %s" % (len(new), new))
        n += k
    open(p, "wb").write((t[:s0] + seg + t[s1:]).encode("latin-1"))
    modeldb.parse(open(p, "rb").read().decode("latin-1"))
    return n


def build():
    os.makedirs(STAGE, exist_ok=True)
    D, Nm, S, cols = design()
    out = []
    for stem, mesh in SHEETS:
        dpath, npath = stem_files(stem)
        A, ah = load2048(dpath)
        B, bh = load2048(npath)
        for key, T in sorted(slots(mesh).items()):
            warp(A, D, T, S)
            warp(B, Nm, T, S)
        out.append((dpath, A, ah))
        out.append((npath, B, bh))
        print("painted", os.path.relpath(dpath, U), "slots", sorted(slots(mesh)))
    out += spear(cols)
    for path, A, h in out:
        img = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8), "RGBA")
        name = os.path.basename(path)
        tag = os.path.relpath(path, U).replace(os.sep, "__").replace("/", "__")
        texio.save(os.path.join(STAGE, tag), img, h)
        if name.endswith("diff.texture"):
            img.convert("RGB").crop((int(.12 * N), int(.68 * N), int(.505 * N), int(.95 * N))).save(
                os.path.join(STAGE, tag + ".png"))
    return out


def apply(out):
    os.makedirs(BAK, exist_ok=True)
    for path, _, _ in out:
        tag = os.path.relpath(path, U).replace(os.sep, "__").replace("/", "__")
        b = os.path.join(BAK, tag)
        if not os.path.exists(b) and os.path.exists(path):        # (the spear copy is new: nothing to keep)
            shutil.copy2(path, b)
        shutil.copy2(os.path.join(STAGE, tag), path)
    print("installed", len(out), "sheets; originals in", BAK, "; spear att lines repointed:", repoint_spear())


if __name__ == "__main__":
    o = build()
    if "--apply" in sys.argv:
        apply(o)
