"""ME plan 2: unit cards and previews rendered from the staged gun models (u<0.5 body / u>=0.5 attachment rule).
usage: python guns_cards.py <stage_dir> [--previews model ...]
- card_image(entry, stage) -> 48x64 RGBA: one soldier, front three-quarter view, transparent background, primary weapon
- previews: unit_models/texpreview.render (back / side / three-quarter) of the named models into <stage>/previews/"""
import os, sys, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "unit_models")]
import guns_mesh
import texio
import modeldb as mdb

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


def resolve(stage, rel):
    p = os.path.join(stage, "files", *rel.split("/"))
    return p if os.path.exists(p) else os.path.join(SD, *rel.split("/"))


def staged_entries(stage):
    body = open(os.path.join(stage, "modeldb_entries.txt"), encoding="latin-1", newline="").read()
    live = open(os.path.join(SD, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
    E = mdb.parse(live)[2]
    return {e["name"]: e for e in mdb.parse(live[:E[0]["span"][0]] + body)[2]}


def _sampler(body, att):
    B = np.asarray(body.convert("RGB")).astype(np.float32); A = np.asarray(att.convert("RGB")).astype(np.float32)

    def f(u, v):
        T, x = (B, 2 * u) if u < 0.5 else (A, 2 * u - 1)
        H, W = T.shape[:2]
        return T[int(np.clip(v * H, 0, H - 1)), int(np.clip(x * W, 0, W - 1))]
    return f


WEAPON = ("primaryactive", "secondaryactive")
BODY_DEG = -30.0        # front three-quarter view of the body
GUN_ANGLE = -40.0       # PIL rotate: stock low right, muzzle high left
GUN_LEN = 0.74          # longest gun drawn, as a fraction of the body height
ARM_CUT = 0.57          # half-width of the kept body column, in hip widths (cuts the T-pose arms at the shoulder)
CHEST = 0.46            # gun centre, as a fraction of the body height from the top


def _yaw(P, deg):
    a = np.radians(deg)
    return P @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]).T


def _tris(m, want):
    """body: every group but the weapons; gun: the primary weapon only. One variant per category, as the game shows."""
    out, seen = [], set()
    for g in m.groups:
        c = g.cat.lower()
        if len(g.tris) <= 1 or c in seen or (want == "body") == c.startswith(WEAPON) \
                or (want == "gun" and not c.startswith("primaryactive")):
            continue
        seen.add(c); out += g.tris
    return out


def _paint(Q, UV, tris, smp, sc, size):
    """painter's render of the view-space points Q (x right, y up, z depth), centred on the tris' bbox, sc px/unit"""
    vs = sorted({i for t in tris for i in t}); c = (Q[vs].min(0) + Q[vs].max(0)) / 2
    im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for t in sorted(tris, key=lambda t: -Q[list(t), 2].mean()):
        pts = Q[list(t)]; n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); ln = np.linalg.norm(n)
        sh = 0.55 + 0.45 * abs(n[2] / ln) if ln > 0 else 0.7
        col = np.mean([smp(*(UV[t[0]] + (UV[t[1]] - UV[t[0]]) * a1 + (UV[t[2]] - UV[t[0]]) * b1))
                       for a1, b1 in ((1 / 3, 1 / 3), (0.6, 0.2), (0.2, 0.6))], 0)
        d.polygon([((p[0] - c[0]) * sc + size[0] / 2, size[1] / 2 - (p[1] - c[1]) * sc) for p in pts],
                  fill=tuple(int(x * sh) for x in col) + (255,))
    return im


def _armless(im):
    """keep the column ARM_CUT hip widths either side of the hip centre; the hip band is 50-58% down the body"""
    A = np.asarray(im)[:, :, 3] > 0
    rows = np.where(A.any(1))[0]; y0, y1 = rows[0], rows[-1]
    band = A[y0 + int(0.50 * (y1 - y0)):y0 + int(0.58 * (y1 - y0)) + 1]
    cols = np.where(band.any(0))[0]
    cx, hw = (cols[0] + cols[-1]) / 2, (cols[-1] - cols[0] + 1) * ARM_CUT
    a = np.asarray(im).copy()
    a[:, :max(0, int(cx - hw))] = 0; a[:, int(cx + hw) + 1:] = 0
    return Image.fromarray(a), cx


def _gun_only(P, tris, gap=0.03):
    """the gun's own pieces: the biggest connected piece plus every piece within gap of it (drops pelvis-bound
    flasks and match cords that some donors keep in the weapon group)"""
    key = {}
    parent = list(range(len(P)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for t in tris:
        for i in t:
            j = key.setdefault(tuple(np.round(P[i], 4)), i)
            parent[find(i)] = find(j)
        parent[find(t[1])] = find(t[0]); parent[find(t[2])] = find(t[0])
    parts = {}
    for t in tris:
        parts.setdefault(find(t[0]), []).append(t)
    box = lambda ts: (lambda V: (V.min(0), V.max(0)))(P[sorted({i for t in ts for i in t})])
    parts = sorted(parts.values(), key=len, reverse=True)
    keep, lo_hi = parts[0][:], box(parts[0])
    rest, grown = parts[1:], True
    while grown:
        grown = False
        for p in rest[:]:
            lo, hi = box(p)
            if np.all(lo <= lo_hi[1] + gap) and np.all(hi >= lo_hi[0] - gap):
                keep += p; rest.remove(p); grown = True
                lo_hi = (np.minimum(lo_hi[0], lo), np.maximum(lo_hi[1], hi))
    return keep


def _gun(m, P, UV, smp, sc, max_len):
    """the primary weapon in profile (viewed along its thinnest principal axis), stock right and below the barrel,
    at most max_len px long, turned to GUN_ANGLE and cropped"""
    tris = _gun_only(P, _tris(m, "gun"))
    vs = sorted({i for t in tris for i in t}); G = P[vs]
    w, v = np.linalg.eigh(np.cov((G - G.mean(0)).T))
    Q = (P - G.mean(0)) @ v[:, [2, 1, 0]]               # x = long axis, y = middle axis, z = depth
    ext = Q[vs].max(0) - Q[vs].min(0)
    sc = min(sc, max_len / ext[0])
    im = _paint(Q, UV, tris, smp, sc, (int(ext[0] * sc) + 8, int(ext[1] * sc) + 8))
    im = im.crop(im.getbbox())
    a = np.asarray(im)[:, :, 3] > 0; q = max(1, a.shape[1] // 4)
    if a[:, :q].sum() > a[:, -q:].sum():                 # the heavier end is the stock: put it on the right
        im = im.transpose(Image.FLIP_LEFT_RIGHT); a = a[:, ::-1]
    rows = np.arange(a.shape[0])[:, None]
    if (a[:, -q:] * rows).sum() / a[:, -q:].sum() < (a[:, :q] * rows).sum() / max(1, a[:, :q].sum()):
        im = im.transpose(Image.FLIP_TOP_BOTTOM)          # the stock drops below the barrel line
    im = im.rotate(GUN_ANGLE, Image.BICUBIC, expand=True)
    return im.crop(im.getbbox())


def _small(canvas):
    card = Image.merge("RGBA", [ch.resize((48, 64), Image.LANCZOS) for ch in canvas.split()])
    return card.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=1))


def card_layers(entry, stage, size=384):
    """(body, gun, card) 48x64: the weapon-less body cut at the shoulders, the gun across the chest, gun over body"""
    m = guns_mesh.Mesh(resolve(stage, entry["lods"][0][0]))
    P = m.positions().astype(float); UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    smp = _sampler(texio.load(resolve(stage, entry["tex"][0][1]))[0], texio.load(resolve(stage, entry["att"][0][1]))[0])
    tris = _tris(m, "body")
    Q = _yaw(P, BODY_DEG)
    vs = sorted({i for t in tris for i in t}); sc = size / (max((Q[vs].max(0) - Q[vs].min(0))[:2]) * 1.05)
    body, cx = _armless(_paint(Q, UV, tris, smp, sc, (size, size)))
    x0, y0, x1, y1 = body.getbbox(); h = y1 - y0
    H = h * 1.04; W = H * 3 / 4
    box = (round(cx - W / 2), round((y0 + y1) / 2 - H / 2), round(cx + W / 2), round((y0 + y1) / 2 + H / 2))
    layer = lambda: Image.new("RGBA", (box[2] - box[0], box[3] - box[1]), (0, 0, 0, 0))
    B = layer(); B.alpha_composite(body, (-box[0], -box[1]))
    gun = _gun(m, P, UV, smp, sc, GUN_LEN * h)
    G = layer()
    G.alpha_composite(gun, (round(cx - box[0] - gun.width / 2), round(y0 + CHEST * h - box[1] - gun.height / 2)))
    C = B.copy(); C.alpha_composite(G)
    return _small(B), _small(G), _small(C)


def card_image(entry, stage):
    """48x64 card: the soldier without his T-pose arms, his gun laid across the chest (user 2026-11-25)"""
    return card_layers(entry, stage)[2]


def previews(stage, names):
    import texpreview
    texpreview.Mesh = guns_mesh.Mesh
    E = staged_entries(stage)
    out = os.path.join(stage, "previews"); os.makedirs(out, exist_ok=True)
    for n in names:
        e = E[n]
        args = [resolve(stage, e["lods"][0][0]), resolve(stage, e["tex"][0][1]), resolve(stage, e["att"][0][1])]
        texpreview.render(*args, os.path.join(out, f"{n}_primary.png"), mode="primary", size=360)
        if not n.endswith("crew") and "_crew_" not in n:
            texpreview.render(*args, os.path.join(out, f"{n}_secondary.png"), mode="secondary", size=360)
        print("preview", n)


def sheet(stage):
    """previews/cards_sheet.png: every staged unit card at 3x with its display name, on a mid-grey ground."""
    import json
    U = json.load(open(os.path.join(stage, "units.json"), encoding="utf-8"))["units"]
    cells = []
    for u in U:
        p = os.path.join(stage, "files", "ui", "units", u["faction"], f"#{u['dictionary']}.tga")
        if os.path.exists(p):
            cells.append((u["name"], Image.open(p).convert("RGBA").resize((144, 192), Image.NEAREST)))
    cols = 8
    W, H = 180, 230
    im = Image.new("RGBA", (cols * W, ((len(cells) + cols - 1) // cols) * H), (96, 100, 108, 255))
    d = ImageDraw.Draw(im)
    for i, (n, c) in enumerate(cells):
        x, y = (i % cols) * W, (i // cols) * H
        im.alpha_composite(c, (x + 18, y + 6))
        d.text((x + 4, y + 204), n[:28], fill=(255, 255, 255, 255))
    out = os.path.join(stage, "previews"); os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, "cards_sheet.png"))
    print("sheet", len(cells), "cards")


if __name__ == "__main__":
    st = os.path.abspath(sys.argv[1])
    if "--sheet" in sys.argv:
        sheet(st)
    if "--previews" in sys.argv:
        previews(st, sys.argv[sys.argv.index("--previews") + 1:])
