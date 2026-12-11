"""Regional batch repaint (user 2026-11-28): the units whose look is generic - an area-pool texture shared by many source
factions, the rebels' texture of a model with few textures, or no texture of their own - get their CLOTH recoloured to
their nation's flag colours. Cloth = texels of the body sheet (u < 0.5) that the mesh's non-head groups sample, minus
greys/whites/blacks (metal, linen) and the brown range (skin, leather, wood, hair). Each cloth hue cluster takes a flag
colour, keeping the texel's shading (its lightness relative to the cluster's). New diffuse files: <name>_rp_<nation>;
the models' texture rows are re-pointed (originals in the manifest)."""
import os, re, sys, json, hashlib, colorsys, collections
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import medm_import as mi
import modeldb as mdb
import texio
import guns_mesh
from build_officer_flags_lib import save_tc
from regional_batch import sources, models, rules

SS = mi.SS
SD = mi.SD
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
FLAGS = os.path.join(ST, "unit_models", "flag_sources", "countries")
BS = chr(92)
# hand-picked from the user's flags (2026-11-28): first = the main cloth colour
PALETTE = {
    "bavaria": [(52, 99, 135), (232, 232, 232)], "croatia": [(196, 24, 24), (28, 62, 150), (232, 232, 232)],
    "albania": [(196, 44, 44), (38, 36, 36), (226, 176, 10)], "naples": [(228, 188, 24), (196, 28, 28)],
    "genoa": [(188, 22, 50), (232, 232, 232), (44, 84, 58)], "papal": [(226, 172, 10), (196, 10, 24)],
    "vlach": [(232, 178, 72), (206, 46, 36)], "romania": [(18, 44, 92), (236, 196, 36), (196, 22, 42)],
    "bosnia": [(38, 44, 84), (236, 192, 92)], "bulgaria": [(78, 146, 104), (178, 42, 30)],
    "aragon": [(226, 186, 10), (196, 22, 22)],
}


def palette(nid):
    if nid in PALETTE:
        return PALETTE[nid]
    im = Image.open(os.path.join(FLAGS, f"{nid}_user.png")).convert("RGB").resize((120, 80))
    q = im.quantize(5)
    pal = q.getpalette()[:15]
    counts = sorted(q.getcolors(), reverse=True)
    out = []
    for n, i in counts:
        c = tuple(pal[3 * i:3 * i + 3])
        if max(c) - min(c) > 40:                       # coloured, not white/grey/black
            out.append(c)
    return (out + [(232, 232, 232)])[:3]


def _hash(mod, path):
    p = os.path.join(mi.MODS, mod, "data", path.replace(BS, "/"))
    if not os.path.exists(p):
        return "pack:" + path.lower()
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def targets(R):
    """roster sources whose look is generic (groups 2-4 of the parked list)"""
    out = []
    for nid, kind, i, src in models.each_source(R):
        if kind == "regiment":
            continue
        r = sources.resolve(src)
        e = mi.first_entry(src["mod"], r["models"][0])
        h = {f: _hash(src["mod"], d) for f, d, n, s in e["tex"]}
        mine = h.get(src["faction"])
        why = None
        if mine is None:
            why = "no texture of its own"
        else:
            others = [f for f, x in h.items() if x == mine and f != src["faction"]]
            real = [f for f in others if f not in ("slave", "merc")]
            if len(real) >= 6:
                why = "area pool"
            elif not real and "slave" in others and len(set(h.values())) <= 3 and len(h) >= 10:
                why = "rebel look"
        if why:
            out.append({"nation": nid, "kind": kind, "index": i, "src": src, "unit": src["unit"], "why": why,
                        "models": [models.model_name(src["mod"], m, src["faction"]) for m in r["models"]]})
    return out


def _mask(mesh_rel, W, H):
    m = guns_mesh.Mesh(os.path.join(SD, mesh_rel.replace(BS, "/")))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for g in m.groups:
        if re.search(r"head|hair|beard|eye|teeth|face", g.cat, re.I):
            continue
        for t in g.tris:
            uv = UV[list(t)]
            if (uv[:, 0] < 0.5).all():
                d.polygon([(2 * u * W, v * H) for u, v in uv], fill=255)
    return np.asarray(im) > 0


def recolour(img, mask, pal):
    """Patch-wise recolour (user 2026-11-28 'pixel camo': per-texel colour choice speckled noisy cloth).
    1. seeds = clearly coloured texels (saturated, not dark, not brown/skin) inside the mesh mask;
    2. cloth patches = where seeds are dense (5 px window), closed, inside the mask, never on pale pink skin;
    3. each connected patch takes ONE flag colour (by its dominant seed hue; the biggest hue groups get the flag's
       colours in order) and every texel of the patch is recoloured with its own shading (lightness / patch mean)."""
    from scipy import ndimage
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb = a[..., :3] / 255.0
    mx, mn = rgb.max(2), rgb.min(2)
    v = mx
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6.0
    skin = ((h < 0.13) | (h > 0.95)) & (s < 0.6) & (v > 0.40)          # skin, rosy cheeks, pale pinks: never seed
    # brown, leather, wood, plus khaki/olive/tan padding (washed-out); a saturated yellow tunic still counts as cloth
    brown = ((h >= 0.03) & (h <= 0.13)) | ((h > 0.13) & (h <= 0.18) & (s < 0.5))
    seed = mask & (s >= 0.20) & (v >= 0.10) & ~brown & ~skin
    dens = ndimage.uniform_filter(seed.astype(np.float32), size=7)
    dense = dens > 0.35
    # real fabric panels only (zoom check 2026-11-28): opening drops thin straps/belts and scattered stitches;
    # erosion keeps the image border (border_value=1) so panels at the edge survive; holes inside a panel are filled
    k5 = np.ones((9, 9), bool)                                          # wider than a blurred strap (3 px + 7 px blur)
    panel = ndimage.binary_dilation(ndimage.binary_erosion(dense, structure=k5, border_value=1), structure=k5) & dense
    P = 12                                                               # pad (edge copy): closing must not erode edges
    pp = np.pad(panel, P, mode="edge")
    closed = ndimage.binary_closing(pp, structure=k5)[P:-P, P:-P]
    cloth = ndimage.binary_fill_holes(panel | closed) & mask
    lab0, n0 = ndimage.label(cloth, structure=np.ones((3, 3)))
    if n0:
        sizes = ndimage.sum(cloth, lab0, range(1, n0 + 1))
        small = np.isin(lab0, [i + 1 for i, z in enumerate(sizes) if z < max(60, 0.0004 * cloth.size)])
        cloth &= ~small
    out = a.copy()
    if not cloth.any():
        return Image.fromarray(a.astype(np.uint8), "RGBA"), cloth, skin
    lab, n = ndimage.label(cloth, structure=np.ones((3, 3)))
    hb = (h * 12).astype(int) % 12
    comp_bin, area = {}, collections.Counter()
    boxes = ndimage.find_objects(lab)
    for k in range(1, n + 1):
        sl = boxes[k - 1]
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if max(hh, ww) > 6 * min(hh, ww) and min(hh, ww) < 40:
            continue                                     # long thin strip: a belt or strap, not a panel
        sel = lab == k
        sb = hb[sel & seed]
        if sb.size == 0:
            continue
        comp_bin[k] = collections.Counter(sb.tolist()).most_common(1)[0][0]
        area[comp_bin[k]] += int(sel.sum())
    order = [b_ for b_, _ in area.most_common()]
    chosen = []
    for b_ in order:
        if all(min(abs(b_ - c), 12 - abs(b_ - c)) > 1 for c in chosen) and len(chosen) < len(pal):
            chosen.append(b_)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    for k, b_ in comp_bin.items():
        near = min(chosen, key=lambda c: min(abs(b_ - c), 12 - abs(b_ - c)))
        col = np.array(pal[chosen.index(near)], np.float32)
        ch, cs, cv = colorsys.rgb_to_hsv(*(col / 255.0))
        if cs > 0.25 and min(abs(int(ch * 12) % 12 - b_), 12 - abs(int(ch * 12) % 12 - b_)) <= 1:
            continue                                     # already the flag's colour: leave it (no blotchy red-on-red)
        sel = lab == k
        ref = max(1e-3, float(lum[sel].mean()))
        tl = float(0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]) / 255.0
        scale = min(1.0, tl / ref) if tl < ref else 1.0
        out[..., :3][sel] = np.clip(col[None, :] * (lum[sel] / ref)[:, None] * scale, 0, 255)
    return Image.fromarray(out.astype(np.uint8), "RGBA"), cloth, skin


def _rp(rel, nid):
    base, ext = os.path.splitext(rel)
    return f"{base}_rp_{nid}{ext}"


def plan(R):
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"].lower(): e for e in mdb.parse(db)[2]}
    textures, new_entries = {}, {}
    for t in targets(R):
        pal = palette(t["nation"])
        for name in t["models"]:
            e = E.get(name.lower())
            if not e:
                continue
            rows = []
            for fac, diff, norm, spr in e["tex"]:
                src_rel = diff.split("_rp_")[0] + os.path.splitext(diff)[1] if "_rp_" in diff else diff
                key = (src_rel, t["nation"])
                if key not in textures:
                    img, hdr = texio.load(os.path.join(SD, src_rel.replace(BS, "/")))
                    mask = _mask(e["lods"][0][0], *img.size)
                    new, cloth, keep = recolour(img, mask, pal)
                    textures[key] = {"rel": _rp(src_rel, t["nation"]), "old": img, "new": new, "hdr": hdr, "mask": mask,
                                     "keep": keep, "cloth": cloth, "nation": t["nation"]}
                rows.append((fac, textures[key]["rel"], norm, spr))
            ne = dict(e); ne["tex"] = rows
            new_entries[e["name"]] = ne
    return {"textures": textures, "new_entries": new_entries}


def _splice(db, e):
    s0, s1 = e["span"]
    txt = mdb.emit(e)
    if not db[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
        txt = txt[:-3]
    return db[:s0] + txt + db[s1:]


def unit_types(R, M):
    """the EDU types the repainted sources sit in (for the look battle)"""
    mu, out = M.get("units", {}), []
    slot_of = {(mu["nations"][t], mu["slots"][t]): t for t in mu.get("types", [])}
    for t in targets(R):
        if t["kind"] == "slots":
            s = R["nations"][t["nation"]]["slots"][t["index"]]
            ty = slot_of.get((t["nation"], s["slot"]))
        else:
            ty = R["nations"][t["nation"]]["swaps"][t["index"]]["type"]
        if ty:
            out.append(ty)
    return list(dict.fromkeys(out))


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    if M.get("repaint") and not dry:
        remove(root)
        M = load_manifest(SS)
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    P = plan(R)
    msg = f"repaint {len(P['textures'])} textures on {len(P['new_entries'])} models"
    if dry:
        return msg
    files = []
    for job in P["textures"].values():
        save_tc(os.path.join(SD, job["rel"].replace(BS, "/")), job["new"], job["hdr"])
        files.append(job["rel"])
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    originals = {n: db[E[n]["span"][0]:E[n]["span"][1]] for n in P["new_entries"]}
    for n in sorted(P["new_entries"], key=lambda n: -E[n]["span"][0]):
        ne = dict(P["new_entries"][n]); ne["span"] = E[n]["span"]
        db = _splice(db, ne)
    c, _, E2 = mdb.parse(db)
    assert len(E2) + 1 == c
    open(DB, "w", encoding="latin-1", newline="").write(db)
    M["repaint"] = {"originals": originals, "files": files}
    save_manifest(SS, M)
    return msg + "; written"


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    mr = M.get("repaint")
    if not mr:
        return "nothing to remove"
    db = open(DB, encoding="latin-1", newline="").read()
    E = {e["name"]: e for e in mdb.parse(db)[2]}
    for n in sorted(mr["originals"], key=lambda n: -E[n]["span"][0] if n in E else 0):
        if n in E:
            s0, s1 = E[n]["span"]
            db = db[:s0] + mr["originals"][n] + db[s1:]
    open(DB, "w", encoding="latin-1", newline="").write(db)
    for rel in mr["files"]:
        p = os.path.join(SD, rel.replace(BS, "/"))
        if os.path.exists(p):
            os.remove(p)
    M.pop("repaint")
    save_manifest(SS, M)
    return f"restored {len(mr['originals'])} models"
