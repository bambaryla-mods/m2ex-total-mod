"""Commonwealth shield round 2 (2026-11-17, user list). Sections (run all, or --only A,C,...):
  A  Professional Polonus Infantry: the six city arms (Burgher set) on every heater; own copy of the shared sheet
  B  Professional Polonus Heavy Cavalry: city arms on every model (heaters in place: theirs alone; kites copied, they are
     shared with Pospolite Ruszenie Mounted)
  C  Knights of the Order: the Order champion's actual heater shields transplanted (mesh + texture islands)
  D  Infantry / Cavalry Auxilia: SPQR on their shields (own copy of DBM Weapons4, shared with Spear Auxilia)
  E  Papal Guard with Spears: the simple heraldry redrawn crisp (colour clusters, smooth edges, 2048)
  F  Ruthenian Heavy Archers: base = only the tryzub round shield (mesh groups share its triangles); upgrade = crisp
  G  Thunderers: bucklers red, the Commonwealth arms (quartered Eagle / Pogon) on them; own copies of diffuse + normal
  H  Mounted Maniple: the white cloth on the body turned red
Every texture starts from data/_backup_cw_round2_2026-11-17 (originals, made on first run), so reruns are clean.
Sheets that get finer art go to 2048, and so do the bodies (and normals) of the models that use them (M2EX resamples
the attachment half to the body's size).
usage: python cw_round2.py <SS6.3 mod dir> [--only A,B] [--preview dir]"""
import sys, os, re, shutil, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage
import texio
from build_officer_flags_lib import save_tc, rs
from modeldb import parse
from m2mesh import Mesh
import burgher_shields as bs
import shield_crests as sc

SS = sys.argv[1]
D = os.path.join(SS, "data")
P = lambda rel: os.path.join(D, *rel.split("/"))
MODELDB = os.path.join(D, "unit_models", "battle_models.modeldb")
EDU = os.path.join(D, "export_descr_unit.txt")
BK = os.path.join(D, "_backup_cw_round2_2026-11-17")
SIZE = 2048
ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else set("ABCDEFGH")
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
FONT = "C:/Windows/Fonts/BOOKOSB.TTF"
os.makedirs(BK, exist_ok=True)


def entries():
    _, _, E = parse(open(MODELDB, encoding="latin-1", newline="").read())
    return {e['name'].lower(): e for e in E}


def bkpath(rel):
    return os.path.join(BK, rel.replace("/", "__"))


def original(rel):
    """the untouched file (backed up on first sight)"""
    b = bkpath(rel)
    if not os.path.exists(b):
        shutil.copy2(P(rel), b)
    return texio.load(b)


def up2048(rel):
    """a body / normal to 2048 in place (same look, finer sampling)"""
    if not os.path.exists(P(rel)):
        return
    im, hdr = original(rel)
    if im.size[0] < SIZE:
        save_tc(P(rel), rs(im.convert("RGBA"), (SIZE, SIZE)), hdr)


def bodies_up(ents, models):
    for mn in models:
        e = ents[mn]
        for t in e['tex']:
            for x in t[1:3]:
                if x:
                    up2048(x)
        for a in e['att']:
            if a[2]:
                up2048(a[2])


def copy_name(rel, tag):
    return re.sub(r"(_diff)?\.texture$", lambda m: f"_{tag}{m.group(1) or ''}.texture", rel)


def repoint(models, mapping):
    """every texture line of `models` naming a key of mapping names its value instead"""
    st = open(MODELDB, encoding="latin-1", newline="").read()
    _, _, E = parse(st)
    n = 0
    for e in sorted([e for e in E if e['name'].lower() in models], key=lambda e: e['span'][0], reverse=True):
        s0, t0 = e['span']; seg = st[s0:t0]
        for old, new in mapping.items():
            k = seg.count(f"{len(old)} {old} ")
            seg = seg.replace(f"{len(old)} {old} ", f"{len(new)} {new} "); n += k
        st = st[:s0] + seg + st[t0:]
    _, _, E2 = parse(st)
    assert len(E2) == len(E)
    open(MODELDB, "w", encoding="latin-1", newline="").write(st)
    return n


def unit_models(unit):
    edu = open(EDU, encoding="latin-1").read()
    for b in re.split(r"(?m)^(?=type\s)", edu):
        m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
        if m and m.group(1) == unit:
            ms = re.findall(r"(?m)^\s{8}(\w+)\s*$", b) + re.findall(r"(?m)^soldier\s+(\w+)", b)
            ms += [x.strip() for l in re.findall(r"(?m)^armour_ug_models\s+([^\r\n]+)", b) for x in l.split(",")]
            return sorted({x.lower() for x in ms})
    raise KeyError(unit)


def faces(ents, models, W):
    """{box: (mask, turns)} of every outward shield face of the models on a W-sized sheet (overlaps merged)"""
    out = {}
    for mn in models:
        for box, fm, t in bs.faces_of(Mesh(P(ents[mn]['lods'][0][0])), W, W):
            if not any(abs(box[0] - b[0]) < 6 and abs(box[1] - b[1]) < 6 for b in out):
                out[box] = (fm, t)
    return dict(sorted(out.items(), key=lambda kv: (kv[0][1], kv[0][0])))


def paint_faces(sheet, fcs, fn):
    for k, (box, (fm, turns)) in enumerate(fcs.items()):
        crop = sheet.crop(box).rotate(-90 * turns, expand=True)
        res = fn(crop, np.rot90(fm, k=-turns), k).rotate(90 * turns, expand=True)
        sheet.paste(res, box[:2])
    return sheet


def preview(name, sheet, fcs):
    if not PREV:
        return
    os.makedirs(PREV, exist_ok=True)
    tiles = [sheet.crop(b).convert("RGB") for b in fcs]
    if not tiles:
        return
    W = sum(t.width + 6 for t in tiles); H = max(t.height for t in tiles)
    o = Image.new("RGB", (W, H), (40, 40, 40)); x = 0
    for t in tiles:
        o.paste(t, (x, 0)); x += t.width + 6
    o.save(os.path.join(PREV, name + ".png"))


def sheet2048(rel):
    im, hdr = original(rel)
    im = im.convert("RGBA")
    return (rs(im, (SIZE, SIZE)) if im.size[0] < SIZE else im), hdr


def city_paint(crop, fm, k):
    return bs.paint(crop, fm, bs.CITIES[k % len(bs.CITIES)])


# ---------------------------------------------------------------------------------------------------------- A, B
def section_A(ents):
    ms = unit_models("Polonus Professional Infantry")
    src = "unit_models/AttachmentSets/Final Special Heads_poland_diff.texture"
    dst = copy_name(src, "city")
    sheet, hdr = sheet2048(src)
    f = faces(ents, ms, SIZE)
    save_tc(P(dst), paint_faces(sheet, f, city_paint), hdr)
    preview("A_polonus_infantry", sheet, f)
    bodies_up(ents, ms)
    print("A: faces", len(f), "| lines repointed", repoint(set(ms), {src: dst}))


def section_B(ents):
    ms = unit_models("Polonus Professional Heavy Cavalry")
    by_sheet = {}
    for mn in ms:
        for a in ents[mn]['att']:
            by_sheet.setdefault(a[1].replace("_city_diff.texture", "_diff.texture"), set()).add(mn)   # rerun: the original
    mapping = {}
    for k, (src, users) in enumerate(sorted(by_sheet.items())):
        sheet, hdr = sheet2048(src)
        f = faces(ents, sorted(users), SIZE)
        paint_faces(sheet, f, lambda c, fm, i, k=k: city_paint(c, fm, i + k))
        dst = copy_name(src, "city") if "/Final Kite_" in src else src     # kites are shared with Pospolite Mounted
        save_tc(P(dst), sheet, hdr)
        if dst != src:
            mapping[src] = dst
        if k < 2:
            preview(f"B_cav_{k}", sheet, f)
    bodies_up(ents, ms)
    print("B: sheets", len(by_sheet), "| lines repointed", repoint(set(ms), mapping))


# ---------------------------------------------------------------------------------------------------------- C
def section_C(ents):
    """the champion's real heater shields on the Knights of the Order (user: "the literal shields, not just painting"):
    his two shield groups (heater teutonic knight_35/_36, red with the white Order cross) are appended to every LOD of
    crp_ordcav0/1/2 - rigid on the same forearm bone (15), centred where the kite was - and the 10 random kite groups
    draw them alternately. Their texture islands (diffuse + normal, 2x) are packed into texels of the Order's own kite
    sheet that no other part of those models uses (the old kites free plenty)."""
    ms = unit_models("Kislev Grifon legio")
    rel = "unit_models/_Units/crpfr_burgher/AttachmentSets/Final Kite_teutonic_order_diff.texture"
    nrel = rel.replace("_diff.texture", "_norm.texture")
    for r in (rel, nrel):           # the true originals are in the Burgher backup (the live sheet carries city arms)
        b = bkpath(r)
        if not os.path.exists(b):
            src = os.path.join(D, "_backup_burgher_shields_2026-11-17", os.path.basename(r))
            shutil.copy2(src if os.path.exists(src) else P(r), b)
    sheet, hdr = sheet2048(rel)
    nsheet, nhdr = sheet2048(nrel)
    GW = SIZE
    champ = ents["knights_of_origo_champion"]
    cm = Mesh(P(champ['lods'][0][0]))
    catt, _ = texio.load(P(champ['att'][0][1])); cnrm, _ = texio.load(P(champ['att'][0][2]))
    SW = catt.size[0]; K = GW // SW                                  # source texels -> 2x on the 2048 sheet
    cgroups = [g for g in cm.groups if g.cat.lower().startswith("shield")]
    assert len(cgroups) == 2, [g.name for g in cgroups]
    need = sorted({i for g in cgroups for t in g.tris for i in t})
    CUV = np.frombuffer(cm.array(0), "<f4").reshape(-1, 2)
    assert CUV[need, 0].min() >= 0.5
    px = lambda uv: np.array([(2 * uv[..., 0] - 1) * SW, uv[..., 1] * SW]).T
    # texture islands of the source shield triangles (bbox merge)
    isl = []
    for g in cgroups:
        for t in g.tris:
            p = px(CUV[list(t)]); isl.append([p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max(), {*t}])
    merged = True
    while merged:
        merged = False; out = []
        while isl:
            r = isl.pop(); i = 0
            while i < len(isl):
                q = isl[i]
                if not (q[0] > r[2] + 2 or q[2] < r[0] - 2 or q[1] > r[3] + 2 or q[3] < r[1] - 2):
                    r = [min(r[0], q[0]), min(r[1], q[1]), max(r[2], q[2]), max(r[3], q[3]), r[4] | q[4]]; isl.pop(i); merged = True
                else:
                    i += 1
            out.append(r)
        isl = out
    # free texels: nothing of the three models (except their shields) maps there
    cov = Image.new("L", (GW, GW), 0); dr = ImageDraw.Draw(cov)
    for mn in ms:
        for lod in ents[mn]['lods']:
            m = Mesh(os.path.join(BK, lod[0].replace("/", "__")) if os.path.exists(bkpath(lod[0])) else P(lod[0]))
            uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
            for g in m.groups:
                if g.cat.lower().startswith("shield"):
                    continue
                for t in g.tris:
                    q = uv[list(t)]
                    if (q[:, 0] >= 0.5).all():
                        dr.polygon([((2 * u - 1) * GW, v * GW) for u, v in q], fill=255, outline=255)
    free = ~ndimage.binary_dilation(np.asarray(cov) > 0, iterations=8)
    PAD = 3
    place = {}
    sa = np.asarray(sheet).copy(); na = np.asarray(nsheet).copy()
    for r in sorted(isl, key=lambda r: -(r[3] - r[1])):
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        w, h = (sx1 - sx0) * K, (sy1 - sy0) * K
        spot = None
        for y in range(0, GW - h, 4):
            for x in range(0, GW - w, 4):
                if free[y:y + h, x:x + w].all():
                    spot = (x, y); break
            if spot:
                break
        assert spot, ("no room for shield island", w, h)
        dx, dy = spot
        free[dy:dy + h, dx:dx + w] = False
        sa[dy:dy + h, dx:dx + w] = np.asarray(rs(catt.convert("RGBA").crop((sx0, sy0, sx1, sy1)), (w, h)))
        na[dy:dy + h, dx:dx + w] = np.asarray(rs(cnrm.convert("RGBA").crop((sx0, sy0, sx1, sy1)), (w, h)))
        for v in r[4]:
            place[v] = (sx0, sy0, dx, dy)
    save_tc(P(rel), Image.fromarray(sa, "RGBA"), hdr)
    save_tc(P(nrel), Image.fromarray(na, "RGBA"), nhdr)
    CP = cm.positions()
    ccent = CP[need].mean(0)
    n = 0
    for mn in ms:
        for lod in ents[mn]['lods']:
            b = bkpath(lod[0])
            if not os.path.exists(b):
                shutil.copy2(P(lod[0]), b)
            m = Mesh(b)
            kites = [g for g in m.groups if g.cat.lower().startswith("shield")]
            TP = m.positions(); TB = m.bone_idx()
            kv = sorted({i for t in kites[0].tris for i in t})
            delta = (TP[kv].mean(0) - ccent).astype("<f4")
            bone = TB[kv[0]].tobytes()                                   # rigid on the kite's own bone
            arrays = [bytearray() for _ in range(m.narr)]
            for v in need:
                parts = cm.vertex_bytes(v)
                uv = np.frombuffer(parts[0], "<f4")
                sx0, sy0, dx, dy = place[v]
                p = px(uv[None])[0]
                parts[0] = np.array([0.5 + (dx + (p[0] - sx0) * K) / (2.0 * GW), (dy + (p[1] - sy0) * K) / GW], "<f4").tobytes()
                parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
                parts[3] = bone
                for i in range(m.narr):
                    arrays[i] += parts[i]
            first = m.append_vertices([bytes(x) for x in arrays], len(need))
            remap = {v: first + k for k, v in enumerate(need)}
            for k, g in enumerate(kites):
                g.tris = [tuple(remap[i] for i in t) for t in cgroups[k % 2].tris]
            assert m.N < 65536
            m.save(P(lod[0]))
            r2 = Mesh(P(lod[0])); assert max(max(t) for g in r2.groups for t in g.tris) < r2.N
            n += 1
    if PREV:
        os.makedirs(PREV, exist_ok=True)
        Image.fromarray(sa, "RGBA").convert("RGB").resize((1024, 1024)).save(os.path.join(PREV, "C_order_sheet.png"))
    print("C: islands", len(isl), "| meshes rebuilt", n, "| verts added per mesh", len(need))


# ---------------------------------------------------------------------------------------------------------- D
GOLD = np.array([214, 172, 64], np.float32)


def field_and_wear(a, inside):
    q = (a[inside] // 24).astype(int); v, cnt = np.unique(q, axis=0, return_counts=True)
    fieldc = a[inside][np.all(q == v[cnt.argmax()], axis=1)].mean(0)
    plain = inside & (np.abs(a - fieldc).max(2) < 40)
    plain = ndimage.binary_erosion(plain, iterations=1)
    if plain.sum() < 50:
        plain = inside
    lum = a.mean(2)
    _, (iy, ix) = ndimage.distance_transform_edt(~plain, return_indices=True)
    l2 = ndimage.gaussian_filter(lum[iy, ix], 2.5)
    wear = np.clip(l2 / max(1.0, l2[inside].mean()), 0.8, 1.2)[..., None]
    return fieldc, wear


def wreath(d, cx, cy, R, leaf, col, dark):
    """two laurel branches from the foot round both sides, open at the top"""
    for side in (-1, 1):
        for t in np.linspace(0.12, 0.88, 9):         # 0 = bottom, 1 = top
            ang = np.pi / 2 + side * t * np.pi * 0.95
            x, y = cx + R * np.cos(ang), cy + R * np.sin(ang)
            for off in (-1, 1):
                tang = ang + side * np.pi / 2
                ox, oy = x + off * leaf * 0.55 * np.cos(ang), y + off * leaf * 0.55 * np.sin(ang)
                ex = Image.new("L", (int(leaf * 4), int(leaf * 4)), 0)
                ImageDraw.Draw(ex).ellipse((leaf * 2 - leaf, leaf * 2 - leaf * 0.42, leaf * 2 + leaf, leaf * 2 + leaf * 0.42), fill=255)
                ex = ex.rotate(-np.degrees(tang + off * 0.5 * side), resample=Image.BICUBIC)
                d.append((ex, (int(ox - ex.width / 2), int(oy - ex.height / 2))))


def spqr_paint(crop, fm, k):
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    H, W = fm.shape
    dist = ndimage.distance_transform_edt(np.pad(fm, 1))[1:-1, 1:-1]
    rimw = max(3, 0.055 * W)
    inside = fm & (dist > rimw)
    fieldc, wear = field_and_wear(a, inside)
    ys, xs = np.nonzero(fm); cx, cy = xs.mean(), ys.mean()
    yy, xx = np.mgrid[:H, :W]
    rb = 0.115 * W
    boss = (xx - cx) ** 2 + (yy - cy) ** 2 <= rb ** 2
    f = np.where(inside[..., None], fieldc * wear, a)
    f = np.where(boss[..., None], a, f)
    img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
    S = 4                                                       # draw at 4x, then down: smooth edges
    lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    light = fieldc.mean() > 150
    ink = (120, 24, 24) if light else tuple(int(x) for x in GOLD)
    edge = (60, 30, 10)
    dl.ellipse(((cx - rb) * S, (cy - rb) * S, (cx + rb) * S, (cy + rb) * S), outline=ink + (255,), width=int(0.018 * W * S) + 1)
    leaves = []
    R = 0.29 * W
    wreath(leaves, cx * S, cy * S, R * S, 0.07 * W * S, ink, edge)
    for ex, pos in leaves:
        lay.paste(Image.new("RGBA", ex.size, edge + (230,)), pos, ex.filter(ImageFilter.MaxFilter(2 * S + 1)))
        lay.paste(Image.new("RGBA", ex.size, ink + (255,)), pos, ex)
    # SPQR above the wreath, as wide as the face allows
    for size in np.linspace(0.30, 0.12, 19):
        font = ImageFont.truetype(FONT, int(size * W * S))
        bb = dl.textbbox((0, 0), "SPQR", font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        ty = (cy - R) * S - 0.06 * H * S - th
        tx = cx * S - tw / 2
        box = (int(tx / S) - 2, int(ty / S) - 2, int((tx + tw) / S) + 2, int((ty + th) / S) + 2)
        if box[1] > 0 and inside[box[1]:box[3], max(0, box[0]):box[2]].all():
            break
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        dl.text((tx - bb[0] + dx * S / 2, ty - bb[1] + dy * S / 2), "SPQR", font=font, fill=edge + (200,))
    dl.text((tx - bb[0], ty - bb[1]), "SPQR", font=font, fill=ink + (255,))
    lay = lay.resize((W, H), Image.LANCZOS)
    la = np.asarray(lay).astype(np.float32)
    la[..., 3] *= inside
    img.alpha_composite(Image.fromarray(la.astype(np.uint8), "RGBA"))
    out = np.asarray(crop.convert("RGBA")).copy()
    out[fm, :3] = np.asarray(img)[fm, :3]
    return Image.fromarray(out, "RGBA")


def section_D(ents):
    ms = unit_models("Roman Swordsmen of Empire") + unit_models("Roman Swordsmen of Empire mounted")
    src = "unit_models/_Units/dbm_romans/Romans/Weapons4.texture"
    dst = copy_name(src, "spqr")
    sheet, hdr = original(src); sheet = sheet.convert("RGBA")
    f = faces(ents, ms, sheet.size[0])
    save_tc(P(dst), paint_faces(sheet, f, spqr_paint), hdr)
    preview("D_auxilia", sheet, f)
    print("D: faces", len(f), "| lines repointed", repoint(set(ms), {src: dst}))


# ---------------------------------------------------------------------------------------------------------- E, F
def kmeans(X, K, it=20):
    c = [X[np.argmin(X.sum(1))]]
    for _ in range(K - 1):
        d = np.min([((X - ci) ** 2).sum(1) for ci in c], axis=0)
        c.append(X[np.argmax(d)])
    c = np.array(c, np.float32)
    for _ in range(it):
        lab = np.argmin(((X[:, None] - c[None]) ** 2).sum(2), 1)
        c = np.array([X[lab == k].mean(0) if (lab == k).any() else c[k] for k in range(K)], np.float32)
    return c, lab


def crisp_paint(rim_frac, K=6):
    """flat colour regions (clusters merged when close, tiny ones dropped), edges smoothed at 4x and scaled down; the
    rim (outer band) is kept from the original"""
    def paint(crop, fm, k):
        a = np.asarray(crop.convert("RGB")).astype(np.float32)
        H, W = fm.shape
        dist = ndimage.distance_transform_edt(np.pad(fm, 1))[1:-1, 1:-1]
        inside = fm & (dist > rim_frac * W)
        sm = ndimage.gaussian_filter(a, (0.7, 0.7, 0))            # cloth grain out before clustering
        L = sm.mean(2, keepdims=True) + 1
        F = np.concatenate([sm / L * 100, L * 0.35], -1)          # chroma + a little brightness: shading stays one colour
        X = sm[inside]; Fx = F[inside]
        c, lab = kmeans(Fx, K)
        # merge close clusters, drop tiny ones
        keep = list(range(K))
        changed = True
        while changed:
            changed = False
            for i in keep:
                for j in keep:
                    if i < j and np.abs(c[i] - c[j]).max() < 22:
                        lab[lab == j] = i; keep.remove(j); changed = True; break
                if changed:
                    break
        for i in list(keep):
            if (lab == i).mean() < 0.012 and len(keep) > 2:
                keep.remove(i)
                rest = np.array(keep)
                sel = lab == i
                lab[sel] = rest[np.argmin(((Fx[sel][:, None] - c[rest][None]) ** 2).sum(2), 1)]
        cols = {i: np.median(X[lab == i], axis=0) for i in keep}
        full = np.full((H, W), -1); full[inside] = lab
        # labels outside the inside band: nearest inside label (so smoothing near the rim has data)
        _, (iy, ix) = ndimage.distance_transform_edt(full < 0, return_indices=True)
        full = full[iy, ix]
        S = 4
        stack = []
        for i in keep:
            m = Image.fromarray(((full == i) * 255).astype(np.uint8)).resize((W * S, H * S), Image.BILINEAR)
            stack.append(ndimage.gaussian_filter(np.asarray(m).astype(np.float32), 1.6 * S / 2))
        win = np.argmax(np.stack(stack), 0)
        rgb = np.zeros((H * S, W * S, 3), np.float32)
        for n, i in enumerate(keep):
            rgb[win == n] = cols[i]
        flat = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32)
        shade = ndimage.gaussian_filter(a.mean(2), 5)
        shade = np.clip(shade / max(1.0, shade[inside].mean()), 0.85, 1.12)[..., None]
        flat = flat * (0.93 + 0.07 * shade)
        # feathered join with the kept rim
        t = np.clip((dist - rim_frac * W) / 1.5, 0, 1)[..., None]
        res = flat * t + a * (1 - t)
        out = np.asarray(crop.convert("RGBA")).copy()
        out[fm, :3] = np.clip(res[fm], 0, 255).astype(np.uint8)
        return Image.fromarray(out, "RGBA")
    return paint


def crisp_section(ents, unit, rel, rim_frac, tag, models=None):
    ms = models or unit_models(unit)
    sheet, hdr = sheet2048(rel)
    f = faces(ents, ms, SIZE)
    save_tc(P(rel), paint_faces(sheet, f, crisp_paint(rim_frac)), hdr)
    preview(tag, sheet, f)
    bodies_up(ents, ms)
    return len(f)


def section_E(ents):
    print("E: faces", crisp_section(ents, "Noble Spearmen", "unit_models/AttachmentSets/SS_Final Special Heads_spearmen_diff.texture", 0.125, "E_papal"))


TRYZUB_BOX = (130, 382, 256, 508)     # the tryzub round shield on rus_equipment_base_kiy (1024; (130,512) is the plain red/blue split one)


def section_F(ents):
    # base: every shield group draws the tryzub shield's triangles (same category: passive on the back, active in hand)
    e = ents["luchniki"]
    n = 0
    for lod in e['lods']:
        path = P(lod[0])
        b = bkpath(lod[0])
        if not os.path.exists(b):
            shutil.copy2(path, b)
        m = Mesh(b)
        uv = m.array(0)
        src = {}
        for g in m.groups:
            if "shield" not in g.cat.lower():
                continue
            def in_box(t):
                q = [struct.unpack_from("<2f", uv, i * 8) for i in t]
                return all(u >= .5 and TRYZUB_BOX[0] - 4 <= (2 * u - 1) * 1024 <= TRYZUB_BOX[2] + 4
                           and TRYZUB_BOX[1] - 4 <= v * 1024 <= TRYZUB_BOX[3] + 4 for u, v in q)
            if sum(in_box(t) for t in g.tris) >= 0.3 * len(g.tris):      # its outward face is the tryzub (the back is elsewhere)
                src.setdefault(g.cat, g.tris)
        assert src, ("no tryzub group in", lod[0])
        for g in m.groups:
            if g.cat in src:
                g.tris = src[g.cat]
            elif "shield" in g.cat.lower():
                raise RuntimeError(f"{lod[0]}: no tryzub group for {g.cat}")
        open(path, "wb").write(m.tobytes()); n += 1
    print("F: base meshes", n, "| categories", sorted(src))
    print("F: upgrade faces", crisp_section(ents, "Luchniki", "unit_models/_units/Lithuania/luczniki/Final Teardrop_kievan_diff.texture",
                                             0.075, "F_ruthenian_ug1", ["luchniki_ug1"]))


# ---------------------------------------------------------------------------------------------------------- G
def heater_mask(w, h):
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    pts = [(0, 0), (w, 0), (w, h * 0.55)]
    for t in np.linspace(0, 1, 20):
        pts.append((w - (w / 2) * t, h * 0.55 + (h * 0.45) * np.sin(t * np.pi / 2)))
    for t in np.linspace(1, 0, 20):
        pts.append(((w / 2) * t, h * 0.55 + (h * 0.45) * np.sin(t * np.pi / 2)))
    d.polygon(pts, fill=255)
    return np.asarray(m) > 0


def cw_arms(w, h):
    """the Commonwealth arms: quartered, Eagle (I, IV) and Pogon (II, III) on red, gold edging"""
    S = 4
    W, H = w * S, h * S
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    mask = heater_mask(W, H)
    red = Image.new("RGBA", (W, H), (190, 22, 32, 255))
    mx, my = W / 2, H * 0.47
    boxes = [(W * 0.06, H * 0.04, mx - W * 0.03, my - H * 0.03), (mx + W * 0.03, H * 0.04, W * 0.94, my - H * 0.03),
             (W * 0.13, my + H * 0.03, mx - W * 0.03, my + H * 0.30), (mx + W * 0.03, my + H * 0.03, W * 0.87, my + H * 0.30)]
    for box, ch in zip(boxes, [sc.EAGLE, sc.POGON, sc.POGON, sc.EAGLE]):     # the lower quarters: their wide upper part
        sc.place(red, ch, box, k=0.9)
    d = ImageDraw.Draw(red)
    lw = max(2, int(W * 0.025))
    d.line([(mx, 0), (mx, H)], fill=(222, 180, 70, 255), width=lw); d.line([(0, my), (W, my)], fill=(222, 180, 70, 255), width=lw)
    a = np.asarray(red).copy()
    edge = mask & ~ndimage.binary_erosion(mask, iterations=int(W * 0.045))
    a[edge] = (222, 180, 70, 255)
    a[~mask, 3] = 0
    return Image.fromarray(a, "RGBA").resize((w, h), Image.LANCZOS)


def thunder_paint(crop, fm, k):
    a = np.asarray(crop.convert("RGB")).astype(np.float32)
    H, W = fm.shape
    dist = ndimage.distance_transform_edt(np.pad(fm, 1))[1:-1, 1:-1]
    inside = fm & (dist > 0.115 * W)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bluish = fm & (dist > 0.04 * W) & (b > r + 10)                   # the field and the blue ring inside the rim
    red = np.stack([b * 1.08, g * 0.45, r * 0.5], -1)               # turned red, the texture kept
    f = np.where(bluish[..., None], red, a)
    plain = ndimage.binary_erosion(bluish & inside, iterations=2)
    # the gold relief symbol painted out: a smooth average of the plain field around (normalised convolution)
    wsum = ndimage.gaussian_filter(plain.astype(np.float32), 7)
    fill = ndimage.gaussian_filter(f * plain[..., None], (7, 7, 0)) / np.maximum(wsum, 1e-3)[..., None]
    fill = np.where(wsum[..., None] > 0.02, fill, f[plain].mean(0))
    f = np.where((inside & ~plain)[..., None], fill, f)
    img = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).convert("RGBA")
    ys, xs = np.nonzero(inside)
    iw = xs.max() - xs.min()
    aw = int(iw * 0.62); ah = int(aw * 1.18)
    arms = cw_arms(aw, ah)
    img.alpha_composite(arms, (int(xs.mean() - aw / 2), int(ys.mean() - ah / 2)))
    out = np.asarray(crop.convert("RGBA")).copy()
    out[fm, :3] = np.asarray(img)[fm, :3]
    return Image.fromarray(out, "RGBA")


def section_G(ents):
    ms = unit_models("Thunderers")
    e = ents[ms[0]]
    src, nsrc = (x.replace("_cw_diff.", "_diff.").replace("_cw.", ".") for x in e['att'][0][1:3])   # rerun: the originals
    dst, ndst = copy_name(src, "cw"), copy_name(nsrc, "cw")
    sheet, hdr = sheet2048(src)
    f = faces(ents, ms, SIZE)
    save_tc(P(dst), paint_faces(sheet, f, thunder_paint), hdr)
    preview("G_thunderers", sheet, f)
    # the normal map: the old symbol's relief flattened inside the bucklers
    nm, nh = sheet2048(nsrc)
    na = np.asarray(nm).copy()
    for box, (fm, t) in f.items():
        H, W = fm.shape
        dist = ndimage.distance_transform_edt(np.pad(fm, 1))[1:-1, 1:-1]
        ins = fm & (dist > 0.115 * W)
        sub = na[box[1]:box[3], box[0]:box[2]]
        sub[ins] = (128, 128, 255, sub[ins][:, 3].mean())
    save_tc(P(ndst), Image.fromarray(na, "RGBA"), nh)
    bodies_up(ents, ms)
    print("G: faces", len(f), "| lines repointed", repoint(set(ms), {src: dst, nsrc: ndst}))


# ---------------------------------------------------------------------------------------------------------- H
CLOTH = [(0, 0, 440, 30), (0, 318, 440, 396), (478, 48, 642, 142), (205, 526, 325, 672)]   # 1024 px, the white cloth


def section_H(ents):
    rel = ents["roman_medieval_praetorian_cav"]['tex'][0][1]
    im, hdr = original(rel); im = im.convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    s = im.size[0] / 1024
    sel = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in CLOTH:
        sel[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)] = True
    lum = a[..., :3].mean(2); sat = a[..., :3].max(2) - a[..., :3].min(2)
    white = sel & (lum > 110) & (sat < 40)
    white = ndimage.binary_closing(white, iterations=2) & sel & (sat < 60)
    tint = np.array([196, 46, 40], np.float32) / 225
    rec = np.clip(lum[..., None] * tint, 0, 255)
    soft = ndimage.gaussian_filter(white.astype(np.float32), 0.8)[..., None]
    a[..., :3] = a[..., :3] * (1 - soft) + rec * soft
    out = Image.fromarray(a.astype(np.uint8), "RGBA")
    save_tc(P(rel), out, hdr)
    if PREV:
        os.makedirs(PREV, exist_ok=True); out.convert("RGB").resize((768, 768)).save(os.path.join(PREV, "H_maniple.png"))
    print("H: cloth texels recoloured", int(white.sum()))


if __name__ == "__main__":
    mb = bkpath("unit_models/battle_models.modeldb")
    if not os.path.exists(mb):
        shutil.copy2(MODELDB, mb)
    ents = entries()
    for s in "ABCDEFGH":
        if s in ONLY:
            globals()["section_" + s](ents)
            ents = entries()
