"""Border styles for the faction banners (2026-11-17). Every style returns the same parts for a frame whose bands have
the requested lengths: ink masks 0..1 for the 4 corners and 4 bands, plus the band thicknesses bh (top/bottom) and bv
(left/right), all in the style's own pixels. faction_flags_prep.frame() scales, recolours and assembles them.
  rohan      - Rohan's own knotwork (from the Rohan flag image): its 4 real corners + 4 full bands
  fence      - Ostell 1848 typographic frame 143: iron fence of outward spikes (right band missing on the sheet: mirrored)
  scroll     - Ostell frame (page 4 outer): ornate scrollwork with spikes
  floral     - Ostell frame 126: floral chain with rose corners
  meander    - drawn: Greek key (running meander) between two rules, square-key corners
  wolftooth  - drawn: a row of diamonds (opposed triangles) between two rules, diamond-in-square corners
  wavedots   - the user's bandana 1: outer dots + wave + inner dots (its "simple outside frame")
  leafvine   - the user's bandana 2: outermost leaf vine
  scrollring - the user's bandana 2: innermost scroll ring with wreath corners
  dotwave / dotzigzag / dotbraid - drawn along the frame's path: dots, a bold motif, dots (bandana-1 proportions)
Ostell source: https://commons.wikimedia.org/wiki/File:Typographic_frames_-_Ostell_1848.svg (public domain),
rendered at 3840 px to flag_sources/borders_src/ostell_frames.png."""
import os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "flag_sources")
_cache = {}


def _stretch(band, length, axis):
    """band to `length` along its length: repeated when much too short (every other copy mirrored, so each join meets
    its own reflection - seamless), then the remainder stretched. The Ostell pages are portrait: their top bands are
    ~590 px for flags that need ~1800 (a plain stretch smeared them 3x)"""
    L = band.shape[1] if axis == 1 else band.shape[0]
    n = max(1, round(length / L))
    if n > 1:
        flip = band[:, ::-1] if axis == 1 else band[::-1]
        band = np.concatenate([band if k % 2 == 0 else flip for k in range(n)], axis=axis)
    im = Image.fromarray((np.clip(band, 0, 1) * 255).astype(np.uint8))
    size = (length, band.shape[0]) if axis == 1 else (band.shape[1], length)
    return np.asarray(im.resize(size, Image.LANCZOS)) / 255.0


def _from_mask(m, box, bh, bv, mirror_right=False):
    """parts cut from a full frame drawn in mask m inside box (x0,y0,x1,y1)"""
    x0, y0, x1, y1 = box
    p = dict(bh=bh, bv=bv,
             tl=m[y0:y0 + bh, x0:x0 + bv], tr=m[y0:y0 + bh, x1 - bv:x1],
             bl=m[y1 - bh:y1, x0:x0 + bv], br=m[y1 - bh:y1, x1 - bv:x1],
             top=m[y0:y0 + bh, x0 + bv:x1 - bv], bottom=m[y1 - bh:y1, x0 + bv:x1 - bv],
             left=m[y0 + bh:y1 - bh, x0:x0 + bv], right=m[y0 + bh:y1 - bh, x1 - bv:x1])
    if mirror_right:
        p.update(tr=p["tl"][:, ::-1], br=p["bl"][:, ::-1], right=p["left"][:, ::-1])
    return p


def _stretched(p):
    def parts(len_h, len_v):
        return dict(bh=p["bh"], bv=p["bv"], tl=p["tl"], tr=p["tr"], bl=p["bl"], br=p["br"],
                    top=_stretch(p["top"], len_h, 1), bottom=_stretch(p["bottom"], len_h, 1),
                    left=_stretch(p["left"], len_v, 0), right=_stretch(p["right"], len_v, 0))
    return parts


def _rohan():
    a = np.asarray(Image.open(os.path.join(SRC, "factions_src", "rohan.img")).convert("RGB")).astype(np.float32)
    H, W, _ = a.shape
    g, r = np.array([74, 108, 49.]), np.array([134, 29, 36.])
    m = np.clip(np.linalg.norm(a - g, axis=2) / np.linalg.norm(r - g), 0, 1)
    o, i = 18, 67                                   # knot band = 18..66 px in from every edge
    return _from_mask(m, (o, o, W - o, H - o), i - o, i - o)


def _ostell():
    if "ostell" not in _cache:
        im = Image.open(os.path.join(SRC, "borders_src", "ostell_frames.png")).convert("L")
        d = ImageDraw.Draw(im)
        for box in ((1138, 66, 1184, 90), (3384, 64, 3426, 92)):      # page numbers "143." and "126."
            d.rectangle(box, fill=255)
        _cache["ostell"] = 1 - np.asarray(im).astype(np.float32) / 255
    return _cache["ostell"]


def _ink_box(m, x0, x1):
    rows = np.nonzero(m[:, x0:x1].mean(1) > 0.003)[0]
    return x0, rows.min(), x1, rows.max() + 1


def _ostell_style(x0, x1, bh, bv, mirror_right=False):
    m = _ostell()
    return _from_mask(m, _ink_box(m, x0, x1), bh, bv, mirror_right)


# ---------------- the user's bandanas (2026-11-17) ----------------
# bandana1.jpg 6000 px, white ink on black (bg 32): "the simple outside frame" = outer dots, wave, inner dots, rows 0-300
# bandana2.jpg 5000 px, cream ink on grey (bg 86): outermost leaf vine (rows 90-295) and the innermost scroll ring with
# wreath corners (rows 1030-1355)
BANDANAS = {"wavedots": ("bandana1.jpg", 32, 255, (0, 0, 6000, 6000), 300),
            "leafvine": ("bandana2.jpg", 86, 220, (90, 90, 4910, 4910), 205),
            "scrollring": ("bandana2.jpg", 86, 220, (1030, 1030, 3970, 3970), 325)}


def _bandana(name):
    f, bg, ink, box, b = BANDANAS[name]
    key = "img_" + f
    if key not in _cache:
        _cache[key] = np.asarray(Image.open(os.path.join(SRC, "borders_src", f)).convert("L")).astype(np.float32)
    m = np.clip((_cache[key] - bg) / (ink - bg), 0, 1)
    return _from_mask(m, box, b, b)


# ---------------- drawn styles ----------------
SS = 4                     # supersampling for the drawn styles


def _canvas(w, h):
    im = Image.new("L", (w * SS, h * SS), 0)
    return im, ImageDraw.Draw(im)


def _done(im, w, h):
    return np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0


def _meander_band(length, h=60):
    """running Greek key along a horizontal band of height h (outer edge = top), period ~h"""
    im, d = _canvas(length, h)
    u = h / 7.0                                     # grid unit
    n = max(1, round(length / (6 * u))); P = length / n
    lw = max(1, round(0.62 * u * SS))
    L = lambda pts: d.line([(x * SS, y * SS) for x, y in pts], fill=255, width=lw, joint="curve")
    L([(0, 0.6 * u), (length, 0.6 * u)]); L([(0, 6.4 * u), (length, 6.4 * u)])          # the two rules
    for k in range(n):
        x = k * P; s = P / 6.0                       # horizontal unit inside one period
        L([(x, 5.2 * u), (x, 1.8 * u), (x + 4 * s, 1.8 * u), (x + 4 * s, 4.2 * u), (x + 2 * s, 4.2 * u), (x + 2 * s, 3.0 * u)])
        L([(x, 5.2 * u), (x + P, 5.2 * u)])
    return _done(im, length, h)


def _meander_corner(h=60):
    im, d = _canvas(h, h)
    u = h / 7.0; lw = max(1, round(0.62 * u * SS))
    R = lambda a, b: d.rectangle([a * u * SS, a * u * SS, b * u * SS, b * u * SS], outline=255, width=lw)
    R(0.6, 6.4); R(1.8, 5.2); R(3.0, 4.0)
    return _done(im, h, h)


def _wolftooth_band(length, h=60):
    """a row of diamonds (two rows of opposed triangles) between two rules"""
    im, d = _canvas(length, h)
    u = h / 7.0
    n = max(1, round(length / (5 * u))); P = length / n
    lw = max(1, round(0.55 * u * SS))
    d.line([(0, 0.6 * u * SS), (length * SS, 0.6 * u * SS)], fill=255, width=lw)
    d.line([(0, 6.4 * u * SS), (length * SS, 6.4 * u * SS)], fill=255, width=lw)
    for k in range(n):
        x = k * P
        d.polygon([((x + P / 2) * SS, 1.6 * u * SS), ((x + P * 0.9) * SS, 3.5 * u * SS), ((x + P / 2) * SS, 5.4 * u * SS),
                   ((x + P * 0.1) * SS, 3.5 * u * SS)], fill=255)
        d.polygon([(x * SS, 1.6 * u * SS), ((x + P * 0.18) * SS, 1.6 * u * SS), (x * SS, 2.6 * u * SS)], fill=255)
        d.polygon([(x * SS, 5.4 * u * SS), ((x + P * 0.18) * SS, 5.4 * u * SS), (x * SS, 4.4 * u * SS)], fill=255)
    return _done(im, length, h)


def _wolftooth_corner(h=60):
    im, d = _canvas(h, h)
    u = h / 7.0; lw = max(1, round(0.55 * u * SS))
    d.rectangle([0.6 * u * SS, 0.6 * u * SS, 6.4 * u * SS, 6.4 * u * SS], outline=255, width=lw)
    c = 3.5 * u * SS
    d.polygon([(c, 1.6 * u * SS), (5.4 * u * SS, c), (c, 5.4 * u * SS), (1.6 * u * SS, c)], fill=255)
    return _done(im, h, h)


def _drawn(band_fn, corner_fn, h=60):
    def parts(len_h, len_v):
        top = band_fn(len_h, h); side = band_fn(len_v, h).T          # transposed: outer edge = left
        c = corner_fn(h)
        return dict(bh=h, bv=h, tl=c, tr=c[:, ::-1], bl=c[::-1], br=c[::-1, ::-1],
                    top=top, bottom=top[::-1], left=side, right=side[:, ::-1])
    return parts


def style(name):
    """-> parts(len_h, len_v): the frame's parts for bands of those lengths (style pixels)"""
    if name not in _cache:
        if name == "rohan":
            _cache[name] = _stretched(_rohan())
        elif name == "fence":      # measured 2026-11-17: band art rows 87-153 / 1060-1126, left band cols 0-69
            _cache[name] = _stretched(_from_mask(_ostell(), (797, 87, 1449, 1126), 66, 69, mirror_right=True))
        elif name == "scroll":     # rows 77-207 / 1004-1135, cols 0-137 / 1-135 in from the page sides
            _cache[name] = _stretched(_from_mask(_ostell(), (2291, 77, 3007, 1135), 130, 136))
        elif name == "floral":     # rows 94-162 / 1068-1137 (after erasing "126."), cols 3-73 / 1-69
            _cache[name] = _stretched(_from_mask(_ostell(), (3038, 94, 3767, 1137), 69, 70))
        elif name in ("wavedots", "leafvine", "scrollring"):
            _cache[name] = _stretched(_bandana(name))
        elif name == "meander":
            _cache[name] = _drawn(_meander_band, _meander_corner)
        elif name == "wolftooth":
            _cache[name] = _drawn(_wolftooth_band, _wolftooth_corner)
        else:
            raise KeyError(name)
    return _cache[name]


# ---------------- drawn along the frame's own path (2026-11-17) ----------------
# user: the bandana frames were "just too complex ... cant just python generate similar ones?" - so simple bold
# bandana-style borders drawn directly at the cloth's size: a row of dots, a motif line, a row of dots, each following
# a rounded rectangle so they turn the corners smoothly (like the bandana's own wave). Proportions from bandana 1:
# lanes at 0.2 / 0.5 / 0.84 of the band, dots r 0.085 every 0.27, stroke 0.1, motif amplitude 0.12, wavelength 0.36.
PATH_STYLES = {"dotwave": "wave", "dotzigzag": "zigzag", "dotbraid": "braid"}


def _rrect(x0, y0, x1, y1, r, step=0.5):
    """dense points + inward normals along a rounded rectangle (clockwise from the top-left arc's end)"""
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts, nrm = [], []
    def line(a, b, n):
        L = np.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(L / step))
        for t in np.arange(k) / k:
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)); nrm.append(n)
    def arc(cx, cy, a0, a1):
        k = max(2, int(abs(a1 - a0) * r / step))
        for t in np.arange(k) / k:
            a = a0 + (a1 - a0) * t
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a))); nrm.append((-np.cos(a), -np.sin(a)))
    line((x0 + r, y0), (x1 - r, y0), (0, 1)); arc(x1 - r, y0 + r, -np.pi / 2, 0)
    line((x1, y0 + r), (x1, y1 - r), (-1, 0)); arc(x1 - r, y1 - r, 0, np.pi / 2)
    line((x1 - r, y1), (x0 + r, y1), (0, -1)); arc(x0 + r, y1 - r, np.pi / 2, np.pi)
    line((x0, y1 - r), (x0, y0 + r), (1, 0)); arc(x0 + r, y0 + r, np.pi, 1.5 * np.pi)
    P, N = np.array(pts), np.array(nrm)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T))])
    return P, N, s[:-1], s[-1]


def path_frame_mask(w, h, B, motif):
    """mask (h, w) of a dots / motif / dots band B px wide running round the edge of a w x h rectangle"""
    S = 4; W, H, b = w * S, h * S, B * S
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    lane = lambda f: _rrect(f * b, f * b, W - f * b, H - f * b, max(0.0, 0.55 * b - f * b) + 0.25 * b)
    rd = 0.085 * b
    for f in (0.2, 0.84):                                         # the two rows of dots
        P, N, s, L = lane(f)
        n = max(4, round(L / (0.27 * b)))
        for k in range(n):
            i = int(np.searchsorted(s, k * L / n)) % len(P)
            x, y = P[i]; d.ellipse([x - rd, y - rd, x + rd, y + rd], fill=255)
    P, N, s, L = lane(0.5)
    nw = max(4, round(L / (0.36 * b))); ph = 2 * np.pi * nw * s / L
    A, lw = 0.12 * b, max(1, round(0.1 * b))
    if motif == "zigzag":
        waves = [2 / np.pi * np.arcsin(np.sin(ph))]
    elif motif == "braid":
        waves = [np.sin(ph), np.sin(ph + np.pi)]
    else:
        waves = [np.sin(ph)]
    for wv in waves:
        Q = P + N * (A * wv)[:, None]
        d.line([tuple(q) for q in np.vstack([Q, Q[:1]])], fill=255, width=lw, joint="curve")
    return np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0


def _metal(band):
    r, g, b = band
    return (225, 226, 232) if (r > 120 and g > 100 and b < 0.7 * g) else (218, 178, 84)   # silver on gold-ish bands


def framed(render_inner, w, h, name, metal="auto", thick=0.075, band_dark=0.6, bold=0):
    """a w x h RGBA flag with a `name` border INSIDE that size: render_inner(wi, hi) draws the flag art for the space
    within the frame; the band is the art's own edge colour darkened, ink and inner rule in `metal` ("auto": gold,
    silver on yellowish bands). -> (image, band colour)"""
    bh0, bv0 = band_size(name) if name not in PATH_STYLES else (100, 100)
    T = max(6, round(thick * h)); rule = max(2, round(T * 8 / 57))
    sc = (T - rule) / max(bh0, bv0)
    th, tv = max(2, round(bh0 * sc)), max(2, round(bv0 * sc))
    wi, hi = w - 2 * (tv + rule), h - 2 * (th + rule)
    inner = render_inner(wi, hi).convert("RGBA")
    a = np.asarray(inner).astype(np.float32)
    edge = np.concatenate([a[0, :, :3], a[-1, :, :3], a[:, 0, :3], a[:, -1, :3]])
    q = (edge // 16).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
    top2 = [v[i] for i in np.argsort(-cnt)[:2] if cnt[i] >= 0.25 * cnt.max()]
    cols = [edge[np.all(q == c, axis=1)].mean(0) for c in top2]
    band = min(cols, key=lambda c: c @ np.array([0.3, 0.59, 0.11])) * band_dark     # the darker of the 2 main edge colours
    metal = _metal(band) if metal == "auto" else metal
    if name in PATH_STYLES:
        mask = path_frame_mask(w, h, th, PATH_STYLES[name]).copy()
        mask[th:h - th, tv:w - tv] = 1.0                                       # the inner rule
        return _compose_frame(mask, inner, band, metal, w, h, th, tv, rule, wi, hi)
    Wu, Hu = max(2 * bv0 + 1, round(w / sc)), max(2 * bh0 + 1, round(h / sc))
    p = style(name)(Wu - 2 * bv0, Hu - 2 * bh0)
    m = np.zeros((Hu, Wu)); bh, bv = bh0, bv0
    m[:bh, bv:Wu - bv] = p["top"]; m[Hu - bh:, bv:Wu - bv] = p["bottom"]
    m[bh:Hu - bh, :bv] = p["left"]; m[bh:Hu - bh, Wu - bv:] = p["right"]
    m[:bh, :bv] = p["tl"]; m[:bh, Wu - bv:] = p["tr"]; m[Hu - bh:, :bv] = p["bl"]; m[Hu - bh:, Wu - bv:] = p["br"]
    mim = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS)
    if bold:   # thicken the strokes by ~bold px each side: thin lines alias into "crunch" on small cloths
        from PIL import ImageFilter
        mim = mim.filter(ImageFilter.MaxFilter(2 * bold + 1)).filter(ImageFilter.GaussianBlur(0.6))
    mask = np.asarray(mim) / 255.0
    mask = mask.copy(); mask[th:h - th, tv:w - tv] = 1.0                       # the inner rule
    return _compose_frame(mask, inner, band, metal, w, h, th, tv, rule, wi, hi)


def _compose_frame(mask, inner, band, metal, w, h, th, tv, rule, wi, hi):
    out = np.empty((h, w, 3), np.float32); out[:] = band
    out = out * (1 - mask[..., None]) + np.array(metal, np.float32) * mask[..., None]
    rgba = np.dstack([np.clip(out, 0, 255), np.full((h, w), 255.0)]).astype(np.uint8)
    rgba[th + rule:th + rule + hi, tv + rule:tv + rule + wi] = np.asarray(inner)
    return Image.fromarray(rgba, "RGBA"), tuple(int(x) for x in band)


def band_size(name):
    p = style(name)(200, 200)
    return p["bh"], p["bv"]
