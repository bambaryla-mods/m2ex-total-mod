"""Outremer kite shields in high resolution (user 2026-12-07: the cross on the 190x92-texel KoJ face "looks shit" -
DXT blocks + bilinear smear anything that small).
The face triangles of every 'Att' shield group (98 per group, vertices not shared with the back/rim triangles) are
re-pointed from their own small face rect to ONE big region (4x) of the attachment sheet that none of the four meshes
uses (u stays >= 0.5, the att half). The region gets the shield face painted at full size (white field, rim, the
Jerusalem cross from outremer_cross.cross_layer) on the diffuse and the face-0 normals upscaled on the normal sheet.
usage: python outremer_shield_hd.py [--apply]       (no flag: previews in the scratch dir given by --out <dir>)
Meshes: Light Swords L0/L1 get copies prot_outremer_lsw{0,1}_lod0.mesh (their modeldb entries point there);
Light Spears L0/L1 meshes are changed in place (ss63_custom + _stage_outremer).
Backup: data/_backup_outremer_2026-12-07/shield_hd/."""
import os, sys, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models")); sys.path.insert(0, HERE)
from m2mesh import Mesh
from modeldb import parse, emit
import texio
import build_gunmen as bg
import outremer_cross as oc

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
CUSTOM = "unit_models/_Units/ss63_custom"
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BK = os.path.join(SD, "_backup_outremer_2026-12-07", "shield_hd")
STAGE = os.path.join(HERE, "_stage_outremer")
KOJ = "unit_models/_Units/protectorates/koj/"
KITE_NORM = KOJ + "textures/9koj_kite_shields_norm_1.texture"
CROSS_DIFF, CROSS_NORM = CUSTOM + "/outremer_kite_cross_diff.texture", CUSTOM + "/outremer_kite_cross_norm.texture"
SCALE = 4
LSW = {"prot_koj_sergeant_men_at_arms_jerusalem": (KOJ + "koj_sergeant_men_at_arms_lod0.mesh", "prot_outremer_lsw0"),
       "prot_koj_templar_brothers2_jerusalem": (KOJ + "1koj_templar_brothers_lod0.mesh", "prot_outremer_lsw1")}
SPEARS = ["prot_outremer_lspear0", "prot_outremer_lspear1"]


def P(rel):
    return os.path.join(SD, rel)


def uvs(m):
    return np.frombuffer(m.array(0), '<f4').reshape(-1, 2).copy()


def face_tris(m, UV, W=2048):
    """{group index: (face index, [triangles])} for the face triangles of the Att shield groups"""
    out = {}
    for gi, g in enumerate(m.groups):
        if g.cat != "Att" or len(g.tris) <= 1:
            continue
        for tr in g.tris:
            if UV[tr[0], 0] < 0.5:
                continue
            px = [((2 * UV[i, 0] - 1) * W, UV[i, 1] * W) for i in tr]
            for k, (x0, y0, x1, y1) in enumerate(oc.FACES):
                if all(x0 - 3 <= x <= x1 + 3 and y0 - 3 <= y <= y1 + 3 for x, y in px):
                    out.setdefault(gi, [k, []])[1].append(tr)
                    break
    return out


def region(meshes):
    """top-left of a SCALE x face-0 region free in every mesh (att half)"""
    x0, y0, x1, y1 = oc.FACES[0]
    w, h = (x1 - x0) * SCALE, (y1 - y0) * SCALE
    free = None
    for m in meshes:
        f = bg.coverage(m, uvs(m), 1, 2048, 2048)
        free = f if free is None else (free & f)
    ii = free.astype(np.int32).cumsum(0).cumsum(1)
    for y in range(8, 2048 - h - 8, 8):
        for x in range(8, 2048 - w - 8, 8):
            s = ii[y + h - 1, x + w - 1] - ii[y - 1, x + w - 1] - ii[y + h - 1, x - 1] + ii[y - 1, x - 1]
            if s == w * h:
                return x, y, w, h
    raise AssertionError("no free region")


def remap(m, R):
    """face triangles -> the region (normalised position inside their own face rect); returns face-0 tris (new UVs)"""
    UV = uvs(m); W = 2048
    rx, ry, rw, rh = R
    ft = face_tris(m, UV)
    assert len(ft) == 6 and all(len(t) == 98 for _, t in ft.values()), {k: len(v[1]) for k, v in ft.items()}
    done = set()
    for gi, (k, tris) in ft.items():
        x0, y0, x1, y1 = oc.FACES[k]
        for tr in tris:
            for i in tr:
                if i in done:
                    continue
                px, py = (2 * UV[i, 0] - 1) * W, UV[i, 1] * W
                nx, ny = (px - x0) / (x1 - x0), (py - y0) / (y1 - y0)
                UV[i] = (0.5 + (rx + nx * rw) / (2 * W), (ry + ny * rh) / W)
                done.add(i)
    a = m.arr_offs[0] + 4; b = UV.astype('<f4').tobytes()        # array 0 = UVs, same length: overwrite in place
    assert len(b) == m.strides[0] * m.N
    m.rest = m.rest[:a] + b + m.rest[a + len(b):]
    return [tr for _gi, (k, t) in ft.items() if k == 0 for tr in t], UV


def paint_region(diff, norm, R, tris, UV):
    """the shield face at full size into the region of a diffuse + normal sheet copy (both 2048 RGBA)"""
    rx, ry, rw, rh = R
    W = diff.size[0]
    # mask drawn PADDED: the face touches the region edge (shield top), and an erosion at the image border would
    # keep the edge pixels (no rim / bordure along the top)
    PAD = 64
    mimg = Image.new("L", (rw + 2 * PAD, rh + 2 * PAD), 0); d = ImageDraw.Draw(mimg)
    for tr in tris:
        d.polygon([((2 * UV[i, 0] - 1) * W - rx + PAD, UV[i, 1] * W - ry + PAD) for i in tr], fill=255)

    def crop(im):
        return np.array(im)[PAD:PAD + rh, PAD:PAD + rw] > 0
    mask = crop(mimg.filter(ImageFilter.MaxFilter(5)))                  # a little bleed past the edge (mips)
    inner_img = mimg.filter(ImageFilter.MinFilter(4 * SCALE + 1))
    inner = crop(inner_img)
    src = np.array(texio.load(oc.SRC)[0].convert("RGB")).astype(float)
    fx0, fy0, fx1, fy1 = oc.FACES[-1]                                   # scratch detail of the plain red face
    rl = src[fy0:fy1, fx0:fx1].mean(axis=2)
    rb = np.array(Image.fromarray(rl.astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(float)
    det = np.clip(1.0 + (rl - rb) / 255.0 * 0.9, 0.8, 1.12).astype(np.float32)
    det = np.array(Image.fromarray(det).resize((rw, rh), Image.BICUBIC)).astype(float)
    field = oc.WHITE[None, None, :] * det[..., None]
    # user 2026-12-07 "cross is off-centre": centre it on the face's own centreline (row 178 of 368, not the region
    # middle) at the cross's height; the texture centre there equals the 3D centre (checked by barycentric probe)
    col = int(rw - 0.33 * rw)
    rows = np.where(inner[:, col])[0]
    across = (rows.min() + rows.max()) / 2 / rh
    cl = np.array(oc.cross_layer(rw // SCALE * SCALE, rh // SCALE * SCALE, ss=2, across=across)
                  .resize((rw, rh), Image.LANCZOS)).astype(float)
    a = cl[..., 3:4] / 255.0
    face = field * (1 - a) + cl[..., :3] * det[..., None] * a
    # bordure (user 2026-12-07 "add a border"): a band just inside the dark rim, oc.BORDER_W of the shield width
    bw = int(round(rh * oc.BORDER_W)) // 2 * 2 + 1
    inside = crop(inner_img.filter(ImageFilter.MinFilter(2 * bw + 1)))
    band = inner & ~inside
    face[band] = (np.array(oc.BORDER, float)[None, None, :] * det[..., None])[band]
    face[~inner] = (oc.RIM[None, None, :] * det[..., None])[~inner]
    D = np.array(diff.convert("RGBA")).astype(float)
    blk = D[ry:ry + rh, rx:rx + rw]
    blk[..., :3][mask] = face[mask]; blk[..., 3][mask] = 255
    D[ry:ry + rh, rx:rx + rw] = blk
    # normals: the plain red face's normal rect (face 0's carries the relief of its old diamond design), upscaled
    N = np.array(norm.convert("RGBA"))
    x0, y0, x1, y1 = oc.FACES[-1]
    # (RGB and alpha resized apart: PIL premultiplies RGBA, and these normals have alpha 0 -> black)
    crop = N[y0:y1, x0:x1]
    nup = np.dstack([np.array(Image.fromarray(np.ascontiguousarray(crop[..., :3])).resize((rw, rh), Image.BICUBIC)),
                     np.array(Image.fromarray(np.ascontiguousarray(crop[..., 3])).resize((rw, rh), Image.BICUBIC))])
    nb = N[ry:ry + rh, rx:rx + rw]; nb[mask] = nup[mask]; N[ry:ry + rh, rx:rx + rw] = nb
    return Image.fromarray(np.clip(D, 0, 255).astype(np.uint8), "RGBA").convert(diff.mode), Image.fromarray(N, "RGBA").convert(norm.mode)


def main(apply, out):
    t = open(MODDB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in parse(t)[2]}
    jobs = []      # (mesh source path, mesh dest paths, diff src, diff dests, norm src, norm dests)
    for ent, (mp, new) in LSW.items():
        jobs.append((P(mp), [P(f"{CUSTOM}/{new}_lod0.mesh")], oc.SRC, [P(CROSS_DIFF)], P(KITE_NORM), [P(CROSS_NORM)]))
    for n in SPEARS:
        e = E[n]; a, b = e["att"][0][1], e["att"][0][2]
        jobs.append((P(e["lods"][0][0]), [P(e["lods"][0][0]), os.path.join(STAGE, f"{n}_lod0.mesh")],
                     P(a), [P(a), os.path.join(STAGE, os.path.basename(a))], P(b), [P(b), os.path.join(STAGE, os.path.basename(b))]))
    meshes = [Mesh(j[0]) for j in jobs]
    R = region(meshes)
    print("region", R)
    if apply:
        os.makedirs(BK, exist_ok=True)
        for f in [MODDB] + [p for j in jobs for p in j[1] + j[3] + j[5] if os.path.exists(p)]:
            b = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(b):
                shutil.copy2(f, b)
    painted = {}
    for (msrc, mdst, dsrc, ddst, nsrc, ndst), m in zip(jobs, meshes):
        tris, UV = remap(m, R)
        if ddst[0] not in painted:       # the two Light Swords meshes share the cross sheet: paint once
            # the spear sheets were painted with the small cross already: paint_region overwrites the region only,
            # the old small faces are no longer sampled by these meshes
            dimg, dh = texio.load(dsrc)
            nimg, nh = texio.load(nsrc)
            dimg, nimg = paint_region(dimg, nimg, R, tris, UV)
            painted[ddst[0]] = (dimg, dh, nimg, nh)
        dimg, dh, nimg, nh = painted[ddst[0]]
        name = os.path.basename(mdst[0])
        if out:
            m.save(os.path.join(out, name))
            texio.save(os.path.join(out, os.path.basename(ddst[0])), dimg, dh)
            texio.save(os.path.join(out, os.path.basename(ndst[0])), nimg, nh)
        if apply:
            for p in mdst:
                m.save(p); assert Mesh(p).tobytes() == open(p, "rb").read()
            for p in ddst:
                texio.save(p, dimg, dh)
            for p in ndst:
                texio.save(p, nimg, nh)
        print("done", name)
    if apply:                            # Light Swords entries -> their mesh copies + the cross normal sheet
        count, span, Es = parse(t)
        for ent, (mp, new) in LSW.items():
            e = [x for x in Es if x["name"] == ent][0]
            e2 = dict(e, lods=[(f"{CUSTOM}/{new}_lod0.mesh", d) for _p, d in e["lods"]],
                      att=[(f, CROSS_DIFF, CROSS_NORM, z) for f, _a, _b, z in e["att"]])
            s0, s1 = e["span"]
            t = t[:s0] + emit(e2).rstrip("\r\n") + t[s1:]
            count, span, Es = parse(t)
        open(MODDB, "w", encoding="latin-1", newline="").write(t)
        print("modeldb: Light Swords entries -> mesh copies + cross normal sheet")


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if out:
        os.makedirs(out, exist_ok=True)
    main("--apply" in sys.argv, out)
