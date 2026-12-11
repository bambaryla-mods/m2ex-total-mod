"""Flag art for the flag-bearer officers (2026-11-17, reworked after the user's first look the same day).
Rules from the user: every flag is a plain rectangle (the knight captain alone gets the Lithuanian outline of the Pogon
banner, cut in build_officer_flags.py); no flags with words; no symbol may be cut off near the pole.
So nothing is cover-cropped any more: render(key, w, h) fits the WHOLE flag into w x h (hoist on the left) and fills
the rest by extending the flag's own edge stripes; a coat of arms is placed whole on its field at any aspect; a strip
at the hoist is kept clear (part of it wraps the pole).
usage: python officer_flags_compose.py <source dir> <out dir> [--sheet contact.png]
  -> <out dir>/<key>.png (flag: rectangle, hoist left; arms: the shield alone, transparent) + manifest.json"""
import sys, os, csv, json
from collections import Counter
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

# arms whose sampled field picked up the cartouche instead of the shield's tincture
FIELD_OVERRIDE = {"woj_poznanskie": (190, 24, 30), "woj_sandomierskie": (30, 50, 140), "woj_czernihowskie": (190, 40, 24), "santiago": (236, 236, 236)}   # the Santiago cross has no shield of its own: white field
HOIST = 0.07      # share of the width kept clear at the pole
ARMS_H = 0.80     # arms height / field height (at most ARMS_W of the free width)
ARMS_W = 0.80


def field_of_arms(im):
    """the shield's field tincture: the most common colour at points inside the shield away from the centre charge"""
    box = im.getbbox()
    bw, bh = box[2] - box[0], box[3] - box[1]
    c = Counter()
    for fx, fy in [(0.22, 0.25), (0.78, 0.25), (0.2, 0.45), (0.8, 0.45), (0.3, 0.7), (0.7, 0.7), (0.5, 0.88)]:
        for dx in (-3, 0, 3):
            r, g, b, a = im.getpixel((int(box[0] + bw * fx) + dx, int(box[1] + bh * fy)))
            if a > 200:
                c[(r // 24 * 24 + 12, g // 24 * 24 + 12, b // 24 * 24 + 12)] += 1
    return c.most_common(1)[0][0] if c else (180, 20, 30)


def rect_flag(im):
    """a shaped flag (swallowtail, notch) -> rectangle: each row's cut-out is filled with that row's outermost colour"""
    a = np.asarray(im.convert("RGBA")).copy()
    k = max(3, a.shape[1] // 100)   # sample a few pixels inside: the anti-aliased edge is darker than the cloth
    done = []
    for y in range(a.shape[0]):
        op = np.nonzero(a[y, :, 3] > 250)[0]
        if len(op) > 2 * k:
            r, l = op.max() - k, op.min() + k
            a[y, r:] = a[y, r]
            a[y, :l] = a[y, l]
            done.append(y)
    for y in range(a.shape[0]):     # rows with (almost) nothing opaque: copy the nearest filled row
        if done and y not in done:
            a[y] = a[min(done, key=lambda d: abs(d - y))]
    a[..., 3] = 255
    return Image.fromarray(a, "RGBA")


def trim_border(im):
    """cut off thin off-colour border lines (kingdom_poland's 4-5 px brown outline, the Pogon JPEG's dark edge): they
    would be copied into every padded strip (the Roman crossbar sleeve showed a brown band)"""
    a = np.asarray(im.convert("RGB")).astype(np.int32)
    def run(rows):
        ref, n = rows[min(12, len(rows) - 1)], 0
        while n < len(rows) // 30 and np.abs(rows[n] - ref).mean() > 25:
            n += 1
        return n
    t, b = run(a), run(a[::-1])
    l, r = run(a.transpose(1, 0, 2)), run(a.transpose(1, 0, 2)[::-1])
    return im.crop((l, t, im.width - r, im.height - b))


def pogon_banner(p):
    """the user's Pogon banner: white background -> transparent; returns (shaped full banner, rectangular main body)"""
    im = Image.open(p).convert("RGB")
    key = (255, 0, 255)
    ImageDraw.floodfill(im, (im.width - 3, 3), key, thresh=110)
    ImageDraw.floodfill(im, (im.width - 3, im.height - 3), key, thresh=110)
    a = np.asarray(im).copy()
    mask = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    shaped = Image.fromarray(np.dstack([a, np.where(mask, 0, 255).astype(np.uint8)]), "RGBA")
    shaped = shaped.crop(shaped.getbbox())
    bottom = np.asarray(shaped)[-3, :, 3]
    step = int(np.nonzero(bottom > 128)[0].max()) + 1      # the main body ends where the bottom edge does
    return shaped, trim_border(rect_flag(shaped.crop((0, 0, step, shaped.height))))


def lith_mask(shaped, w, h):
    """the Lithuanian outline (from the Pogon banner) at w x h, and the main body's share of the width"""
    m = shaped.split()[3].resize((w, h), Image.LANCZOS)
    bottom = np.asarray(m)[-max(2, h // 60), :]
    return m, (int(np.nonzero(bottom > 128)[0].max()) + 1) / w


def rs(im, size):
    """resize RGBA without Pillow's premultiplication (alpha-0 texels would turn black)"""
    if im.mode != "RGBA":
        return im.resize(size, Image.LANCZOS)
    return Image.merge("RGBA", [c.resize(size, Image.LANCZOS) for c in im.split()])


def split_emblem(img):
    """flag -> (background = each row filled with its stripe colour, emblem mask). The emblem is every
    pixel far from its row's most common colour, closed and hole-filled (angels' white robes over a white stripe)"""
    from scipy import ndimage
    a = np.asarray(img.convert("RGB")).astype(np.int32)
    H, W, _ = a.shape
    q = a // 16
    mode = np.empty((H, 3), np.int32)
    for y in range(H):
        v, c = np.unique(q[y], axis=0, return_counts=True)
        mode[y] = a[y][np.all(q[y] == v[c.argmax()], axis=1)].mean(0)
    # emblem = far from the stripe colour of its own row AND of the rows 3 above/below (a stripe border that is not
    # level puts the neighbouring stripe's colour into a row: that is not emblem)
    d = np.full((H, W), 10 ** 6, np.int32)
    for dy in range(-3, 4):
        m = mode[np.clip(np.arange(H) + dy, 0, H - 1)]
        d = np.minimum(d, np.abs(a - m[:, None, :]).sum(2))
    mask = d > 60
    lab, n = ndimage.label(mask)                            # drop thin horizontal slivers: stripe borders that
    for i, sl in enumerate(ndimage.find_objects(lab), 1):   # are not level would be pasted back misaligned
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if hh <= 4 and ww > 4 * hh:
            mask[lab == i] = False
    mask = ndimage.binary_closing(mask, iterations=3)
    mask = ndimage.binary_fill_holes(mask)
    # hairlines along a stripe border that touch the emblem (rzeczpospolita's gold rule, january_uprising's grey
    # separator): after filling, anything at most 3 px tall is not emblem - pasted at the emblem's scale it would sit
    # off its stripe border
    tall = ndimage.binary_opening(mask, structure=np.ones((5, 1), bool))
    mask = mask & ndimage.binary_dilation(tall, structure=np.ones((3, 3), bool), iterations=2)
    mask = ndimage.binary_dilation(mask, iterations=2)
    bg = np.broadcast_to(mode[:, None, :], a.shape).copy()   # pure stripes: every row its own colour, borders level
    return Image.fromarray(bg.astype(np.uint8), "RGB").convert("RGBA"), mask


def stretch_stripes(img, w, h, center=False):
    """a flag wider than w:h -> w x h: the background (stripes) is stretched so every stripe keeps its share of the
    height (user 2026-11-17: "the horizontal colours should be equal in width"); the emblem is scaled uniformly by the
    geometric mean of the two stretches and re-centred where it was"""
    bg, mask = split_emblem(img)
    out = rs(bg, (w, h))
    if mask.sum() < 50:
        return np.asarray(rs(img, (w, h)))
    sx, sy = w / img.width, h / img.height
    s = (sx * sy) ** 0.5
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    em = img.convert("RGBA").crop((x0, y0, x1, y1))
    em.putalpha(Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
    ew, eh = max(1, round(em.width * s)), max(1, round(em.height * s))
    if ew > 0.92 * w or eh > 0.92 * h:
        k = min(0.92 * w / ew, 0.92 * h / eh); ew, eh = round(ew * k), round(eh * k)
    em = rs(em, (ew, eh))
    cx, cy = ((x0 + x1) / 2 * sx if not center else w / 2), (y0 + y1) / 2 * sy
    px = int(min(max(cx - ew / 2, 0), w - ew)); py = int(min(max(cy - eh / 2, 0), h - eh))
    out.alpha_composite(em, (px, py))
    return np.asarray(out)


def _pad_edges(a, top, bottom, left, right):
    return np.pad(a, ((top, bottom), (left, right), (0, 0)), mode="edge")


def render(entry, img, w, h, hoist=HOIST, center=False):
    """entry = manifest record, img = its png -> w x h RGBA, hoist on the left, nothing cut off.
    center (a cloth with no hoist side, the Roman vexillum): no hoist strip, the emblem centred across the width"""
    m = round(w * hoist)
    cw = w - m
    if entry["kind"] == "arms":
        base = Image.new("RGBA", (w, h), tuple(entry["field"]) + (255,))
        s = min(h * ARMS_H / img.height, cw * ARMS_W / img.width)
        a = rs(img, (max(1, round(img.width * s)), max(1, round(img.height * s))))
        base.alpha_composite(a, (m + (cw - a.width) // 2, (h - a.height) // 2))
        return base
    A, R = img.width / img.height, cw / h
    if entry.get("fill"):                          # geometric flags (Union Flag): stretched to the cloth, whatever its shape
        a = np.asarray(rs(img, (cw, h)))
    elif center:
        a = stretch_stripes(img, cw, h, center=True)
    elif abs(A / R - 1) < 0.12:                      # close enough: stretch a little
        a = np.asarray(rs(img, (cw, h)))
    elif A > R:                                    # flag wider than the cloth: stripes stretched evenly, emblem kept whole
        a = stretch_stripes(img, cw, h)
    else:                                          # flag taller: full height from the hoist, extend the fly edge
        fw = round(h * A)
        a = np.asarray(rs(img, (fw, h)))
        k = min(3, fw // 20)                       # extend from a little inside: the last columns can hold a hairline
        a = _pad_edges(a[:, :fw - k] if k else a, 0, 0, 0, cw - fw + k)
    a = _pad_edges(a, 0, 0, m, 0)                  # the strip at the pole: the hoist edge extended
    return Image.fromarray(a, "RGBA")


def compose_all(src):
    rows = list(csv.reader(open(os.path.join(src, "sources.tsv"), encoding="utf-8"), delimiter="\t"))
    imgs, man = {}, {}
    shaped, body = pogon_banner(os.path.join(src, "pogon_banner.jpg"))
    imgs["pogon_banner"], man["pogon_banner"] = body, {"kind": "flag"}
    imgs["_lith_outline"] = shaped
    for key, kind, title, *_ in rows:
        im = Image.open(os.path.join(src, key + ".png")).convert("RGBA")
        if kind == "arms":
            field = FIELD_OVERRIDE.get(key) or tuple(int(v * 0.88) for v in field_of_arms(im))
            imgs[key], man[key] = im.crop(im.getbbox()), {"kind": "arms", "field": list(field)}
        else:
            imgs[key], man[key] = trim_border(rect_flag(im)), {"kind": "flag"}
    return imgs, man


def load(out):
    man = json.load(open(os.path.join(out, "manifest.json"), encoding="utf-8"))
    return man, {k: Image.open(os.path.join(out, k + ".png")).convert("RGBA") for k in man}, \
        Image.open(os.path.join(out, "_lith_outline.png")).convert("RGBA")


if __name__ == "__main__":
    SRC, OUT = sys.argv[1], sys.argv[2]
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    imgs, man = compose_all(SRC)
    for k, im in imgs.items():
        im.save(os.path.join(OUT, k + ".png"))
    json.dump(man, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), indent=1)
    if "--sheet" in sys.argv:   # every flag at the four bodies' proportions (knight with the Lithuanian outline)
        keys = sorted(man)
        shapes = [("knight", 1.76), ("hat", 1.01), ("plate", 0.85), ("roman", 0.86)]
        th = 90; tws = [round(th * a) for _, a in shapes]
        cw = sum(tws) + 6 * len(shapes) + 4
        cols = 3
        sheet = Image.new("RGB", (cols * cw, ((len(keys) + cols - 1) // cols) * (th + 20)), (40, 40, 40))
        d = ImageDraw.Draw(sheet)
        mask, frac = lith_mask(imgs["_lith_outline"], tws[0], th)
        for i, k in enumerate(keys):
            x, y = (i % cols) * cw, (i // cols) * (th + 20)
            for (body, _), tw in zip(shapes, tws):
                if body == "knight":
                    mw = round(tw * frac)
                    p = render(man[k], imgs[k], mw, th)
                    p = Image.fromarray(_pad_edges(np.asarray(p), 0, 0, 0, tw - mw), "RGBA")
                    p.putalpha(mask)
                else:
                    p = render(man[k], imgs[k], tw, th)
                bg = Image.new("RGBA", p.size, (90, 90, 90, 255)); bg.alpha_composite(p)
                sheet.paste(bg.convert("RGB"), (x, y)); x += tw + 6
            d.text(((i % cols) * cw + 2, y + th + 4), k, fill=(230, 230, 230))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1])
    print(len(man), "flags composed")
