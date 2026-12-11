"""Polish-Gondor Rifles (gun_amroth_rifle) head fix, 2026-12-07 (user: "it lacks the back so the face is creepily
visible from behind"). The DaC head is a face mask only (ringlovale_pike has the same hole); the helmet covers the
crown, so from behind you looked into the inside of the face under the helmet rim.
Fix: transplant gun_lamedon_rifle's hair_05 (shoulder-length back hair, no beard; SAME head mesh + bones) into the
Amroth mesh. Its triangles are appended to both head groups (head_02/head_03 = per-soldier variants), so every soldier
gets it. The texels under hair_05's UVs (diffuse + normal, Lamedon att sheets) are copied into free black space on
the Amroth att sheets (only used by gun_amroth_rifle) and the new vertices' UVs moved there (UV rule u = .5 + x/2W).
usage: python amroth_back_hair.py [--apply]   (no flag = stage to _stage_amroth_hair + previews)"""
import os, sys, shutil
import numpy as np
import scipy.ndimage as nd
from scipy.signal import fftconvolve
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from m2mesh import Mesh
import texio

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
G = os.path.join(SD, "unit_models", "_Units", "me_guns")
DST_MESH = os.path.join(G, "gun_amroth_rifle_lod0_hs.mesh")
DST_DIFF = os.path.join(G, "gun_amroth_rifle_att_diff_hs.texture")
DST_NORM = os.path.join(G, "gun_amroth_rifle_att_norm_hs.texture")
SRC_MESH = os.path.join(G, "gun_lamedon_rifle_lod0.mesh")
SRC_DIFF = os.path.join(G, "gun_lamedon_rifle_att_diff.texture")
SRC_NORM = os.path.join(G, "gun_lamedon_rifle_att_norm.texture")
BAK = os.path.join(SD, "_backup_amroth_hair_2026-12-07")
STAGE = os.path.join(HERE, "..", "_stage_amroth_hair")
HAIR, HEADS, PAD, N = "hair_05", ("head_02", "head_03"), 4, 2048


def load(p):
    """always build from the original (backup) so re-runs never stack"""
    b = os.path.join(BAK, os.path.basename(p))
    return b if os.path.exists(b) else p


def tri_mask(uvpx, tris, shape):
    im = Image.new("L", (shape[1], shape[0]), 0); d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([tuple(uvpx[i]) for i in t], fill=255)
    return nd.binary_dilation(np.array(im) > 0, iterations=PAD)


def build():
    src, dst = Mesh(SRC_MESH), Mesh(load(DST_MESH))
    assert dst.strides == src.strides
    hair = [g for g in src.groups if g.name == HAIR][0]
    vids = sorted({i for t in hair.tris for i in t})
    UVs = np.frombuffer(src.array(0), "<f4").reshape(-1, 2)
    px = np.stack([(2 * UVs[:, 0] - 1) * N, UVs[:, 1] * N], -1)                 # att-sheet pixels
    mask = tri_mask(px, hair.tris, (N, N))
    ys, xs = np.nonzero(mask); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    sd, _ = texio.load(SRC_DIFF); sn, _ = texio.load(SRC_NORM)
    dd, dh = texio.load(load(DST_DIFF)); dn, nh = texio.load(load(DST_NORM))
    D, Nn = np.array(dd), np.array(dn)
    # free spot: no visible texel within 4 px of the island's mask; pack smaller if it doesn't fit at full size
    occ = nd.binary_dilation(D[..., :3].max(2) > 12, iterations=4)
    best = None
    for s in (1.0, 0.85, 0.75, 0.6):
        w, h = round((x1 - x0) * s), round((y1 - y0) * s)
        m = np.array(Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)) > 0
        hits = fftconvolve(occ.astype(np.float32), m[::-1, ::-1].astype(np.float32), mode="valid")  # overlap count
        free = np.argwhere(hits < 0.5)
        if len(free):
            y, x = free[0]; best = (int(x), int(y), s); break
    assert best, "no free space"
    nx, ny, s = best
    for S_, T in ((sd, D), (sn, Nn)):
        piece = np.array(S_.crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)) if s != 1 else np.array(S_)[y0:y1, x0:x1]
        T[ny:ny + h, nx:nx + w][m] = piece[m]

    # vertices: copy every array, move the UVs by the same pixel offset
    arrays = []
    for a in range(src.narr):
        st = src.strides[a]; raw = src.array(a)
        arrays.append(b"".join(raw[st * v: st * (v + 1)] for v in vids))
    uv = UVs[vids].copy()
    p = (px[vids] - [x0, y0]) * s + [nx, ny]
    uv[:, 0] = 0.5 + p[:, 0] / (2 * N); uv[:, 1] = p[:, 1] / N
    arrays[0] = uv.astype("<f4").tobytes()
    first = dst.append_vertices(arrays, len(vids))
    remap = {v: first + k for k, v in enumerate(vids)}
    new = [tuple(remap[i] for i in t) for t in hair.tris]
    for g in dst.groups:
        if g.name in HEADS:
            g.tris = list(g.tris) + new
    print("hair verts", len(vids), "tris", len(new), "island", (x0, y0, x1, y1), "->", (nx, ny), "scale", s, "N", dst.N)
    return dst, Image.fromarray(D, "RGBA"), dh, Image.fromarray(Nn, "RGBA"), nh


def main():
    dst, diff, dh, norm, nh = build()
    os.makedirs(STAGE, exist_ok=True)
    out = {DST_MESH: os.path.join(STAGE, os.path.basename(DST_MESH)),
           DST_DIFF: os.path.join(STAGE, os.path.basename(DST_DIFF)),
           DST_NORM: os.path.join(STAGE, os.path.basename(DST_NORM))}
    dst.save(out[DST_MESH]); texio.save(out[DST_DIFF], diff, dh); texio.save(out[DST_NORM], norm, nh)
    assert Mesh(out[DST_MESH]).tobytes() == open(out[DST_MESH], "rb").read()
    print("staged in", os.path.abspath(STAGE))
    if "--apply" in sys.argv:
        os.makedirs(BAK, exist_ok=True)
        for p, s in out.items():
            b = os.path.join(BAK, os.path.basename(p))
            if not os.path.exists(b):
                shutil.copy2(p, b)
            shutil.copy2(s, p)
        print("installed; originals in", BAK)


if __name__ == "__main__":
    main()
