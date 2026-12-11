"""City arms on the Burgensis (Burgher school) shields (2026-11-17, user: "city of gdansk, Krakow, Poznan, Gniezno,
Rzeszow, Warszawa. We'll use them as the six shield variants for burgensis units").
The Burgher units are the CRPFR rework (burgher_rework.py): crp_<short>_<hre|brand|teut> models whose shields are
random shield0 variants ("heater heraldic_63..", "kite pattern_44..", "pavise passive_48") on the sheets
Final Heater/Kite/European CB Gun/Special Heads _hre|_branderburg and Final Kite_teutonic_order - used by Burgher models
only, so they are painted IN PLACE (every faction line, merc included, sees them).
Every outward shield face on those sheets gets one of the six city arms (cycled), fitted whole inside the face (the
arms' own outline removed by colour, Krakow's crown above the shield removed), its colours carried to the face's
edge, the edge slightly darkened as a rim.
Arms: flag_sources/city_arms (Commons, public domain; Warsaw = the 1944-1989 crownless drawing, CC BY 4.0 Sangjinhwa).
usage: python burgher_shields.py <SS6.3 mod dir> [--preview dir]
Backup: data/_backup_burgher_shields_2026-11-17/ (original sheets; every run starts from them)."""
import sys, os, re, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse
from m2mesh import Mesh

SS = sys.argv[1]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
BK = os.path.join(D, "_backup_burgher_shields_2026-11-17")
HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = os.path.join(HERE, "flag_sources", "city_arms")
CITIES = ["gdansk", "krakow", "poznan_shield", "gniezno_shield", "rzeszow", "warszawa"]
SIZE = 2048                      # the shield sheets, their normals and the bodies of the models that carry them
BURGHER_UNITS = ["Swordsmen of Empire Hv", "Handgunners Hv", "Swordsmen of Empire mounted Hv", "Swordsmen of Empire",
                 "Handgunners", "Swordsmen of Empire mounted", "Halberdmen", "Empire archers", "dismounted Reiksguard",
                 "Reiksguard", "Knights of origo", "Ostland spearman"]
# "Kislev Grifon legio" (Knights of the Order) left 2026-11-17: they carry the Order champion's shields (cw_round2.py C)


def burgher_models(edu):
    out = set()
    for b in re.split(r'(?m)^(?=type\s)', edu):
        m = re.match(r'type\s+([^\r\n]+?)\s*$', b, re.M)
        if not m or m.group(1) not in BURGHER_UNITS:
            continue
        ms = re.findall(r'(?m)^\s{8}(\w+)\s*$', b) + re.findall(r'(?m)^soldier\s+(\w+)', b)
        ms += [x.strip() for l in re.findall(r'(?m)^armour_ug_models\s+([^\r\n]+)', b) for x in l.split(",")]
        out |= {x.lower() for x in ms}
    return out


def shape_turns(fm):
    """up from the outline: a kite / heater narrows at its foot; symmetric outlines (pavise, round) stay as drawn"""
    def ends(m):
        w = m.sum(1).astype(float); n = max(1, len(w) // 5)
        return w[:n].mean(), w[-n:].mean()
    top, bottom = ends(fm); left, right = ends(fm.T)
    cands = [(bottom / max(top, 1), 0), (top / max(bottom, 1), 2), (right / max(left, 1), 1), (left / max(right, 1), 3)]
    ratio, turns = min(cands)
    return turns if ratio < 0.6 else 0


def faces_of(mesh, W, H, half=1):
    """outward face of every shield-category group: [(box, mask, turns)]. half: 1 = attachment sheet (u >= 0.5),
    0 = body sheet (u < 0.5; TESTWUP High Rock shields, tw_build/batch2_polish.py)"""
    uv = mesh.array(0); pos = mesh.positions(); centre = pos.mean(0)
    out = []
    for g in mesh.groups:
        if "shield" not in g.cat.lower():
            continue
        tris = []
        for tr in g.tris:
            p = [struct.unpack_from("<2f", uv, i * 8) for i in tr]
            if all((u >= .5) == bool(half) for u, v in p) and all(-0.01 <= v <= 1.01 for u, v in p):
                tris.append((tr, [((2 * u - half) * W, v * H) for u, v in p]))
        if not tris:
            continue
        mask = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(mask)
        for tr, q in tris:
            dr.polygon(q, fill=255)
        lab, n = ndimage.label(np.asarray(mask) > 0)
        best = None
        for k in range(1, n + 1):
            sel = [(tr, q) for tr, q in tris
                   if lab[min(H - 1, int(np.mean([y for _, y in q]))), min(W - 1, int(np.mean([x for x, _ in q])))] == k]
            if len(sel) < 4:
                continue
            N = np.array([np.cross(*(pos[list(tr)][1:] - pos[list(tr)][0])) for tr, _ in sel]).sum(0)
            c = np.array([pos[list(tr)].mean(0) for tr, _ in sel]).mean(0)
            area = int((lab == k).sum())
            if float(N @ (c - centre)) > 0 and (best is None or area > best[0]):
                ys, xs = np.nonzero(lab == k)
                box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
                fm = (lab == k)[box[1]:box[3], box[0]:box[2]]
                best = (area, box, fm)
        if best and best[0] > 400:
            out.append((best[1], best[2], shape_turns(best[2])))
    return out


def arms_content(key):
    """the city arms without their outline (by colour: the outline ring, near the edge, joined to it) and, for
    Krakow, without the crown above the shield -> (RGB image, inside mask)"""
    a = np.asarray(Image.open(os.path.join(ARMS, key + ".png")).convert("RGBA")).astype(int)
    al = a[..., 3] > 128
    if key == "krakow":   # the crown above the shield: cut at the first row where the blue field spans the shield
        blue = al & (a[..., 2] > 150) & (a[..., 0] < 60)
        frac = blue.sum(1) / np.maximum(al.sum(1), 1)
        r0 = int(np.argmax(frac > 0.4))
        al = al.copy(); al[:r0] = False
    inside = al
    # border rings by colour, up to two (an outline, then e.g. Gniezno's white edging): a ring whose colour is the
    # field's own is not a border and ends the loop
    for _ in range(2):
        dist = ndimage.distance_transform_edt(inside)
        ring = inside & (dist <= 3)
        cart = np.median(a[ring][:, :3], axis=0)
        # the field: a band just inside the edge (the centre is the charge - Gniezno's big white eagle)
        core = inside & (dist > 0.07 * inside.shape[1]) & (dist < 0.13 * inside.shape[1])
        q = (a[core][:, :3] // 24); v, cnt = np.unique(q, axis=0, return_counts=True)
        field = a[core][:, :3][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
        if np.abs(cart - field).max() < 60:
            break
        cm = inside & (dist < 0.08 * inside.shape[1]) & (np.abs(a[..., :3] - cart).max(2) < 60)
        lab, _ = ndimage.label(cm)
        cm = np.isin(lab, list(set(np.unique(lab[ring & cm])) - {0}))
        inside = inside & ~ndimage.binary_dilation(cm, iterations=1)
        lab2, n2 = ndimage.label(inside)
        inside = ndimage.binary_fill_holes(lab2 == 1 + int(np.argmax(ndimage.sum(inside, lab2, range(1, n2 + 1)))))
    ys, xs = np.nonzero(inside)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    # the field colour for the rest of the face: a band just inside the cleaned edge (not the edge pixels themselves,
    # which carry the removed border's anti-aliasing: Gniezno came out grey)
    dist = ndimage.distance_transform_edt(inside)
    band = inside & (dist > 0.03 * inside.shape[1]) & (dist < 0.09 * inside.shape[1])
    q = (a[band][:, :3] // 24); v, cnt = np.unique(q, axis=0, return_counts=True)
    fieldc = a[band][:, :3][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
    if key == "krakow":   # its brick walls reach the edge; the field is the blue behind the gate
        fieldc = np.array([0, 108, 183], float)
    return Image.fromarray(a[y0:y1, x0:x1, :3].astype(np.uint8)), inside[y0:y1, x0:x1], fieldc


CACHE = {}


def paint(orig, face, key):
    """face (upright) filled with the city arms; the face's own edge darkened a little like a rim"""
    if key not in CACHE:
        CACHE[key] = arms_content(key)
    c, ins, fieldc = CACHE[key]
    H, W = face.shape
    margin = max(2, int(0.06 * min(W, H)))
    area = ndimage.binary_erosion(face, iterations=margin)
    if area.sum() < 100:
        return orig
    ys, xs = np.nonzero(area); X0, Y0, X1, Y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    cx = (X0 + X1) / 2
    for k in np.linspace(1.0, 0.5, 26):                      # the whole arms inside (6% of their outline may overhang)
        w = max(4, int((X1 - X0) * k)); h = max(4, int(c.height * w / c.width))
        x, y = int(cx - w / 2), int(Y0 + 1)
        if y + h > H:
            continue
        m = np.asarray(Image.fromarray((ins * 255).astype(np.uint8)).resize((w, h), Image.NEAREST)) > 0
        if (m & ~area[y:y + h, x:x + w]).sum() <= 0.06 * m.sum():
            break
    img = np.asarray(rs(c.convert("RGBA"), (w, h))).astype(np.float32)[..., :3]
    canvas = np.zeros((H, W, 3), np.float32); known = np.zeros((H, W), bool)
    canvas[y:y + h, x:x + w] = img; known[y:y + h, x:x + w] = m
    edge = known & ~ndimage.binary_erosion(known, iterations=max(2, w // 40))
    q = (canvas[edge] // 24).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
    # the rest of the face in the arms' main edge colour, flat (carrying edge pixels outward streaked down the tall
    # kites: white trails under Gniezno, blue/yellow under Krakow)
    big = np.where(known[..., None], canvas, np.asarray(fieldc, np.float32))
    # soft, not crunchy (user: "crunchy as fuck"): no grain overlay, a light blur after the downscale, and the face's
    # edge darkened like a rim
    big = np.asarray(Image.fromarray(np.clip(big, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)
    rim = np.clip(ndimage.distance_transform_edt(face) / max(2.0, 0.05 * min(W, H)), 0, 1)
    f = big * (0.62 + 0.38 * rim[..., None])
    out = orig.convert("RGBA").copy()
    fa = np.asarray(out).copy()
    fa[face, :3] = np.clip(f[face], 0, 255).astype(np.uint8)
    return Image.fromarray(fa, "RGBA")


if __name__ == "__main__":
    st = open(os.path.join(D, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
    _, _, E = parse(st)
    entries = {e['name'].lower(): e for e in E}
    edu = open(os.path.join(D, "export_descr_unit.txt"), encoding="latin-1").read()
    models = sorted(m for m in burgher_models(edu) if m in entries)
    sheet_faces, norms, bodies = {}, set(), set()
    for mn in models:
        e = entries[mn]
        mesh = Mesh(P(e['lods'][0][0]))
        if not any("shield" in g.cat.lower() for g in mesh.groups):
            continue
        sheets = {a[1] for a in e['att']}
        for sh in sheets:
            if not os.path.exists(P(sh)):
                continue
            for box, fm, turns in faces_of(mesh, SIZE, SIZE):
                sheet_faces.setdefault(sh, {})[box] = (fm, turns)
            norms.update(a[2] for a in e['att'] if a[1] == sh and a[2])
        bodies.update(x for t in e['tex'] for x in t[1:3] if x)
    os.makedirs(BK, exist_ok=True)
    # 2048: the CRPFR shield faces are tiny on 1024 sheets (a kite is 60x124 px) and a city's arms turned to mush;
    # M2EX resamples the attachment half to the BODY texture's size, so the bodies (and all normals) go to 2048 too.
    # Upscaled from the backed-up originals every run.
    for rel in sorted(norms | bodies):
        if not os.path.exists(P(rel)):
            continue
        bk = os.path.join(BK, os.path.basename(rel))
        if not os.path.exists(bk):
            shutil.copy2(P(rel), bk)
        im, hdr = texio.load(bk)
        if im.size != (SIZE, SIZE):
            save_tc(P(rel), rs(im.convert("RGBA"), (SIZE, SIZE)), hdr)
    print("bodies/normals at", SIZE, ":", len(norms | bodies))
    prev = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    total = 0
    for sh, faces in sorted(sheet_faces.items()):
        bk = os.path.join(BK, os.path.basename(sh))
        if not os.path.exists(bk):
            shutil.copy2(P(sh), bk)
        sheet, hdr = texio.load(bk); sheet = rs(sheet.convert("RGBA"), (SIZE, SIZE))
        # overlapping boxes (the same face listed by several groups/models) are painted once
        done_boxes = []
        k = 0
        for box, (fm, turns) in sorted(faces.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            if any(abs(box[0] - b[0]) < 6 and abs(box[1] - b[1]) < 6 for b in done_boxes):
                continue
            done_boxes.append(box)
            crop = sheet.crop(box)
            up = crop.rotate(-90 * turns, expand=True)
            res = paint(up, np.rot90(fm, k=-turns), CITIES[k % len(CITIES)]).rotate(90 * turns, expand=True)
            sheet.paste(res, box[:2]); k += 1
        save_tc(P(sh), sheet, hdr)
        total += k
        if prev:
            os.makedirs(prev, exist_ok=True)
            sheet.convert("RGB").resize((sheet.width // 2, sheet.height // 2)).save(os.path.join(prev, os.path.basename(sh) + ".png"))
        print(f"{sh.split('/')[-1]}: {k} shield faces")
    print("faces painted:", total)
