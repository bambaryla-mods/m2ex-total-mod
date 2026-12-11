"""Lazarite mail un-crunch (2026-12-07, user: "the chainmail parts look just terrible").
The St Lazarus standard sheet (SS_standard_lazarus, 1024) has its mail painted as over-sharpened static. This rebuilds
it at 2048: the sheet is upscaled, every mail area is repainted with a clean procedural ring lattice (same ring pitch as
the 2048 Jerusalem plate sheet's mail), shaded by the original's blurred light and colour so folds and grime stay.
usage: python lazarus_mail.py [--preview] [--apply]
  (no flag) writes previews to _stage_lazarus/;  --apply also installs over the game sheet (backup first)."""
import os, sys, shutil
import numpy as np
from PIL import Image
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import texio

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
TEX = os.path.join(SD, "unit_models/_Units/SS_Templars/textures")
BAK = os.path.join(SD, "_backup_lazarus_2026-12-07")
STAGE = os.path.join(HERE, "_stage_lazarus")
NORM_SRC = os.path.join(TEX, "SS_standard_temp_normal.texture")    # shared with the Templars: left alone
NORM_NAME = "SS_standard_lazarus_normal.texture"
# optional Real-ESRGAN 4x of the ORIGINAL 1024 diffuse RGB (realesrgan-ncnn-vulkan -n realesrgan-x4plus -s 4); used
# instead of the Lanczos upscale when present
ESRGAN = os.path.join(STAGE, "esrgan_x4.png")
N = 2048                      # output size
PITCH = 6.5                   # ring pitch in texels at 2048 (measured on SS_pplate_jerusalem's mail)
# where mail may be (1024 coords x0,y0,x1,y1); inside them a pixel is mail by texture (busy, grey-ish, not cloth-bright)
ZONES = [(0, 0, 306, 168),        # the three mail hoods
         (726, 0, 1024, 140),     # sleeves, mail block
         (826, 140, 1024, 262),   # chausses (the plate helm at 712-826 x 165-300 stays)
         (0, 296, 1024, 1024)]    # mail shirt showing round the tabard tiles
NOT_MAIL = [(0, 49, 208, 67),     # leather headband on hoods 1-2
            (104, 0, 208, 52)]    # hood 2's cloth cap
FORCE = [(3, 3, 102, 49),         # hood 1 crown (bright, missed by the tests)
         (212, 3, 302, 58)]        # hood 3 crown


def src_image():
    p = os.path.join(BAK, "SS_standard_lazarus.texture")
    if not os.path.exists(p):
        p = os.path.join(TEX, "SS_standard_lazarus.texture")
    return texio.load(p)


def mail_mask(A):
    """bool mask at the sheet's own size"""
    lum = A[..., :3].mean(2)
    hf = np.abs(lum - nd.gaussian_filter(lum, 1.2))
    energy = nd.gaussian_filter(hf, 4)
    low = nd.gaussian_filter(lum, 4)
    mx, mn = A[..., :3].max(2), A[..., :3].min(2)
    satl = nd.gaussian_filter((mx - mn) / (mx + 1), 4)
    zone = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in ZONES:
        zone[y0:y1, x0:x1] = True
    rb = nd.gaussian_filter(A[..., 0] - A[..., 2], (1, 8))  # gold / leather bands, boots, skin: red well over blue
    m = zone & (energy > 9) & (low < 150) & (satl < 0.42)
    keep = nd.binary_dilation(rb > 30, iterations=1)
    e2 = nd.gaussian_filter(hf, 1.5)                        # smooth dark leather (sword belts): quiet inside, mail never is
    keep |= nd.binary_dilation(nd.binary_opening((e2 < 7) & (nd.gaussian_filter(lum, 1.5) < 100), iterations=1), iterations=2)
    for x0, y0, x1, y1 in NOT_MAIL:
        keep[y0:y1, x0:x1] = True
    m &= ~keep
    m = nd.binary_closing(m, iterations=3)
    lab, n = nd.label(~m)                                    # fill only small holes (dark ring gaps), not the
    sizes = nd.sum(np.ones_like(lum), lab, range(1, n + 1))  # tabards / belts / faces the mail surrounds
    m |= np.isin(lab, 1 + np.nonzero(sizes < 500)[0])
    m = nd.binary_opening(m, iterations=3)
    m &= zone & ~keep
    # the dark crunchy specks fringing the mail (under trims, round belts): grow into dark busy texels only
    m |= nd.binary_dilation(m, iterations=4) & (low < 110) & (energy > 6) & zone & ~keep & (satl < 0.55)
    for x0, y0, x1, y1 in FORCE:
        m[y0:y1, x0:x1] = True
    return m


def ring_tile(ss=8):
    """one exactly periodic tile of rings (2 pitches wide, 4 rows high; rows .81 pitch apart, every other row shifted
    half a pitch = the near-hex lattice of the Jerusalem mail). Returns (light normalised to mean 1, normal x, normal y)
    with x = right, y = down (the sheet's normal-map convention: R right, G down)."""
    P = PITCH * ss
    rs = 0.8125 * P
    tw, th = int(round(2 * P)), int(round(4 * rs))
    yy, xx = np.mgrid[0:th, 0:tw].astype(float) + 0.5
    val = np.full((th, tw), 0.05)                           # gap between rings: dark
    nxy = np.zeros((th, tw, 2))                             # gaps: flat
    R, r, ey = 0.26 * P, 0.22 * P, 1.15                     # ring radius, tube, vertical stretch
    L = np.array([-0.35, -0.55, 0.76]); L /= np.linalg.norm(L)
    H = L + np.array([0, 0, 1.0]); H /= np.linalg.norm(H)
    for j in range(-1, 5):                                  # painter's order: lower rows over upper
        cy = j * rs
        off = (P / 2) if j % 2 else 0.0
        for i in range(-2, 4):
            cx = i * P + off
            for oy in (-th, 0, th):
                for ox in (-tw, 0, tw):
                    dx, dy = xx - (cx + ox), (yy - (cy + oy)) / ey
                    d = np.hypot(dx, dy)
                    t = (d - R) / r
                    m = np.abs(t) < 1
                    if not m.any():
                        continue
                    nz = np.sqrt(np.clip(1 - t * t, 0, 1))
                    radial = t / np.maximum(d, 1e-6)
                    N_ = np.stack([dx * radial, dy * radial, nz], -1)
                    N_ /= np.linalg.norm(N_, axis=-1, keepdims=True)
                    dif = np.clip(N_ @ L, 0, 1)
                    spe = np.clip(N_ @ H, 0, 1) ** 24
                    v = 0.25 + 0.75 * dif + 0.9 * spe
                    val[m] = v[m]
                    nxy[m] = N_[..., :2][m]

    def small(a):
        return np.array(Image.fromarray(a.astype(np.float32)).resize((int(round(tw / ss)), int(round(th / ss))),
                                                                    Image.BOX)).astype(float)
    v = small(val)
    return v / v.mean(), small(nxy[..., 0]), small(nxy[..., 1])


def tiled(tile):
    reps = (N // tile.shape[0] + 1, N // tile.shape[1] + 1)
    return np.tile(tile, reps)[:N, :N]


def up2(a, s):
    """one channel to N x N (RGB and A apart: PIL premultiplies RGBA resizes)"""
    return np.array(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((N, N), Image.LANCZOS)).astype(float)


def stretched(ratio=2.5):
    """N x N bool: sheet texels under body triangles whose texel density is < 1/ratio of the mesh median, on every
    lod0 mesh drawn with SS_standard_lazarus (e.g. the hauberk hem underside: a thin strip smeared over a wide face,
    where the rings would show as giant bubbles)"""
    sys.path.insert(0, os.path.join(HERE, "unit_models"))
    from m2mesh import Mesh
    from PIL import ImageDraw
    lines = open(os.path.join(SD, "unit_models", "battle_models.modeldb"), "rb").read().decode("latin-1").split("\n")
    meshes = set()
    for k, l in enumerate(lines):
        if l.rstrip().endswith("SS_standard_lazarus.texture"):
            j = k
            while "lod0.mesh" not in lines[j]:
                j -= 1
            meshes.add(lines[j].split(" ", 1)[1].rsplit(".mesh", 1)[0] + ".mesh")
    img = Image.new("L", (N, N), 0); d = ImageDraw.Draw(img)
    for mp in sorted(meshes):
        m = Mesh(os.path.join(SD, mp))
        UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
        P = np.array(m.positions()).reshape(-1, 3)
        tris = [tr for g in m.groups for tr in g.tris if (UV[list(tr), 0] < 0.5).all()]
        dens = []                                           # texels per metre along the face's WORST direction
        for tr in tris:
            a, b, c = P[list(tr)]
            uv = UV[list(tr)] * [2 * N, N]
            e1, e2 = b - a, c - a
            x = e1 / max(np.linalg.norm(e1), 1e-12)
            nrm = np.cross(e1, e2)
            if np.linalg.norm(nrm) < 1e-12:
                dens.append(np.inf); continue
            y = np.cross(nrm / np.linalg.norm(nrm), x)
            E = np.array([[e1 @ x, e2 @ x], [e1 @ y, e2 @ y]])          # local metres
            F = np.array([uv[1] - uv[0], uv[2] - uv[0]]).T              # texels
            if abs(np.linalg.det(E)) < 1e-12:
                dens.append(np.inf); continue
            dens.append(np.linalg.svd(F @ np.linalg.inv(E), compute_uv=False).min())
        med = np.median([x for x in dens if np.isfinite(x)])
        for tr, k in zip(tris, dens):
            if k < med / ratio:
                d.polygon([tuple(q) for q in UV[list(tr)] * [2 * N, N]], fill=255, outline=255)
    return nd.binary_dilation(np.array(img) > 0, iterations=3), sorted(meshes)


def soft_mask(m1):
    mask = np.array(Image.fromarray((m1 * 255).astype(np.uint8)).resize((N, N), Image.BILINEAR)).astype(float) / 255
    return nd.gaussian_filter(mask, 1.5)


# Cross of Saint Lazarus (Wikimedia Commons "Cross_of_Saint_Lazarus.svg", viewBox 566): the shape. Colour: user
# 2026-12-07 "isnt fully green but kinda pissed colored on the fringes" -> no gold rim, solid green + darker green edge
LAZ_PTS = [(3, 173), (283, 283), (168, 3), (283, 98), (398, 3), (283, 283), (563, 173), (468, 288), (563, 403),
           (283, 283), (398, 563), (283, 468), (168, 563), (283, 283), (3, 403), (98, 283)]
LAZ_GREEN, LAZ_EDGE = (22, 108, 38), (10, 62, 20)
# 2026-12-07 user: "cleanup the sergeants breast and reuse [the Saint Lazarus cross]". Tabards in use (2048 coords):
# body_01 (the one shown first: viewer, cards) and body_02 carry a breast emblem; body_03/04 carry long crosses.
TABARDS = [(0, 592, 670, 1310), (670, 592, 1360, 1310), (0, 1310, 670, 2048), (670, 1310, 1360, 2048)]
BREAST = [(0, 592, 670, 880), (670, 592, 1360, 880)]      # where the old breast emblem sits (above the belt)
EDGE = 1.5                                                 # darker edge in texels at 2048
EMBLEM_GROW = 1.1                                          # new cross size / old emblem size (covers the old one)
WEAVE = 0.035                                              # linen thread contrast on the cleaned cloth


def lazarus_cross(size, ss=8, edge=None):
    """RGBA of the svg cross, size x size; edge = darker rim in texels (None: EDGE; 0: none - small crosses, where
    green + dark edge + field in one 4x4 DXT block turn to mush)"""
    edge = EDGE if edge is None else edge
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.polygon([(x / 566 * S, y / 566 * S) for x, y in LAZ_PTS], fill=LAZ_EDGE)
    arr = np.array(im)
    inner = nd.binary_erosion(arr[..., 3] > 0, iterations=max(1, int(round(edge * ss)))) if edge else arr[..., 3] > 0
    arr[inner, :3] = LAZ_GREEN
    rgb = np.dstack([np.array(Image.fromarray(arr[..., c]).resize((size, size), Image.BOX)) for c in range(3)])
    al = np.array(Image.fromarray(arr[..., 3]).resize((size, size), Image.BOX))
    # colour from covered texels only (RGB and A resized apart, so the edge does not darken toward black)
    cov = np.array(Image.fromarray((arr[..., 3] > 0).astype(np.uint8) * 255).resize((size, size), Image.BOX)).astype(float)
    rgb = rgb.astype(float) * 255 / np.maximum(cov, 1)[..., None]
    return np.dstack([np.clip(rgb, 0, 255), al]).astype(float)


def weave(shape, seed=7):
    """fine linen threads (vertical + horizontal), mean 1"""
    r = np.random.default_rng(seed)
    v = nd.gaussian_filter(r.standard_normal(shape), (3.5, 0.6))
    h = nd.gaussian_filter(r.standard_normal(shape), (0.6, 3.5))
    w = v / v.std() + h / h.std()
    return 1 + WEAVE * w / 2


def breast(out, mailmask):
    """erase the old breast emblems, rebuild the tabard cloth clean (its folds and broad grime, a fine linen weave
    instead of the speckle) and put the Lazarus cross on the breast"""
    lum = out.mean(2)
    mx, mn = out.max(2), out.min(2)
    sat = (mx - mn) / (mx + 1)
    green = (out[..., 1] - np.maximum(out[..., 0], out[..., 2])) > 15
    zone = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in TABARDS:
        zone[y0:y1, x0:x1] = True
    cloth = (nd.gaussian_filter(lum, 3) > 140) & (nd.gaussian_filter(sat, 3) < 0.25) & (mailmask < 0.5) & zone
    crosses = []
    for x0, y0, x1, y1 in BREAST:
        g = np.zeros(lum.shape, bool); g[y0:y1, x0:x1] = green[y0:y1, x0:x1]
        lab, n = nd.label(nd.binary_closing(g, iterations=2))
        if not n:
            continue
        big = 1 + int(np.argmax(nd.sum(np.ones_like(lum), lab, range(1, n + 1))))
        ys, xs = np.nonzero(lab == big)
        cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
        size = int(round(max(np.ptp(ys), np.ptp(xs)) * EMBLEM_GROW)) | 1
        hole = nd.binary_dilation(lab == big, iterations=10)          # the old emblem and its dark outline
        cloth |= hole
        w = (zone & ~hole & (mailmask < 0.5) & (nd.gaussian_filter(lum, 3) > 140)).astype(float)
        fill = nd.gaussian_filter(out * w[..., None], sigma=(16, 16, 0)) / np.maximum(nd.gaussian_filter(w, 16), 1e-3)[..., None]
        out[hole] = fill[hole]
        crosses.append((cx, cy, size))
    # cloth: specks out (median), then a smooth rebuild from cloth texels only (no grey from the mail next to it)
    med = np.dstack([nd.median_filter(out[..., c], size=5) for c in range(3)])
    c = cloth.astype(float)
    smooth = nd.gaussian_filter(med * c[..., None], sigma=(2.2, 2.2, 0)) / np.maximum(nd.gaussian_filter(c, 2.2), 1e-3)[..., None]
    clean = smooth * weave(lum.shape)[..., None]
    cw = nd.gaussian_filter(c, 1.0)[..., None]
    out = out * (1 - cw) + clean * cw
    lum = out.mean(2)
    shade = np.clip(nd.gaussian_filter(lum, 4) / np.maximum(nd.gaussian_filter(lum, 24), 1), 0.8, 1.08)
    for cx, cy, size in crosses:
        cr = lazarus_cross(size)
        oy, ox = int(round(cy - size / 2)), int(round(cx - size / 2))
        reg = out[oy:oy + size, ox:ox + size]
        a = cr[..., 3:4] / 255
        reg[:] = reg * (1 - a) + cr[..., :3] * shade[oy:oy + size, ox:ox + size, None] * a
        print("breast cross at", (int(cx), int(cy)), "size", size)
    return out


def build():
    img, hdr = src_image()
    A = np.array(img).astype(float)
    m1 = mail_mask(A)
    up = np.dstack([up2(A[..., c], N) for c in range(3)])
    if os.path.exists(ESRGAN):                              # a learned 4x upscale of the original RGB, if present
        e = Image.open(ESRGAN).convert("RGB")
        assert e.size[0] == e.size[1] and e.size[0] >= N, e.size
        up = np.array(e.resize((N, N), Image.LANCZOS)).astype(float)
        print("diffuse base: Real-ESRGAN upscale", os.path.basename(ESRGAN))
    alpha = up2(A[..., 3], N)
    s = N / A.shape[0]
    # original light + colour, blurred past the static (sigma ~3 texels at 1024)
    base = nd.gaussian_filter(up, sigma=(3 * s, 3 * s, 0))
    lumb = base.mean(2, keepdims=True)
    tint = base / np.maximum(lumb, 1)
    tint = 1 + (tint - 1) * 0.45                            # keep some of the warm grime, drop the yellow speckle
    grey = np.clip(lumb * 1.05, 18, 150)
    rings = tiled(ring_tile()[0])
    mail = np.clip(grey * tint * rings[..., None], 0, 255)
    mask = soft_mask(m1)[..., None]
    out = up * (1 - mask) + mail * mask
    # faces that magnify the sheet ~8x (the shin band): any detail there turns into blobs, so only the blurred tone
    st = nd.gaussian_filter(STRETCH.astype(float), 2)[..., None]
    out = out * (1 - st) + base * 0.95 * st
    out = breast(out, mask[..., 0])
    res = Image.fromarray(np.dstack([np.clip(out, 0, 255), alpha]).astype(np.uint8), "RGBA")
    return res, hdr, m1


def build_normal(m1, strength=0.55):
    """Lazarite copy of SS_standard_temp_normal at N: the mail gets ring bumps over the original's smoothed folds,
    and its alpha (gloss speckle) follows the ring highlights instead of the static. The rest is upscaled."""
    img, hdr = texio.load(NORM_SRC)
    A = np.array(img).astype(float)
    up = np.dstack([up2(A[..., c], N) for c in range(4)])
    s = N / A.shape[0]
    base = nd.gaussian_filter(up[..., :2], sigma=(3 * s, 3 * s, 0)) / 127.5 - 1      # folds: x right, y down
    val, rx, ry = ring_tile()
    nx = base[..., 0] + strength * tiled(rx)
    ny = base[..., 1] + strength * tiled(ry)
    nz = np.sqrt(np.clip(1 - np.minimum(nx * nx + ny * ny, 0.95), 0.05, 1))
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    mailn = np.dstack([nx / ln, ny / ln, nz / ln]) * 127.5 + 127.5
    gloss = nd.gaussian_filter(up[..., 3], 3 * s) * np.clip(tiled(val), 0, 2.5) ** 1.5
    mask = soft_mask(m1)[..., None]
    out = up.copy()
    out[..., :3] = up[..., :3] * (1 - mask) + mailn * mask
    out[..., 3] = up[..., 3] * (1 - mask[..., 0]) + np.clip(gloss, 0, 200) * mask[..., 0]
    st = nd.gaussian_filter(STRETCH.astype(float), 2)[..., None]            # magnified faces: smooth folds only
    out = out * (1 - st) + nd.gaussian_filter(up, sigma=(3 * s, 3 * s, 0)) * st
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA"), hdr


def repoint_modeldb():
    """every model drawn with SS_standard_lazarus gets the Lazarite normal map (the Templars keep theirs)"""
    p = os.path.join(SD, "unit_models", "battle_models.modeldb")
    b = os.path.join(BAK, "battle_models.modeldb")
    if not os.path.exists(b):
        shutil.copy2(p, b)
    lines = open(p, "rb").read().split(b"\n")
    n = 0
    for k in range(len(lines) - 1):
        if lines[k].rstrip().endswith(b"SS_standard_lazarus.texture"):
            nl = lines[k + 1]
            if b"SS_standard_temp_normal.texture" in nl:
                path = nl.strip().split(b" ", 1)[1]
                new = path.replace(b"SS_standard_temp_normal.texture", NORM_NAME.encode())
                lines[k + 1] = nl.replace(b"%d %s" % (len(path), path), b"%d %s" % (len(new), new))
                n += 1
    open(p, "wb").write(b"\n".join(lines))
    return n


STRETCH = None


def main():
    global STRETCH
    os.makedirs(STAGE, exist_ok=True)
    STRETCH, meshes = stretched()
    print("stretch check on", len(meshes), "meshes:", [os.path.basename(x) for x in meshes], "share", round(STRETCH.mean(), 4))
    res, hdr, m1 = build()
    res.convert("RGB").save(os.path.join(STAGE, "std_lazarus_2048.png"))
    o = np.array(src_image()[0].convert("RGB")).astype(float)
    o[m1] = o[m1] * 0.4 + np.array([255, 0, 255]) * 0.6
    Image.fromarray(o.astype(np.uint8)).save(os.path.join(STAGE, "mask.png"))
    texio.save(os.path.join(STAGE, "SS_standard_lazarus.texture"), res, hdr)
    nimg, nhdr = build_normal(m1)
    nimg.convert("RGB").save(os.path.join(STAGE, "normal_2048.png"))
    nimg.getchannel("A").save(os.path.join(STAGE, "normal_alpha_2048.png"))
    texio.save(os.path.join(STAGE, NORM_NAME), nimg, nhdr)
    print("staged", STAGE)
    if "--apply" in sys.argv:
        os.makedirs(BAK, exist_ok=True)
        b = os.path.join(BAK, "SS_standard_lazarus.texture")
        if not os.path.exists(b):
            shutil.copy2(os.path.join(TEX, "SS_standard_lazarus.texture"), b)
        for f in ("SS_standard_lazarus.texture", NORM_NAME):
            shutil.copy2(os.path.join(STAGE, f), os.path.join(TEX, f))
        print("installed; modeldb normal lines repointed:", repoint_modeldb())


if __name__ == "__main__":
    main()
