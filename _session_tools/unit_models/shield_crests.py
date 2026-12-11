"""Crests on the Polish knights' heater shields (2026-11-17).
The sheet pole_late_cavalry_stuff_diff.texture holds 6 random heater shields (shield0 groups `heater teutonic
knight_67..72`: top row 67-69 plain, bottom row 70-72 with a riveted rim); a soldier picks one at random.
Two sets (user: "for ug1 let's have what we have now, maybe add in the belarusian pogon too and blue shield with
trizub, and for the shields pre-upgrade let's have a mix of 6 polish voivodeships. colors welcome"):
  base  (the original sheet: dismounted_polish_knight, polish_knight)        - six Crown voivodeship arms
  ug1   (a copy, pole_late_cavalry_stuff_ug1_diff.texture: dismounted_polish_knight_ug1, polish_knight_ug1,
         polish_noble_ug1, polish_general)                                    - the Commonwealth set
The old charge is painted out with the nearest plain field pixels (the cloth's painted wear carries on), rims and
rivets stay, the normal map has no charge relief. New art is fitted inside the shield's real outline (the mesh's face
triangles): the plain shields' tiles are red edge to edge but the mesh shows a heater shape out of them.
Art: the officer-flag sources (kingdom_poland eagle, the user's Pogon banner rider, voivodeship I RP arms) plus
Commons "Coat of arms of Belarus (1991-1995)" and "Lesser Coat of Arms of Ukraine" (both public domain).
usage: python shield_crests.py <SS6.3 mod dir> [--preview out_prefix]
Backup: data/_backup_shield_crests_2026-11-17/ (original sheet + modeldb); reruns start from the original sheet."""
import sys, os, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse, emit

SS = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(SS, "data")
DIR = "unit_models/_units/Lithuania/Lith_late_Cavalry/AttachmentSets"
REL = f"{DIR}/pole_late_cavalry_stuff_diff.texture"
REL_UG1 = f"{DIR}/pole_late_cavalry_stuff_ug1_diff.texture"
P = lambda rel: os.path.join(D, *rel.split("/"))
BK = os.path.join(D, "_backup_shield_crests_2026-11-17")
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
MESH = "unit_models/_units/Lithuania/Lith_late_Infantry/pole_late_infantry_lod0.mesh"   # same shield UVs in every user
UG1_USERS = ["dismounted_polish_knight_ug1", "polish_knight_ug1", "polish_noble_ug1", "polish_general"]
FACES = {"67": (19, 331, 252, 663), "68": (276, 331, 529, 664), "69": (538, 341, 783, 667),
         "70": (11, 677, 269, 1013), "71": (273, 675, 523, 1021), "72": (537, 679, 793, 1009)}
SETS = {
    "base": {"67": "arms:woj_ruskie", "68": "arms:woj_lubelskie", "69": "arms:woj_kaliskie",
             "70": "arms:woj_sandomierskie", "71": "arms:woj_pomorskie", "72": "arms:woj_sieradzkie"},
    "ug1": {"67": "eagle", "68": "pogon", "69": "quartered",
            "70": "pahonia", "71": "tryzub", "72": "quartered"},
}
SRC = os.path.join(HERE, "flag_sources", "officers")
COMPOSED = os.path.join(HERE, "flag_sources", "officers_composed")


def cut(path, keep, inset=0.0):
    """the figure of an image: the pixels `keep(rgb)` says are charge, on transparency (inset: only inside the image's
    own shield, eroded by that share of its width - drops a drawn shield outline)"""
    a = np.asarray(Image.open(path).convert("RGBA")).astype(int)
    m = keep(a[..., :3]) & (a[..., 3] > 128)
    if inset:
        m &= ndimage.binary_erosion(a[..., 3] > 128, iterations=max(1, int(a.shape[1] * inset)))
    al = Image.fromarray(np.where(m, 255, 0).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    im = Image.fromarray(a.astype(np.uint8), "RGBA"); im.putalpha(al)
    return im.crop(al.getbbox())


not_red = lambda c: ~((c[..., 0] > 150) & (c[..., 1] < 90) & (c[..., 2] < 90))
EAGLE = cut(os.path.join(COMPOSED, "kingdom_poland.png"), not_red)
POGON = cut(os.path.join(COMPOSED, "pogon_banner.png"), not_red)
PAHONIA = cut(os.path.join(SRC, "pahonia.png"), lambda c: ~((c[..., 0] > 140) & (c[..., 1] < 60) & (c[..., 2] < 60)), inset=0.025)


def _trident():
    """the gold tryzub inside the Ukrainian arms (its gold border cut away: the biggest gold piece well inside)"""
    a = np.asarray(Image.open(os.path.join(SRC, "ukraine_coa.png")).convert("RGBA")).astype(int)
    gold = (a[..., 0] > 180) & (a[..., 1] > 150) & (a[..., 2] < 90) & (a[..., 3] > 128)
    inside = ndimage.binary_erosion(a[..., 3] > 128, iterations=int(a.shape[1] * 0.06))
    lab, n = ndimage.label(gold & inside)
    k = 1 + int(np.argmax(ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))))
    m = ndimage.binary_dilation(lab == k, iterations=1)
    im = Image.fromarray(a.astype(np.uint8), "RGBA"); im.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    return im.crop(im.split()[3].getbbox())


TRIDENT = _trident()
UKR_BLUE = (0, 87, 183)
# extra margin (share of the shield's width) for designs whose charge reaches the arms' very edge: the plain shields
# curve round at the sides, so their outer strip is seen almost edge-on (the Ruthenian lion's crown, battle 2026-11-17)
MARGIN = {"arms:woj_ruskie": 0.05}
# grey parts painted over in the field colour: Ruthenia's rock spread over the lower shield as a "weird browngrey thing"
NO_GREY = {"woj_ruskie"}


def arms_content(key):
    """a voivodeship's arms without its baroque cartouche: the shield's inside, its colours extended outward to a
    full rectangle (nearest pixel), so it can be laid over our heater shield"""
    a = np.asarray(Image.open(os.path.join(SRC, key + ".png")).convert("RGBA"))
    a = a[np.ix_(np.any(a[..., 3] > 128, 1), np.any(a[..., 3] > 128, 0))]
    # the cartouche by colour, not a fixed cut (a fixed cut either left scraps or clipped the lion's crown): the colour
    # of the outline ring, near the edge, connected to it
    al = a[..., 3] > 128
    dist = ndimage.distance_transform_edt(al)
    ring = al & (dist <= 3)
    cart = np.median(a[ring][:, :3].astype(int), axis=0)
    cm = al & (dist < 0.16 * al.shape[1]) & (np.abs(a[..., :3].astype(int) - cart).max(2) < 70)
    lab, _ = ndimage.label(cm)
    cm = np.isin(lab, list(set(np.unique(lab[ring & cm])) - {0}))
    inside = al & ~ndimage.binary_dilation(cm, iterations=2)
    lab2, n2 = ndimage.label(inside)
    inside = ndimage.binary_fill_holes(lab2 == 1 + int(np.argmax(ndimage.sum(inside, lab2, range(1, n2 + 1)))))
    if key in NO_GREY:
        c = a[..., :3].astype(int)
        mx, mn = c.max(2), c.min(2)
        grey = inside & (mx - mn < 0.22 * np.maximum(mx, 1)) & (mx > 70)            # the rock and its shading
        lab, n = ndimage.label(grey)
        if n:
            sizes = ndimage.sum(grey, lab, range(1, n + 1))
            rock = np.isin(lab, 1 + np.nonzero(sizes > 0.002 * inside.sum())[0])
            near = ndimage.binary_dilation(rock, iterations=4) & inside & (mx - mn < 0.35 * np.maximum(mx, 1))  # + its dark lines
            rock |= near
            field = np.median(c[inside & ~rock & (c[..., 2] > c[..., 0] + 60)], axis=0)  # the blue
            a = a.copy(); a[rock, :3] = field
    ys, xs = np.nonzero(inside)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = a[y0:y1, x0:x1, :3]
    return Image.fromarray(rgb.astype(np.uint8)), inside[y0:y1, x0:x1]


def face_masks():
    from m2mesh import Mesh
    m = Mesh(P(MESH)); uv = m.array(0)
    out = {}
    for g in m.groups:
        k = g.name[-2:]
        if g.cat != "shield0" or k not in FACES:
            continue
        mask = Image.new("L", (1024, 1024), 0); d = ImageDraw.Draw(mask)
        for tr in g.tris:
            q = [((2 * u - 1) * 1024, v * 1024) for u, v in (struct.unpack_from("<2f", uv, i * 8) for i in tr)]
            if all(x >= 0 for x, _ in q) and all(y > 300 for _, y in q):
                d.polygon(q, fill=255)
        out[k] = np.asarray(mask.crop(FACES[k])) > 0
    return out


def usable(area, x0, y0, x1, y1, cover=0.9):
    """rows of the box where the shield covers `cover` of its width (relaxed until 40% of the height is left)"""
    for c in (cover, 0.8, 0.7, 0.6, 0.5):
        rows = [y for y in range(int(y0), int(y1)) if area[y, int(x0):int(x1)].mean() >= c]
        if rows and max(rows) - min(rows) >= 0.4 * (y1 - y0):
            return (x0, min(rows), x1, max(rows) + 1)
    return (x0, y0, x1, y1)


def place(field, ch, box, k=0.86):
    x0, y0, x1, y1 = box
    s = min((x1 - x0) * k / ch.width, (y1 - y0) * k / ch.height)
    c = rs(ch, (max(1, int(ch.width * s)), max(1, int(ch.height * s))))
    field.alpha_composite(c, (int(x0 + (x1 - x0 - c.width) / 2), int(y0 + (y1 - y0 - c.height) / 2)))


def place_fit(field, ch, area, cx, cy, width):
    """the charge `width` px wide centred at (cx, cy), shrunk only as far as it must to lie inside `area`"""
    for k in np.linspace(1.0, 0.4, 25):
        w = max(1, int(width * k)); h = max(1, int(ch.height * w / ch.width))
        c = rs(ch, (w, h)); x, y = int(cx - w / 2), int(cy - h / 2)
        if x < 0 or y < 0 or x + w > area.shape[1] or y + h > area.shape[0]:
            continue
        if not ((np.asarray(c)[..., 3] > 60) & ~area[y:y + h, x:x + w]).any():
            field.alpha_composite(c, (x, y)); return


def repaint(orig, design, face):
    a = np.asarray(orig.convert("RGB")).astype(np.float32)
    redm = (a[..., 0] > a[..., 1] * 1.6) & (a[..., 0] > 90)
    plain = np.asarray(Image.fromarray((redm * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
                       .filter(ImageFilter.MinFilter(7))) > 0
    charge_m = ~redm & (a.sum(2) > 200)
    paint_area = ndimage.binary_erosion(ndimage.binary_fill_holes(ndimage.binary_closing(redm | charge_m, iterations=4)), iterations=1)
    med = np.median(a[plain], axis=0)
    near = np.abs(a - med).max(2) < 40
    plain = plain & near & ~ndimage.binary_dilation(~near & paint_area, iterations=4)
    _, (iy, ix) = ndimage.distance_transform_edt(~plain, return_indices=True)
    soft = np.asarray(Image.fromarray(a[iy, ix].astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
    f = np.where(plain[..., None], a, soft)                       # the red field, old charge painted out
    lum = f.mean(2); wear = (lum / max(1.0, lum[paint_area].mean()))[..., None]   # the cloth's painted wear
    margin = max(6, int(MARGIN.get(design, 0) * face.shape[1]))
    area = paint_area & ndimage.binary_erosion(face, iterations=margin)  # where new art may go
    ys, xs = np.nonzero(area); X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if design.startswith("arms:") and design[5:] in NO_GREY:
        # a single charge on a plain field once the rock is gone: the field flat, the charge sized like the others
        c, ins = arms_content(design[5:])
        ca = np.asarray(c).astype(int)
        edge = ins & ~ndimage.binary_erosion(ins, iterations=6)
        fieldc = np.median(ca[edge][:, :3], axis=0)
        chm = ins & (np.abs(ca[..., :3] - fieldc).max(2) > 60)
        chm = ndimage.binary_dilation(ndimage.binary_opening(chm, iterations=1), iterations=1)
        ch = Image.fromarray(np.dstack([ca[..., :3], chm * 255]).astype(np.uint8), "RGBA")
        ch = ch.crop(ch.split()[3].getbbox())
        f = fieldc.astype(np.float32) * np.clip(wear, 0.6, 1.3)
        field = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
        place_fit(field, ch, area, (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.42, 0.74 * (X1 - X0))
    elif design.startswith("arms:"):
        # the whole arms (their own shield shape) fitted inside the visible shield like a charge - laid across the full
        # width, a rampant lion's crown and claws fell off the tapering plain shield (battle screenshot, 2026-11-17) -
        # then the arms' colours carried out to the edges (nearest pixel)
        c, ins = arms_content(design[5:])
        cx = (X0 + X1) / 2
        for k in np.linspace(1.0, 0.5, 26):
            w = int((X1 - X0) * k); h = int(c.height * w / c.width)
            x, y = int(cx - w / 2), int(Y0 + 2)
            if y + h > a.shape[0]:
                continue
            m = np.asarray(Image.fromarray((ins * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 0
            if (m & ~area[y:y + h, x:x + w]).sum() <= 0.06 * m.sum():     # the baroque corners may overhang a little
                break
        img = np.asarray(rs(c, (w, h))).astype(np.float32)[..., :3]
        canvas = np.zeros_like(a); known = np.zeros(a.shape[:2], bool)
        canvas[y:y + h, x:x + w] = img; known[y:y + h, x:x + w] = m
        src = ndimage.binary_erosion(known, iterations=3)          # the arms' dark outline would streak outward
        edge = known & ~ndimage.binary_erosion(known, iterations=6)
        q = (canvas[edge] // 24).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
        if cnt.max() > 0.6 * cnt.sum():                            # one field colour all round: fill it flat
            flat = canvas[edge][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
            big = np.where(known[..., None], canvas, flat)
        else:                                                      # divided fields: carry each colour outward
            _, (iy, ix) = ndimage.distance_transform_edt(~src, return_indices=True)
            big = np.where(known[..., None], canvas, canvas[iy, ix])
        f = big * np.clip(wear, 0.6, 1.3)
        field = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
    else:
        if design == "tryzub":                                    # the field turned blue, keeping its wear
            f = np.array(UKR_BLUE, np.float32) * np.clip(wear, 0.6, 1.3)
        field = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
        if design in ("pogon", "eagle", "pahonia", "tryzub"):
            ch = {"pogon": POGON, "eagle": EAGLE, "pahonia": PAHONIA, "tryzub": TRIDENT}[design]
            wide = {"tryzub": 0.5}.get(design, 0.68)
            place_fit(field, ch, area, (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.40, wide * (X1 - X0))
        else:                                                     # quartered: eagle, Pogon / Pogon, eagle
            mx, my = (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.46
            for (bx0, by0, bx1, by1), ch in zip([(X0, Y0, mx, my), (mx, Y0, X1, my), (X0, my, mx, Y1), (mx, my, X1, Y1)],
                                                [EAGLE, POGON, POGON, EAGLE]):
                place(field, ch, usable(area, bx0 + 3, by0 + 3, bx1 - 3, by1 - 3))
            d = ImageDraw.Draw(field)
            d.line([(mx, Y0), (mx, Y1)], fill=(70, 12, 12, 255), width=2)
            d.line([(X0, my), (X1, my)], fill=(70, 12, 12, 255), width=2)
    out = orig.copy()
    out.paste(field, (0, 0), Image.fromarray((paint_area * 255).astype(np.uint8)))
    return out


def point_ug1_users():
    """the ug1 models (and the general) read the copy; edited in place, every other byte of the modeldb untouched"""
    st = open(MODELDB, encoding="latin-1", newline="").read()
    _, _, E = parse(st)
    n = 0
    for e in sorted([e for e in E if e['name'].lower() in UG1_USERS], key=lambda e: e['span'][0], reverse=True):
        s, t = e['span']
        seg = st[s:t]
        new = seg.replace(f"{len(REL)} {REL} ", f"{len(REL_UG1)} {REL_UG1} ")
        if new != seg:
            st = st[:s] + new + st[t:]; n += 1
    c2, _, E2 = parse(st)
    assert len(E2) == len(E)
    open(MODELDB, "w", encoding="latin-1", newline="").write(st)
    return n


if __name__ == "__main__":
    os.makedirs(BK, exist_ok=True)
    src = os.path.join(BK, os.path.basename(REL))
    if not os.path.exists(src):
        shutil.copy2(P(REL), src)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MODELDB, os.path.join(BK, "battle_models.modeldb"))
    original, hdr = texio.load(src)
    faces = face_masks()
    for name, rel in (("base", REL), ("ug1", REL_UG1)):
        sheet = original.convert("RGBA").copy()
        for k, box in FACES.items():
            sheet.paste(repaint(sheet.crop(box), SETS[name][k], faces[k]), box[:2])
        save_tc(P(rel), sheet, hdr)
        if "--preview" in sys.argv:
            sheet.convert("RGB").crop((0, 320, 800, 1024)).save(sys.argv[sys.argv.index("--preview") + 1] + f"_{name}.png")
        print("written", rel)
    print("modeldb entries pointed at the ug1 sheet:", point_ug1_users())
