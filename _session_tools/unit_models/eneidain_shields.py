"""Black shields with the Commonwealth symbols on EVERY Commonwealth Eneidain unit (2026-11-17, user: "the
commonwealth-facing units are changed and original ones are untouched" - "commonwealth enedain have the same shields as
gondor"). Replaces dunedain_shields.py (which only did Eneidain Heavy Infantry (Swords)).
Units: EDU types "Dunedain ..." that the Commonwealth owns (the shield-less pikes, archers and arquebusiers are skipped
by having no shield groups / being listed in SKIP_UNITS; the Legionnaires' scuta were added 2026-11-17).
For every model of those units and every mesh group named *shield* (not sheathed weapons in the shield slot):
  - the group's texture islands on the attachment half; the OUTWARD one = its normal points away from the model's
    centre (the other is the inside of the shield)
  - its upright orientation from 3D: the model's up (head minus legs) against the island's sheet axes -> quarter turns
  - painted: rim (silver joined to the edge) kept, the rest black with the cloth's wear, one of the five Commonwealth
    symbols (Crown eagle, Pogon, quartered arms, Pahonia, tryzub) cycled over the sheet's faces
Commonwealth-only: every involved sheet is copied to <name>_cw_diff.texture (built from the ORIGINAL sheet every run)
and only the commonwealth attachment line of the involved models is repointed; other factions keep the originals.
usage: python eneidain_shields.py <SS6.3 mod dir> [--preview dir]
Backup: data/_backup_eneidain_shields_2026-11-17/battle_models.modeldb."""
import sys, os, re, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc
from modeldb import parse
import shield_crests as sc

SS = sys.argv[1]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
BK = os.path.join(D, "_backup_eneidain_shields_2026-11-17")
BLACK = np.array([24, 24, 27], np.float32)
SYMBOLS = ["eagle", "pogon", "quartered", "pahonia", "tryzub"]
SKIP_UNITS = {"Dunedain Arquebusier Company"}          # Legionnaires added 2026-11-17 (scuta, gold rims)
GOLD_RIM = ("Weapons6.texture", "Weapons7.texture")       # DBM Roman sheets: the scuta have gold rims, not silver
SHEET = 1024


def cw_copy(path):
    """X_diff.texture -> X_cw_diff.texture; a sheet without _diff (DBM Weapons6.texture) -> X_cw.texture"""
    if re.search(r"_cw(_diff)?\.texture$", path):
        return path
    return re.sub(r"_diff\.texture$", "_cw_diff.texture", path) if path.endswith("_diff.texture") else path[:-len(".texture")] + "_cw.texture"


def original(path):
    return re.sub(r"_cw(_diff)?\.texture$", lambda m: (m.group(1) or "") + ".texture", path)


def involved_models(edu):
    out = set()
    for b in re.split(r'(?m)^(?=type\s)', edu):
        m = re.match(r'type\s+([^\r\n]+?)\s*$', b, re.M)
        if not m or not m.group(1).startswith("Dunedain") or m.group(1) in SKIP_UNITS:
            continue
        own = [x.strip() for x in re.search(r'(?m)^ownership\s+([^\r\n]+)', b).group(1).split(",")]
        if "commonwealth" not in own:
            continue
        ms = re.findall(r'(?m)^\s{8}(\w+)\s*$', b) + re.findall(r'(?m)^soldier\s+(\w+)', b)
        ms += [x.strip() for l in re.findall(r'(?m)^armour_ug_models\s+([^\r\n]+)', b) for x in l.split(",")]
        out |= {x.lower()[:-3] if x.lower().endswith("_cw") else x.lower() for x in ms}   # a rerun reads the clones
    return out


def shape_turns(fm):
    """which way is up, from the shield's own outline: a kite / heater narrows at its foot. (The rest pose holds the arm
    out, so 3D 'up' says nothing about an arm-held shield.) Symmetric outlines (round, tower) stay as drawn."""
    def ends(m):
        w = m.sum(1).astype(float); n = max(1, len(w) // 5)
        return w[:n].mean(), w[-n:].mean()
    top, bottom = ends(fm); left, right = ends(fm.T)
    cands = [(bottom / max(top, 1), 0), (top / max(bottom, 1), 2), (right / max(left, 1), 1), (left / max(right, 1), 3)]
    ratio, turns = min(cands)
    return turns if ratio < 0.6 else 0


def faces_of(mesh):
    """[(group name, box, face mask (box-sized), quarter turns)] for the outward face of every shield group"""
    uv = mesh.array(0); pos = mesh.positions()
    head = [i for g in mesh.groups if "head" in g.cat.lower() for t in g.tris for i in t]
    legs = [i for g in mesh.groups if "leg" in g.cat.lower() for t in g.tris for i in t]
    centre = pos.mean(0)
    up = (pos[head].mean(0) - pos[legs].mean(0)) if head and legs else np.array([0, 0, 1.0])
    up = up / np.linalg.norm(up)
    out = []
    for g in mesh.groups:
        if "shield" not in g.name.lower() or "sheath" in g.name.lower() or "belt" in g.name.lower():
            continue
        tris = []
        for tr in g.tris:
            p = [struct.unpack_from("<2f", uv, i * 8) for i in tr]
            if all(u >= .5 for u, v in p) and all(-0.01 <= v <= 1.01 for u, v in p):
                tris.append((tr, [((2 * u - 1) * SHEET, v * SHEET) for u, v in p]))
        if not tris:
            continue
        mask = Image.new("L", (SHEET, SHEET), 0); dr = ImageDraw.Draw(mask)
        for tr, q in tris:
            dr.polygon(q, fill=255)
        lab, n = ndimage.label(np.asarray(mask) > 0)
        best = None
        for k in range(1, n + 1):
            sel = [(tr, q) for tr, q in tris if lab[min(SHEET - 1, int(np.mean([y for _, y in q]))), min(SHEET - 1, int(np.mean([x for x, _ in q])))] == k]
            if len(sel) < 4:
                continue
            P3 = np.array([pos[list(tr)].mean(0) for tr, _ in sel])
            N = np.array([np.cross(*(pos[list(tr)][1:] - pos[list(tr)][0])) for tr, _ in sel]).sum(0)
            N /= np.linalg.norm(N) + 1e-9
            c = P3.mean(0)
            facing = float(N @ (c - centre))
            area = int((lab == k).sum())
            if facing > 0 and (best is None or area > best[0]):
                ys, xs = np.nonzero(lab == k)
                box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
                fm = (lab == k)[box[1]:box[3], box[0]:box[2]]
                best = (area, box, fm, shape_turns(fm))
        if best:
            out.append((g.name, best[1], best[2], best[3]))
    return out


def paint(orig, face, design, gold_rim=False):
    """orig/face upright: rim kept, everything else black with the cloth's wear, the symbol on top"""
    a = np.asarray(orig.convert("RGB")).astype(np.float32)
    lum = a.mean(2); sat = a.max(2) - a.min(2)
    silver = face & (lum >= 90) & (sat < 45)
    if gold_rim:
        silver |= face & (lum >= 80) & (a[..., 0] > a[..., 2] + 40) & (a[..., 1] > a[..., 2] + 15)
    border = face & ~ndimage.binary_erosion(face, iterations=3)
    lab, _ = ndimage.label(silver | border)
    rim = np.isin(lab, list(set(np.unique(lab[border])) - {0})) & (silver | border)
    rim &= ndimage.distance_transform_edt(np.pad(face, 1))[1:-1, 1:-1] <= max(6, 0.1 * min(face.shape))   # pad: the crop edge is outside
    inside = ndimage.binary_fill_holes(face & ~ndimage.binary_dilation(rim, iterations=2)) & face
    if inside.sum() < 200:
        return orig
    q = (a[inside] // 24).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
    fieldc = a[inside][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
    field = inside & (np.abs(a - fieldc).max(2) < 45)
    plain = ndimage.binary_erosion(field, iterations=2) & ~ndimage.binary_dilation(inside & ~field, iterations=3)
    if plain.sum() < 50:
        plain = inside
    _, (iy, ix) = ndimage.distance_transform_edt(~plain, return_indices=True)
    l2 = np.asarray(Image.fromarray(np.clip(lum[iy, ix], 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
    l2 = np.where(plain, lum, l2)
    wear = np.clip(l2 / max(1.0, l2[inside].mean()), 0.6, 1.5)[..., None]
    fld = Image.fromarray(np.clip(BLACK * wear, 0, 255).astype(np.uint8)).convert("RGBA")
    area = ndimage.binary_erosion(inside, iterations=3)
    ys, xs = np.nonzero(area)
    if len(xs):
        X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        if design == "quartered":
            mx, my = (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.46
            for (bx0, by0, bx1, by1), ch in zip([(X0, Y0, mx, my), (mx, Y0, X1, my), (X0, my, mx, Y1), (mx, my, X1, Y1)],
                                                [sc.EAGLE, sc.POGON, sc.POGON, sc.EAGLE]):
                sc.place(fld, ch, sc.usable(area, bx0 + 2, by0 + 2, bx1 - 2, by1 - 2))
            lines = Image.new("L", fld.size, 0); dl = ImageDraw.Draw(lines)
            w = max(1, round(min(face.shape) / 110))
            dl.line([(mx, Y0), (mx, Y1)], fill=255, width=w); dl.line([(X0, my), (X1, my)], fill=255, width=w)
            fa = np.asarray(fld).copy(); fa[(np.asarray(lines) > 0) & area, :3] = (150, 150, 155); fld = Image.fromarray(fa, "RGBA")
        else:
            ch = {"pogon": sc.POGON, "eagle": sc.EAGLE, "pahonia": sc.PAHONIA, "tryzub": sc.TRIDENT}[design]
            sc.place_fit(fld, ch, area, (X0 + X1) / 2, Y0 + (Y1 - Y0) * 0.42, {"tryzub": 0.5}.get(design, 0.7) * (X1 - X0))
    out = orig.convert("RGBA").copy()
    out.paste(fld, (0, 0), Image.fromarray((inside * 255).astype(np.uint8)))
    return out


if __name__ == "__main__":
    from m2mesh import Mesh
    st = open(MODELDB, encoding="latin-1", newline="").read()
    _, _, E = parse(st)
    entries = {e['name'].lower(): e for e in E}
    edu = open(os.path.join(D, "export_descr_unit.txt"), encoding="latin-1").read()
    models = sorted(m for m in involved_models(edu) if m in entries)
    # sheet (original path) -> {box: (face mask, turns)} ; model -> its sheet
    sheets, users = {}, {}
    for mn in models:
        e = entries[mn]
        a = next((x for x in e['att'] if x[0].strip() == "commonwealth"), None)
        if not a:
            continue
        faces = faces_of(Mesh(P(e['lods'][0][0])))
        if not faces:
            continue
        src = original(a[1])
        assert cw_copy(src) != src, src
        users.setdefault(src, []).append(mn)
        for gname, box, fm, turns in faces:
            sheets.setdefault(src, {})[box] = (fm, turns)
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "battle_models.modeldb")):
        shutil.copy2(MODELDB, os.path.join(BK, "battle_models.modeldb"))
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    for src, faces in sheets.items():
        sheet, hdr = texio.load(P(src)); sheet = sheet.convert("RGBA")
        if sheet.size != (SHEET, SHEET):
            print("  skipped (not 1024):", src, sheet.size); continue
        for k, (box, (fm, turns)) in enumerate(sorted(faces.items(), key=lambda kv: (kv[0][1], kv[0][0]))):
            crop = sheet.crop(box)
            up = crop.rotate(-90 * turns, expand=True)
            done = paint(up, np.rot90(fm, k=-turns), SYMBOLS[k % len(SYMBOLS)], src.endswith(GOLD_RIM)).rotate(90 * turns, expand=True)
            sheet.paste(done, box[:2])
        save_tc(P(cw_copy(src)), sheet, hdr)
        if prev:
            os.makedirs(prev, exist_ok=True); sheet.convert("RGB").resize((512, 512)).save(os.path.join(prev, os.path.basename(src) + ".png"))
        print(f"{cw_copy(src)}: {len(faces)} faces, users {users[src]}")
    # the Commonwealth's units get their own model entries (see eneidain_clone.py: the mercenary flag makes both them and
    # Gondor's own units read the shared 'merc' texture line)
    import eneidain_clone
    n, sw = eneidain_clone.run(MODELDB, os.path.join(D, 'export_descr_unit.txt'), BK, users, sheets, cw_copy, original, SKIP_UNITS)
    print('model clones:', n, '| EDU units switched to them:', sw)
