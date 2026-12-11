"""SUPERSEDED 2026-11-17 by eneidain_shields.py (all Commonwealth Eneidain units; do not rerun this one - it would
repaint 3 sheets with its older, hand-set faces).
Black shields with the Commonwealth symbols for "Eneidain Heavy Infantry (Swords)" (EDU Dunedain Heavy Infantry B,
a mixed unit of gondor_infantry(_ug1/_ug2), aum_arnor_heavy_maa(_upg1) and swan_infantry) - 2026-11-17, user: "a black
shield but with those upg1-like symbols" (the upgraded Polish knights' set).
Only the COMMONWEALTH texture line of those models changes (copies of their attachment sheets, *_cw_diff.texture):
Gondor, Arnor, Dol Amroth etc. keep their own shields. Shield faces (attachment sheet, 1024):
  gondor_infantry / _ug1   (6, 731, 172, 1012)   Crown eagle        gondor_infantry_ug2 (466, 691, 631, 972)  quartered
  aum_arnor_heavy_maa(+upg1) (8, 647, 392, 863)  Pogon (kite stored sideways: its top is the sheet's left)
  swan_infantry shield_1 (226, 4, 442, 314) Pahonia, shield_2 (448, 4, 664, 314) tryzub, shield_3 (6, 319, 222, 629) quartered
The field (and the old charge, painted out from the nearest plain field) turns black keeping the painted wear; rims stay.
usage: python dunedain_shields.py <SS6.3 mod dir> [--preview out.png]
Backup: data/_backup_dunedain_shields_2026-11-17/ (modeldb). The original sheets are untouched (copies are written)."""
import sys, os, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc
from modeldb import parse
import shield_crests as sc          # charges and fitting (needs the mod dir as argv[1] too)

SS = sys.argv[1]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
BK = os.path.join(D, "_backup_dunedain_shields_2026-11-17")
BLACK = np.array([24, 24, 27], np.float32)
SHEETS = {   # sheet -> its copy, [(face box, mesh group to take the outline from (model, group), design, quarter turns)]
    "unit_models/_Units/NGU/attachments/soldiers_attachments_diff.texture": (
        "unit_models/_Units/NGU/attachments/soldiers_attachments_cw_diff.texture",
        [((6, 731, 172, 1012), ("gondor_infantry", "shield_1"), "eagle", 0),
         ((466, 691, 631, 972), ("gondor_infantry_ug2", "shield_1"), "quartered", 0)]),
    "unit_models/AttachmentSets/arnor_diff.texture": (
        "unit_models/AttachmentSets/arnor_cw_diff.texture",
        [((8, 647, 392, 863), ("aum_arnor_heavy_maa", "shield02"), "pogon", 1)]),
    "unit_models/_Units/NGU/attachments/DA_swan_knights_attachments_diff.texture": (
        "unit_models/_Units/NGU/attachments/DA_swan_knights_attachments_cw_diff.texture",
        [((226, 4, 442, 314), ("swan_infantry", "shield_1"), "pahonia", 0),
         ((448, 4, 664, 314), ("swan_infantry", "shield_2"), "tryzub", 0),
         ((6, 319, 222, 629), ("swan_infantry", "shield_3"), "quartered", 0)]),
}
MODELS = ["gondor_infantry", "gondor_infantry_ug1", "gondor_infantry_ug2", "aum_arnor_heavy_maa", "aum_arnor_heavy_maa_upg1",
          "swan_infantry"]


def face_mask(entries, model, group, box):
    from m2mesh import Mesh
    m = Mesh(P(entries[model]['lods'][0][0])); uv = m.array(0)
    g = [x for x in m.groups if x.name == group][0]
    mask = Image.new("L", (1024, 1024), 0); d = ImageDraw.Draw(mask)
    for tr in g.tris:
        q = [((2 * u - 1) * 1024, v * 1024) for u, v in (struct.unpack_from("<2f", uv, i * 8) for i in tr)]
        if all(box[0] - 2 <= x <= box[2] + 2 and box[1] - 2 <= y <= box[3] + 2 for x, y in q):
            d.polygon(q, fill=255)
    return np.asarray(mask.crop(box)) > 0


def paint(orig, face, design):
    """orig/face upright; the dark field (and what it encloses: the old charge) becomes black with the wear kept"""
    a = np.asarray(orig.convert("RGB")).astype(np.float32)
    lum = a.mean(2)
    dark = face & (lum < 110) & (a.max(2) - a.min(2) < 90)
    dark = ndimage.binary_opening(dark, iterations=1)
    lab, n = ndimage.label(dark)
    field = lab == 1 + int(np.argmax(ndimage.sum(dark, lab, range(1, n + 1))))
    # the rim: bright grey (silver) pixels joined to the face's edge; everything else on the face is field or old
    # charge (gold stars touching the rim were left behind by a fill-holes rule)
    sat = a.max(2) - a.min(2)
    silver = face & (lum >= 90) & (sat < 45)
    border = face & ~ndimage.binary_erosion(face, iterations=3)
    lab2, _ = ndimage.label(silver | border)
    rim = np.isin(lab2, list(set(np.unique(lab2[border])) - {0})) & (silver | border)
    rim &= ndimage.distance_transform_edt(face) <= 28              # only the real rim band, not what touches it
    gold = face & (sat > 50) & (lum > 60)                          # old gold charges (Arnor's stars)
    inside = ndimage.binary_fill_holes(field) | (face & ~ndimage.binary_dilation(rim, iterations=2))
    inside |= ndimage.binary_dilation(gold, iterations=3) & face & ~rim
    inside = ndimage.binary_fill_holes(inside) & face
    plain = ndimage.binary_erosion(field, iterations=3)
    plain &= ~ndimage.binary_dilation(inside & ~field, iterations=4)
    _, (iy, ix) = ndimage.distance_transform_edt(~plain, return_indices=True)
    l2 = np.asarray(Image.fromarray(lum[iy, ix].astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
    l2 = np.where(plain, lum, l2)
    wear = np.clip(l2 / max(1.0, l2[inside].mean()), 0.6, 1.5)[..., None]
    f = BLACK * wear
    fld = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
    area = ndimage.binary_erosion(inside, iterations=4)
    ys, xs = np.nonzero(area); X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    if design == "quartered":
        mx, my = (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.46
        for (bx0, by0, bx1, by1), ch in zip([(X0, Y0, mx, my), (mx, Y0, X1, my), (X0, my, mx, Y1), (mx, my, X1, Y1)],
                                            [sc.EAGLE, sc.POGON, sc.POGON, sc.EAGLE]):
            sc.place(fld, ch, sc.usable(area, bx0 + 3, by0 + 3, bx1 - 3, by1 - 3))
        dr = ImageDraw.Draw(fld)
        lines = Image.new("L", fld.size, 0); dl = ImageDraw.Draw(lines)
        dl.line([(mx, Y0), (mx, Y1)], fill=255, width=2); dl.line([(X0, my), (X1, my)], fill=255, width=2)
        lm = (np.asarray(lines) > 0) & area
        fa = np.asarray(fld).copy(); fa[lm, :3] = (150, 150, 155); fld = Image.fromarray(fa, "RGBA")   # silver division
    else:
        ch = {"pogon": sc.POGON, "eagle": sc.EAGLE, "pahonia": sc.PAHONIA, "tryzub": sc.TRIDENT}[design]
        sc.place_fit(fld, ch, area, (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.42, {"tryzub": 0.5}.get(design, 0.7) * (X1 - X0))
    out = orig.convert("RGBA").copy()
    out.paste(fld, (0, 0), Image.fromarray((inside * 255).astype(np.uint8)))
    return out


if __name__ == "__main__":
    st = open(MODELDB, encoding="latin-1", newline="").read()
    _, _, E = parse(st)
    entries = {e['name'].lower(): e for e in E}
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MODELDB, os.path.join(BK, "battle_models.modeldb"))
    previews = []
    for src, (dst, faces) in SHEETS.items():
        sheet, hdr = texio.load(P(src)); sheet = sheet.convert("RGBA")
        for box, (model, group), design, turns in faces:
            fm = face_mask(entries, model, group, box)
            crop = sheet.crop(box)
            up = crop.rotate(-90 * turns, expand=True)                 # upright: the shield's top up
            fup = np.rot90(fm, k=-turns)                               # clockwise, like PIL's rotate(-90)
            done = paint(up, fup, design).rotate(90 * turns, expand=True)
            sheet.paste(done, box[:2])
            previews.append(done.convert("RGB"))
        save_tc(P(dst), sheet, hdr)
        print("written", dst)
    # the commonwealth lines of the six models read the copies
    n = 0
    for e in sorted([entries[m] for m in MODELS], key=lambda e: e['span'][0], reverse=True):
        s, t = e['span']; seg = st[s:t]
        for src, (dst, _) in SHEETS.items():
            for f, dpath, nm, z in e['att']:
                if f.strip() == "commonwealth" and dpath == src:
                    import re
                    pat = re.compile(r"(%d %s \r?\n)%d %s " % (len(f), re.escape(f), len(src), re.escape(src)))
                    assert len(pat.findall(seg)) == 1, (e['name'], src)
                    seg = pat.sub(lambda m: m.group(1) + f"{len(dst)} {dst} ", seg); n += 1
        st = st[:s] + seg + st[t:]
    _, _, E2 = parse(st)
    assert len(E2) == len(E)
    open(MODELDB, "w", encoding="latin-1", newline="").write(st)
    print("commonwealth lines repointed:", n)
    if "--preview" in sys.argv:
        W = sum(p.width for p in previews) + 10 * len(previews); H = max(p.height for p in previews)
        o = Image.new("RGB", (W, H), (30, 30, 30)); x = 0
        for p in previews: o.paste(p, (x, 0)); x += p.width + 10
        o.save(sys.argv[sys.argv.index("--preview") + 1])
