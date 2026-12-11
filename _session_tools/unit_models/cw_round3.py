"""Commonwealth shield round 3 (2026-11-17): Northmen / Elven / Dwarven / Legionnaire regiments the Commonwealth shares
models with other factions, so the Commonwealth gets its OWN model clones (<model>_pl) whose texture lines read
_pl copies of the sheets; the originals (and every other faction) are untouched. User's brief:
  Northmen (Heavy Inf A/B, Foot Soldiers, Foot Archers, Light/Heavy Cavalry): a greenish field with the Commonwealth
      symbols in black and white; the two-coloured (divided) shields recoloured white and red instead, no symbol.
      (The Heavy Cavalry's "Gondor model": greenway_guards carry the Arnor/Gondor kites of greenway_diff - white tree -
      which this repaints.)
  Elven Light Infantry: recolour only (their green / yellow paint -> Commonwealth red; white stays)
  Northmen Legionnaires: the yellow scuta greenish
  Dwarven Shieldwall: the red-brown erebor / iron shields a proper Commonwealth red; the black "VV" shield -> "CW" in
      blackletter
  Dwarven Line Infantry: the chicken-foot rune shield -> "PLC" in blackletter on a reddish field
usage: python cw_round3.py <SS6.3 mod dir> [--preview dir]
Originals (modeldb, EDU) backed up in data/_backup_cw_round3_2026-11-17; the copies are rebuilt from the originals and
the clones recreated every run."""
import sys, os, re, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse, emit
from m2mesh import Mesh
import burgher_shields as bs
import shield_crests as sc

SS = sys.argv[1]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_cw_round3_2026-11-17")
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
SUF = "_pl"
GOTHIC = "C:/Windows/Fonts/OLDENGL.TTF"
GREEN = np.array([62, 96, 54], np.float32)
WHITE = np.array([232, 228, 218], np.float32)
RED = np.array([188, 28, 38], np.float32)

NORTHMEN = ["Northmen Heavy Infantry A", "Northmen Heavy Infantry B", "Northmen Foot Soldiers", "Northmen Foot Archers",
            "Northmen Light Cavalry", "Northmen Heavy Cavalry"]
# the two-coloured (divided) Northmen shields: (sheet basename, box x0, y0) -> white / red
DUAL = {("dale_equip1_diff.texture", 409, 0), ("dale_equip1_diff.texture", 409, 205),
        ("dale_equip2_diff.texture", 207, 409), ("dale_equip2_diff.texture", 412, 409), ("greenway_diff.texture", 615, 511),
        ("dunle_weapons.texture", 3, 383), ("dunle_weapons.texture", 373, 338)}
# dwarves: hand-picked faces (the visible fronts) - (sheet, body|att, box, treatment)
DWARF_FACES = [
    # erebor (body (508,3,647,275)) / iron ((777,595,938,950)) "cwred" dropped 2026-11-17: user "recoloured too much,
    # restore the original"
    ("unit_models/AttachmentSets/khazad_spear_att_diff.texture", "att", (415, 528, 552, 745), "gothic:CW"),
    ("unit_models/AttachmentSets/khazad_spear_att_diff.texture", "att", (666, 805, 875, 1013), "gothic:PLC"),
]
DWARF_UNITS = {"Dwarven Shieldwall Mix": ["dc_dwarven_pikemen", "khazad_heavy_spears", "dc_dwarven_pikemen_ug1", "khazad_heavy_spears_upg"],
               "Dwarven Line Infantry Mix": ["dorwin_maa73", "dorwin_maa73_upg"]}
os.makedirs(BK, exist_ok=True)


def bkp(rel):
    b = os.path.join(BK, rel.replace("/", "__"))
    if not os.path.exists(b):
        shutil.copy2(P(rel), b)
    return b


def copy_name(rel):
    return re.sub(r"(_diff)?\.texture$", lambda m: f"{SUF}{m.group(1) or ''}.texture", rel)


def unit_models(edu, unit):
    for b in re.split(r"(?m)^(?=type\s)", edu):
        m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
        if m and m.group(1) == unit:
            ms = re.findall(r"(?m)^\s{8}(\w+)\s*$", b) + re.findall(r"(?m)^soldier\s+(\w+)", b)
            ms += [x.strip() for l in re.findall(r"(?m)^armour_ug_models\s+([^\r\n]+)", b) for x in l.split(",")]
            return sorted({x.lower()[:-len(SUF)] if x.lower().endswith(SUF) else x.lower() for x in ms})
    raise KeyError(unit)


# ------------------------------------------------------------------------------------------------- faces
def faces_half(mesh, W, half):
    """bs.faces_of for either sheet half: the outward island of every shield-category group -> [(box, mask, turns)]"""
    uv = mesh.array(0); pos = mesh.positions(); centre = pos.mean(0)
    out = []
    for g in mesh.groups:
        if "shield" not in g.cat.lower() and g.cat.lower() != "kite":      # breeland kites use category "kite"
            continue
        tris = []
        for tr in g.tris:
            p = [struct.unpack_from("<2f", uv, i * 8) for i in tr]
            if all((u >= .5) == (half == "att") for u, v in p) and all(-0.01 <= v <= 1.01 for u, v in p):
                tris.append((tr, [(((2 * u - 1) if half == "att" else 2 * u) * W, v * W) for u, v in p]))
        if not tris:
            continue
        mask = Image.new("L", (W, W), 0); dr = ImageDraw.Draw(mask)
        for tr, q in tris:
            dr.polygon(q, fill=255)
        lab, n = ndimage.label(np.asarray(mask) > 0)
        best = None
        for k in range(1, n + 1):
            sel = [(tr, q) for tr, q in tris if lab[min(W - 1, int(np.mean([y for _, y in q]))), min(W - 1, int(np.mean([x for x, _ in q])))] == k]
            if len(sel) < 4:
                continue
            N = np.array([np.cross(*(pos[list(tr)][1:] - pos[list(tr)][0])) for tr, _ in sel]).sum(0)
            c = np.array([pos[list(tr)].mean(0) for tr, _ in sel]).mean(0)
            area = int((lab == k).sum())
            if float(N @ (c - centre)) > 0 and (best is None or area > best[0]):
                ys, xs = np.nonzero(lab == k)
                box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
                best = (area, box, (lab == k)[box[1]:box[3], box[0]:box[2]])
        if best and best[0] > 400:
            out.append((best[1], best[2], shape_turns(best[2])))
    return out


def shape_turns(fm):
    """bs.shape_turns, but a long shape only turns along its long axis (a sideways kite whose mask carries a strap
    was read as upside down)"""
    def ends(m):
        w = m.sum(1).astype(float); n = max(1, len(w) // 5)
        return w[:n].mean(), w[-n:].mean()
    H, W = fm.shape
    top, bottom = ends(fm); left, right = ends(fm.T)
    cands = []
    if W < 1.6 * H:
        cands += [(bottom / max(top, 1), 0), (top / max(bottom, 1), 2)]
    if H < 1.6 * W:
        cands += [(right / max(left, 1), 1), (left / max(right, 1), 3)]
    ratio, turns = min(cands)
    return turns if ratio < 0.6 else (0 if W < 1.6 * H else 1)


def face_in_box(mesh, W, half, box):
    """the mask of every shield triangle lying in box (hand-picked faces)"""
    uv = mesh.array(0)
    mask = Image.new("L", (W, W), 0); dr = ImageDraw.Draw(mask)
    for g in mesh.groups:
        if "shield" not in g.cat.lower():
            continue
        for tr in g.tris:
            q = [struct.unpack_from("<2f", uv, i * 8) for i in tr]
            pts = [(((2 * u - 1) if u >= .5 else 2 * u) * W, v * W) for u, v in q]
            if all((u >= .5) == (half == "att") for u, v in q) and all(box[0] - 3 <= x <= box[2] + 3 and box[1] - 3 <= y <= box[3] + 3 for x, y in pts):
                dr.polygon(pts, fill=255)
    return np.asarray(mask.crop(box)) > 0


# ------------------------------------------------------------------------------------------------- painting
def metallic(a):
    lum = a.mean(2); sat = a.max(2) - a.min(2)
    return ((lum >= 95) & (sat < 55)) | ((lum >= 80) & (a[..., 0] > a[..., 2] + 30) & (a[..., 1] > a[..., 2] + 10))


def rim_inside(a, face, cap=0.12):
    """the rim = the outer band while (most of) it is metal, measured inward from the edge"""
    met = metallic(a)
    dist = ndimage.distance_transform_edt(np.pad(face, 1))[1:-1, 1:-1]
    w, started = 1.0, False          # the metal run may start a few texels in (the mesh outline overhangs the art)
    for d in np.arange(1.0, cap * min(face.shape), 1.0):
        band = face & (np.abs(dist - d) < 0.5)
        ok = band.sum() > 0 and met[band].mean() >= 0.5
        if ok:
            started = True; w = d
        elif started or d > 0.05 * min(face.shape):
            break
    rim = face & (dist <= w + 1)
    inside = face & ~rim
    return rim, inside


def boss_mask(a, inside):
    """the central boss: a metal disc round the face's centre, grown ring by ring while the ring is mostly metal"""
    lum = a.mean(2)
    gold = (lum >= 80) & (a[..., 0] > a[..., 2] + 30) & (a[..., 1] > a[..., 2] + 10)
    ys, xs = np.nonzero(inside)
    cx, cy = xs.mean(), ys.mean()
    H, W = inside.shape
    yy, xx = np.mgrid[:H, :W]
    rr = np.hypot(xx - cx, yy - cy)
    cap = 0.085 * min(H, W)                  # a boss is ~1/6 of the shield across; beyond that it is the design
    for met in (gold, metallic(a)):           # brass bosses first (silver braids / stars round them are art)
        R = 0
        for r in np.arange(1.0, cap + 1, 1.0):
            ring = inside & (np.abs(rr - r) < 0.75)
            if not ring.any() or met[ring].mean() < 0.45:
                break
            R = r
        disc = inside & (rr <= min(R, cap))
        if R >= 0.035 * min(H, W):
            return inside & (rr <= min(R, cap) + 1.5)
    return np.zeros_like(inside)


def plain_wear(a, inside, fieldc=None, lo=0.75, hi=1.25):
    if fieldc is None:
        q = (a[inside] // 24).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
        fieldc = a[inside][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
    plain = ndimage.binary_erosion(inside & (np.abs(a - fieldc).max(2) < 40), iterations=1)
    if plain.sum() < 50:
        plain = inside
    lum = a.mean(2)
    _, (iy, ix) = ndimage.distance_transform_edt(~plain, return_indices=True)
    l2 = ndimage.gaussian_filter(lum[iy, ix], 2)
    return np.clip(l2 / max(1.0, l2[inside].mean()), lo, hi)[..., None]


def bw(ch):
    a = np.asarray(ch).astype(np.float32)
    lum = a[..., :3].mean(2)
    v = np.where(lum > 112, 236, 26)
    a[..., 0] = a[..., 1] = a[..., 2] = v
    return Image.fromarray(a.astype(np.uint8), "RGBA")


SYMS = None


def paint_green(crop, fm, k):
    global SYMS
    if SYMS is None:
        SYMS = [bw(sc.EAGLE), bw(sc.POGON), bw(sc.PAHONIA), bw(sc.TRIDENT)]
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    rim, inside = rim_inside(a, fm)
    boss = boss_mask(a, inside)
    wear = plain_wear(a, inside)
    f = np.where(inside[..., None], GREEN * wear, a)
    img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
    area = ndimage.binary_erosion(inside, iterations=3)
    ys, xs = np.nonzero(area)
    X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    tall = (Y1 - Y0) > 1.3 * (X1 - X0)
    ch = SYMS[k % len(SYMS)]
    sc.place_fit(img, ch, area, (X0 + X1) / 2, Y0 + (Y1 - Y0) * (0.4 if tall else 0.5),
                 (0.5 if ch is SYMS[3] else 0.66) * (X1 - X0))
    o = np.asarray(img).copy()
    o[boss, :3] = a[boss]                                            # the boss on top
    out = np.asarray(crop.convert("RGBA")).copy()
    out[inside, :3] = o[inside, :3]
    return Image.fromarray(out, "RGBA")


def paint_dual(crop, fm, k):
    """the divided shield's two colours -> white (the lighter) and red (the darker), the cloth/wood texture kept"""
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    rim, inside = rim_inside(a, fm)
    boss = boss_mask(a, inside)
    sm = ndimage.gaussian_filter(a, (1.5, 1.5, 0))
    L = sm.mean(2)
    X = sm[inside & ~boss]
    # two clusters on brightness + chroma
    F = np.concatenate([X / (X.mean(1, keepdims=True) + 1) * 60, X.mean(1, keepdims=True) * 0.6], 1)
    c = F[[np.argmin(F[:, -1]), np.argmax(F[:, -1])]]
    for _ in range(15):
        lab = np.argmin(((F[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([F[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(2)])
    full = np.zeros(a.shape[:2], np.float32); full[inside & ~boss] = lab
    full = ndimage.median_filter(full, 5)
    light = 1 if X[lab == 1].mean() > X[lab == 0].mean() else 0
    isl = (full == light)
    tgt = np.where(isl[..., None], WHITE, RED)
    mean_l = {j: L[inside & ~boss & ((full == j))].mean() if (inside & ~boss & (full == j)).any() else 1 for j in (0, 1)}
    norm = np.where(isl, mean_l[light], mean_l[1 - light])
    wear = np.clip(L / np.maximum(norm, 1), 0.7, 1.25)[..., None]
    f = tgt * wear
    out = np.asarray(crop.convert("RGBA")).copy()
    sel = inside & ~boss
    out[sel, :3] = np.clip(f[sel], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def hue_sat(a):
    hsv = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("HSV")).astype(np.float32)
    return hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255


def paint_elf(crop, fm, k):
    """recolour only: the green and yellow paint -> Commonwealth red; white paint and the wood stay"""
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    rim, inside = rim_inside(a, fm)
    h, s, v = hue_sat(a)
    paint = inside & (s > 0.28) & (((h > 38) & (h < 70) & (v > 0.45)) | ((h >= 70) & (h < 190)))
    paint = ndimage.binary_closing(paint, iterations=1) & inside
    if paint.sum() < 0.03 * inside.sum():        # white-on-wood designs (cross bars, knot ring): the white paint goes red
        paint = inside & (s < 0.25) & (v > 0.5)
        H, W = inside.shape
        yy, xx = np.mgrid[:H, :W]
        ys, xs = np.nonzero(inside)
        hub = np.hypot(xx - xs.mean(), yy - ys.mean()) <= 0.1 * min(H, W)      # the steel boss stays steel
        paint = ndimage.binary_closing(paint, iterations=1) & inside & ~hub
    lum = a.mean(2, keepdims=True)
    red = np.clip(lum / max(1.0, lum[paint].mean()) * RED, 0, 255)
    soft = ndimage.gaussian_filter(paint.astype(np.float32), 0.7)[..., None] * inside[..., None]
    f = a * (1 - soft) + red * soft
    out = np.asarray(crop.convert("RGBA")).copy()
    out[fm, :3] = np.clip(f[fm], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paint_legion(crop, fm, k):
    """the yellow / ochre scutum field -> green, the dark charges and blue saltire kept"""
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    h, s, v = hue_sat(a)
    field = fm & (h > 20) & (h < 70) & (s > 0.2) & (v > 0.35)
    lum = a.mean(2, keepdims=True)
    tint = np.array([0.57, 0.92, 0.52], np.float32)
    g = np.clip(lum * tint, 0, 255)
    soft = ndimage.gaussian_filter(field.astype(np.float32), 0.7)[..., None] * fm[..., None]
    f = a * (1 - soft) + g * soft
    out = np.asarray(crop.convert("RGBA")).copy()
    out[fm, :3] = np.clip(f[fm], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paint_cwred(crop, fm, k):
    """the shield's field (red-brown / grey) -> Commonwealth red; the silver ornament kept"""
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    lum = a.mean(2); sat = a.max(2) - a.min(2)
    silver = fm & (lum >= 85) & (sat < 40)
    silver = ndimage.binary_opening(silver, iterations=1)
    field = fm & ~ndimage.binary_dilation(silver, iterations=1)
    wear = np.clip(lum / max(1.0, lum[field].mean()), 0.6, 1.3)[..., None]
    f = np.where(field[..., None], RED * 0.82 * wear, a)
    out = np.asarray(crop.convert("RGBA")).copy()
    out[fm, :3] = np.clip(f[fm], 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def paint_gothic(text, field_red):
    def paint(crop, fm, k):
        a = np.asarray(crop.convert("RGB")).astype(np.float32)
        H, W = fm.shape
        rim, inside = rim_inside(a, fm)
        lum = a.mean(2)
        dark = inside & (lum < 70)
        fieldc = a[dark].mean(0) if dark.sum() > 50 else a[inside].mean(0)
        wear = plain_wear(a, inside, fieldc, 0.7, 1.35)
        base = (RED * 0.85 if field_red else fieldc)
        f = np.where(inside[..., None], base * wear, a)
        img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
        S = 4
        lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        ys, xs = np.nonzero(ndimage.binary_erosion(inside, iterations=4))
        X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        for size in np.linspace(1.2, 0.2, 41):
            font = ImageFont.truetype(GOTHIC, int(size * (X1 - X0) * S))
            bb = dl.textbbox((0, 0), text, font=font)
            tw, th = (bb[2] - bb[0]) / S, (bb[3] - bb[1]) / S
            if tw <= 0.8 * (X1 - X0) and th <= 0.6 * (Y1 - Y0):
                break
        tx = ((X0 + X1) / 2 - tw / 2) * S - bb[0]; ty = ((Y0 + Y1) / 2 - th / 2) * S - bb[1]
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
            dl.text((tx + dx * S * 1.2, ty + dy * S * 1.2), text, font=font, fill=(20, 14, 10, 230))
        dl.text((tx, ty), text, font=font, fill=(236, 230, 214, 255))
        lay = lay.resize((W, H), Image.LANCZOS)
        img.alpha_composite(lay)
        out = np.asarray(crop.convert("RGBA")).copy()
        out[inside, :3] = np.asarray(img)[inside, :3]
        return Image.fromarray(out, "RGBA")
    return paint


TREAT = {"green": paint_green, "dual": paint_dual, "elf": paint_elf, "legion": paint_legion, "cwred": paint_cwred,
         "gothic:CW": paint_gothic("CW", False), "gothic:PLC": paint_gothic("PLC", True)}


# ------------------------------------------------------------------------------------------------- clones
def clone_models(models, remap):
    """(re)create <model>_pl for each model, every texture / attachment path in remap replaced by its copy"""
    st = open(MODELDB, encoding="latin-1", newline="").read()
    count, (c0, c1), E = parse(st)
    old = [e for e in E if e['name'].lower().endswith(SUF)]          # every clone of this script; the set is rebuilt
    for e in sorted(old, key=lambda e: e['span'][0], reverse=True):
        s0, t0 = e['span']
        while t0 < len(st) and st[t0] in " \r\n":
            t0 += 1
        st = st[:s0] + st[t0:]
    count, (c0, c1), E = parse(st)
    st = st[:c0] + str(count - len(old)) + st[c1:]
    count, (c0, c1), E = parse(st)
    ents = {e['name'].lower(): e for e in E}
    clones = []
    for mn in sorted(models):
        e = ents[mn]
        c = {k: (list(v) if isinstance(v, list) else v) for k, v in e.items() if k != 'span'}
        c['name'] = e['name'] + SUF
        c['tex'] = [tuple(remap.get(x, x) if j in (1, 2) else x for j, x in enumerate(t)) for t in e['tex']]
        c['att'] = [tuple(remap.get(x, x) if j in (1, 2) else x for j, x in enumerate(t)) for t in e['att']]
        clones.append(c)
    st = st[:c0] + str(count + len(clones)) + st[c1:]
    if not st.endswith("\r\n"):
        st += " \r\n"
    st += "".join(emit(c) for c in clones)
    c2, _, E2 = parse(st)
    assert c2 == count + len(clones) and len(E2) + 1 == c2
    open(MODELDB, "w", encoding="latin-1", newline="").write(st)
    return {e['name'].lower(): c['name'] for e, c in zip([ents[m] for m in sorted(models)], clones)}


def swap_edu(units, names):
    edu = open(EDU, encoding="latin-1", newline="").read()
    def sub(n):
        if n.lower() in names:
            return names[n.lower()]
        if n.lower().endswith(SUF) and n.lower()[:-len(SUF)] not in names:     # a clone no longer made: the original
            return n[:-len(SUF)]
        return n
    parts = re.split(r"(?m)^(?=type\s)", edu); n = 0
    for k, b in enumerate(parts):
        m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
        if not m or m.group(1) not in units:
            continue
        out = []
        for line in b.splitlines(keepends=True):
            if re.match(r"soldier\s", line):
                line = re.sub(r"^(soldier\s+)(\w+)", lambda mm: mm.group(1) + sub(mm.group(2)), line)
            elif re.match(r"armour_ug_models\s", line):
                head = re.match(r"armour_ug_models\s+", line).group(0)
                line = head + re.sub(r"\w+", lambda mm: sub(mm.group(0)), line[len(head):])
            elif re.match(r"\s{8}\w+\s*$", line):
                line = re.sub(r"\w+", lambda mm: sub(mm.group(0)), line, count=1)
            out.append(line)
        nb = "".join(out)
        if nb != b:
            parts[k] = nb; n += 1
    open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
    return n


# ------------------------------------------------------------------------------------------------- main
def tiles_preview(name, before, after, boxes):
    if not PREV:
        return
    os.makedirs(PREV, exist_ok=True)
    ts = []
    for b in boxes:
        x = before.crop(b).convert("RGB"); y = after.crop(b).convert("RGB")
        s = 140 / max(x.size); x = x.resize((max(1, int(x.width * s)), max(1, int(x.height * s)))); y = y.resize(x.size)
        t = Image.new("RGB", (x.width, x.height * 2 + 4), (40, 40, 40)); t.paste(x, (0, 0)); t.paste(y, (0, x.height + 4)); ts.append(t)
    W = sum(t.width + 6 for t in ts); H = max(t.height for t in ts)
    o = Image.new("RGB", (W, H), (25, 25, 25)); x = 0
    for t in ts:
        o.paste(t, (x, 0)); x += t.width + 6
    o.save(os.path.join(PREV, name + ".png"))


if __name__ == "__main__":
    for f in (MODELDB, EDU):
        if not os.path.exists(os.path.join(BK, os.path.basename(f))):
            shutil.copy2(f, BK)
    edu = open(EDU, encoding="latin-1").read()
    _, _, E = parse(open(MODELDB, encoding="latin-1", newline="").read())
    ents = {e['name'].lower(): e for e in E if not e['name'].lower().endswith(SUF)}
    jobs = {}       # (sheet rel, half) -> {box: (mask, turns, treatment)}
    users = {}      # sheet rel -> models

    def add(rel, half, box, fm, turns, treat, mn):
        j = jobs.setdefault((rel, half), {})
        if not any(abs(box[0] - b[0]) < 6 and abs(box[1] - b[1]) < 6 for b in j):
            j[box] = (fm, turns, treat)
        users.setdefault(rel, set()).add(mn)

    def merc(e, key):
        return [t[1] for t in e[key] if t[0].strip() == "merc"][0]

    for unit, treat in [(u, "nm") for u in NORTHMEN] + [("Elven Light Infantry", "elf"), ("Northmen Legionnaires", "legion")]:
        for mn in unit_models(edu, unit):
            e = ents[mn]; mesh = Mesh(P(e['lods'][0][0]))
            for half, key in (("att", "att"), ("body", "tex")):
                rel = merc(e, key)
                W = texio.load(P(rel))[0].size[0]
                for box, fm, turns in faces_half(mesh, W, half):
                    t = treat
                    if treat == "nm":
                        t = "dual" if (os.path.basename(rel), box[0], box[1]) in {(s, x, y) for s, x, y in DUAL} or \
                            any(os.path.basename(rel) == s and abs(box[0] - x) < 6 and abs(box[1] - y) < 6 for s, x, y in DUAL) else "green"
                    add(rel, half, box, fm, turns, t, mn)
    for rel, half, box, treat in DWARF_FACES:
        for unit, ms in DWARF_UNITS.items():
            for mn in ms:
                e = ents[mn]
                if merc(e, "att" if half == "att" else "tex") != rel:
                    continue
                W = texio.load(P(rel))[0].size[0]
                fm = face_in_box(Mesh(P(e['lods'][0][0])), W, half, box)
                if fm.sum() > 100:
                    add(rel, half, box, fm, 0, treat, mn)
    remap = {}
    for (rel, half), faces in jobs.items():
        sheet, hdr = texio.load(bkp(rel)); sheet = sheet.convert("RGBA"); before = sheet.copy()
        for k, (box, (fm, turns, treat)) in enumerate(sorted(faces.items(), key=lambda kv: (kv[0][1], kv[0][0]))):
            crop = sheet.crop(box).rotate(-90 * turns, expand=True)
            res = TREAT[treat](crop, np.rot90(fm, k=-turns), k).rotate(90 * turns, expand=True)
            sheet.paste(res, box[:2])
        dst = copy_name(rel)
        save_tc(P(dst), sheet, hdr)
        remap[rel] = dst
        tiles_preview(os.path.basename(rel).replace(".texture", ""), before, sheet, list(faces))
        print(f"{dst.split('/')[-1]}: {len(faces)} faces ({sorted({v[2] for v in faces.values()})}) users {sorted(users[rel])}")
    # every model of these units whose textures changed gets a clone (all its faction lines on the copies)
    models = set()
    for rel in remap:
        models |= users[rel]
    # also the upgrade / sibling models that read the same sheets (same unit lists)
    allm = set()
    for u in NORTHMEN + ["Elven Light Infantry", "Northmen Legionnaires"] + list(DWARF_UNITS):
        allm |= set(unit_models(edu, u))
    for mn in allm:
        e = ents[mn]
        if any(t[1] in remap for t in e['tex'] + e['att']):
            models.add(mn)
    names = clone_models(models, remap)
    n = swap_edu(set(NORTHMEN + ["Elven Light Infantry", "Northmen Legionnaires"] + list(DWARF_UNITS)), names)
    print("clones:", len(names), "| EDU units switched:", n)
