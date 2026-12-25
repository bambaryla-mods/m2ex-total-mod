"""The other Stormwind units of UnitLibrary/WTW in the colours of Saint Lazarus (user 2026-12-13: "recolour the other
stormwind units and looks"). Adds one "... Lazarus" unit for each; the blue units are never changed.

    python lazarus_units.py            paint the sheets, add the units (safe to re-run)
    python lazarus_units.py --remove   take them out again

The Warcraft sheets share their art: the lion tabard, the kite shield and the cape sit on every sheet, only moved and
scaled. So those pieces are carried over from the finished "Footmen Lazarus" sheet (lazarus_footmen.py), through the
texture coordinates of the same triangles. Everything else that is blue turns green.
"""
import copy
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "unit_models")]
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from scipy import ndimage as nd  # noqa: E402

import lazarus_footmen as F  # noqa: E402
import modeldb as M  # noqa: E402
import texio  # noqa: E402
from lazarus_footmen import DATA, DB, EDU, GREEN, TXT, bump, entry_span, mdb, rd, wr  # noqa: E402
from m2mesh import Mesh  # noqa: E402

OUT = "unit_models/_Units/warcraft/lazarus_units/"
MOUNT = DATA / "descr_mount.txt"
PICS = HERE / "lazarus_units_info"
# old unit -> (new unit, {old model: new model})
UNITS = {
    "Sergeants": ("Sergeants Lazarus", {f"human_sergeants_arm_upg_{k}": f"sergeants_lazarus_{k}" for k in range(1, 5)}),
    "Human Pikemen": ("Pikemen Lazarus", {f"human_pikemen_arm_upg_{k}": f"pikemen_lazarus_{k}" for k in range(1, 5)}),
    "Horsemen": ("Horsemen Lazarus", {f"human_cavalry_upg_{k}": f"horsemen_lazarus_{k}" for k in range(1, 5)}),
    "Dismounted Paladins": ("Paladins Lazarus", {"dismounted_paladinsnew": "paladins_lazarus"}),
    "Foot Archers": ("Archers Lazarus", {"foot_archers_new": "archers_lazarus"}),
    "Human Crossbows": ("Crossbows Lazarus", {"human_crossbowsn": "crossbows_lazarus"}),
    "Knights": ("Knights Lazarus", {"human_knights_new": "knights_lazarus"}),
    "Stormwind Vanguard": ("Vanguard Lazarus", {"stormwind_vanguard2": "vanguard_lazarus",
                                                "stormwind_vanguard2officer": "vanguard_lazarus_officer"}),
    "Stormwind Royal Guard": ("Royal Guard Lazarus", {"stormwind_royalf_guard": "royal_guard_lazarus"}),
}
SHARED = {"human_banner_carrier": "lazarus_banner_carrier", "human_banner_carrierc": "lazarus_banner_carrierc",
          "mount_barded_horse_tgc": "mount_barded_horse_lazarus"}
MODELS = {k: v for _, m in UNITS.values() for k, v in m.items()} | SHARED
OTHERS = ("Footmen Lazarus", "Stormwind Marines Green")              # made earlier; they get the new banner too
# the Stormwind sheet of these is the footmen's own level 1-2 sheet
DONE = {F.POLISH + "footmen_refit_warcraft_1_a_stormwind_footman_low_body.texture": F.OUT + "footmen_lazarus_1_body.texture",
        F.POLISH + "footmen_refit_warcraft_1_a_footman_body_normal_n.texture": F.OUT + "footmen_lazarus_1_normal.texture"}
# pieces: model -> [(part, first triangle, piece)]; the triangles are the footmen's, in the same order
FAMILY = [("BODY1", 0, "robe"), ("TABARD", 0, "skirt"), ("SHIELDstorm", 0, "shield"), ("CLOAK", 0, "cape")]
PIECES = {
    "human_cavalry_upg_4": FAMILY,
    "human_pikemen_arm_upg_4": [p for p in FAMILY if p[2] != "shield"],
    "human_banner_carrier": FAMILY[:2],
    "human_knights_new": FAMILY[:3],
    "dismounted_paladinsnew": [(b, k, p) for b in ("BODY2", "BODY4") for k, p in ((24, "robe"), (0, "skirt"))],
    "stormwind_vanguard2": [("BODY4", 24, "robe"), ("BODY4", 0, "skirt")],
    "stormwind_vanguard2officer": [("BODY2", 24, "robe"), ("BODY2", 0, "skirt")],
    "foot_archers_new": [("BODY1", 0, "robe"), ("tabard", 0, "skirt")],   # had a plain blue tunic: they get the tabard
}
OWN_CAPE = {"human_knights_new": ["CLOAK"], "dismounted_paladinsnew": ["CLOAK2"], "stormwind_vanguard2": ["CLOAK2"],
            "stormwind_vanguard2officer": ["CLOAK2", "CLOAK"], "stormwind_royalf_guard": ["CLOAK2"]}


def uvs(m):
    return np.frombuffer(m.array(0), "<f4").reshape(-1, 2).astype("f8") * [2, 1]


class Footman:
    """the finished art of the footmen's level 3-4 sheet, cut into pieces with a mask each"""
    def __init__(self):
        self.rgb, _, _, worn, self.field = F.finished(3)
        self.m = F.load(3)[2]
        self.uv = uvs(self.m)
        self.tri = {p: np.array(next(g for g in self.m.groups if g.cat == c).tris)
                    for p, c in (("robe", "Body"), ("skirt", "TABARD"), ("shield", "SHIELDSTORM"), ("cape", "CLOAK"))}
        self.mask = {p: np.zeros((F.H, F.W)) for p in self.tri}
        split = int(.4 * F.W)
        self.mask["robe"][:, :split], self.mask["skirt"][:, split:] = worn[:, :split], worn[:, split:]
        x0, y0, x1, y1 = F.CAPE_BOX
        self.mask["cape"][y0:y1, x0:x1] = 1
        f = Image.new("L", (F.W, F.H))
        for t in self.tri["shield"]:
            ImageDraw.Draw(f).polygon([tuple(k) for k in self.uv[t] * [F.W, F.H]], fill=255)
        self.mask["shield"] = nd.gaussian_filter(nd.binary_dilation(np.array(f) > 0, iterations=3).astype(float), .7)
        self.mask["field"] = np.array(self.field) / 255.

    def fit(self, m, part, first, piece):
        """texture coordinates of the piece here -> there"""
        t = self.tri[piece]
        g = next(g for g in m.groups if g.name == part and len(g.tris) >= first + len(t))
        a, b = self.uv[t.ravel()], uvs(m)[np.array(g.tris[first:first + len(t)]).ravel()]
        k = [np.polyfit(a[:, i], b[:, i], 1) for i in (0, 1)]
        off = max(np.abs(np.polyval(k[i], a[:, i]) - b[:, i]).max() for i in (0, 1))
        assert off < .0036, (part, piece, off)
        return k

    def put(self, rgb, k, piece, mask=None):
        """lay the piece over rgb; returns its mask there"""
        h, w = rgb.shape[:2]
        src = self.mask[mask or piece]
        ys, xs = np.nonzero(src > .02)
        x0, x1 = (int(np.polyval(k[0], x / F.W) * w) for x in (xs.min() - 3, xs.max() + 3))
        y0, y1 = (int(np.polyval(k[1], y / F.H) * h) for y in (ys.min() - 3, ys.max() + 3))
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        at = [(((yy + .5) / h - k[1][1]) / k[1][0]) * F.H - .5, (((xx + .5) / w - k[0][1]) / k[0][0]) * F.W - .5]
        blur = max(0, 1 / (k[0][0] * w / F.W) - 1) * .6             # smaller there: no flicker from skipped texels
        a = nd.map_coordinates(nd.gaussian_filter(src, blur), at, order=1)
        if rgb.ndim == 3:
            for c in range(3):
                rgb[y0:y1, x0:x1, c] = rgb[y0:y1, x0:x1, c] * (1 - a) + a * nd.map_coordinates(
                    nd.gaussian_filter(self.rgb[..., c], blur), at, order=1)
        full = np.zeros((h, w))
        full[y0:y1, x0:x1] = a
        return full


def scale(m, part, size, axes=(0, 1)):
    """texels per metre of a part, across and down"""
    v = np.unique(np.array(next(g for g in m.groups if g.name == part).tris))
    p, u = np.array(m.positions(), "f8")[v], uvs(m)[v] * size
    return [abs(np.polyfit(p[:, a], u[:, i], 1)[0]) for i, a in enumerate(axes)]


def silhouette(m, part, size, outside=None):
    f = Image.new("L", size)
    uv, P = uvs(m) * size, np.array(m.positions(), "f8")
    for g in m.groups:
        if g.name == part:
            for t in g.tris:
                if outside is None or np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) @ outside > 0:
                    ImageDraw.Draw(f).polygon([tuple(k) for k in uv[list(t)]], fill=255)
    return nd.binary_closing(np.array(f) > 0, iterations=2)


def own_cape(old, rgb, alpha, m, part, flying=False):
    """a cape with its own cut and painted folds: white, green hem, the cross on the back. A mirrored cape (the royal
    guard's) has only half of it on the sheet. flying: it streams behind a rider, so height says nothing about the cloth"""
    h, w = alpha.shape
    sheet = silhouette(m, part, (w, h), np.array((0, 0, -1.))) & (alpha > 128)
    v = np.unique(np.array(next(g for g in m.groups if g.name == part).tris))
    P, u = np.array(m.positions(), "f8")[v], uvs(m)[v] * [w, h]
    halved = abs(np.corrcoef(P[:, 0], u[:, 0])[0, 1]) < .5
    side = np.abs(P[:, 0]) if halved else P[:, 0]
    across = np.polyfit(side, u[:, 0], 1)[0]
    down = abs(np.polyfit(P[:, 1], u[:, 1], 1)[0]) if not flying else abs(across) * 476 / 796   # as on the footmen's cape
    if halved:                                                       # cloth goes on past the middle: no hem there
        mid = u[side < .02, 0].mean()
        x = np.arange(w)
        fill = (x < mid + 3) if across > 0 else (x > mid - 3)
        rows = sheet[:, int(mid + 8 * np.sign(across))]
        reach = np.abs(x - mid) < 60
        wide = sheet | (rows[:, None] & (fill & reach)[None, :])
    else:
        wide = sheet
    across = abs(across)
    ys, xs = np.nonzero(sheet)
    sl = np.s_[max(ys.min() - 6, 0):ys.max() + 7, max(xs.min() - 6, 0):xs.max() + 7]
    s = sheet[sl]
    lum = nd.gaussian_filter(old[sl].max(2), 1.2)
    folds = np.clip((lum / np.median(lum[s])) ** .55, .62, 1.08)[..., None] if not flying else 1.   # (gold scrolls, no folds)
    inner = nd.distance_transform_edt(np.pad(wide, 1), sampling=(1 / down, 1 / across))[1:-1, 1:-1][sl] - F.CAPE["hem"]
    k = np.clip(inner * down + .5, 0, 1)[..., None]
    cloth = np.zeros((*s.shape, 3))
    F.linen(cloth, np.ones(s.shape, bool), 33)
    art = np.clip(GREEN * (1 - k) + cloth * .92 * k, 0, 246)
    pos = F.places(m, next(g.cat for g in m.groups if g.name == part), np.array((0, 0, -1.)), size=(w, h), name=part)[sl]
    c = F.CAPE
    up = (c["y"] - pos[..., 1]) / c["size"]
    if flying:
        up = np.broadcast_to((np.arange(s.shape[0]) / s.shape[0] - .36)[:, None] * s.shape[0] / down / c["size"], s.shape)
    F.stamp(art, (np.abs(pos[..., 0]) if halved else pos[..., 0]) / c["size"], up, k[..., 0], 1 / (c["size"] * across))
    near = nd.gaussian_filter(nd.binary_dilation(s, iterations=4).astype(float), .7)[..., None]
    rgb[sl] = rgb[sl] * (1 - near) + art * folds * near


def flag(old, rgb, m):
    """the banner (its left edge is the middle, the other half is mirrored): white field, green scrolls and border"""
    h, w = old.shape[:2]
    x0, y0, x1, y1 = 1354, 0, 1544, 756
    sl = np.s_[y0:y1, x0:x1]
    area = silhouette(m, "STORMbanner", (w, h))[sl]
    hue, s, v = F.hsv(old[sl])
    blue = (hue > 195) & (hue < 260) & (s > .3)
    gold = (hue > 18) & (hue < 60) & (s > .35) & (v > 70)
    z = Image.new("L", (x1 - x0, y1 - y0))
    lion = [(0, 350), (480, 380), (490, 760), (440, 860), (420, 960), (300, 1000), (0, 1000)]
    ImageDraw.Draw(z).polygon([(max(a / 2 + 1250 - x0, -5), b / 2) for a, b in lion], fill=255)
    lion = np.array(z) > 0
    cloth = (nd.binary_closing(blue, iterations=2) & ~gold) | lion
    light = np.clip((nd.gaussian_filter(old[sl].max(2), 9) / 105) ** .3, .8, 1.08)[..., None]
    part, plain = rgb[sl], np.zeros((y1 - y0, x1 - x0, 3))
    F.linen(plain, np.ones(cloth.shape, bool), 41)
    a = np.clip(nd.gaussian_filter((cloth & area).astype(float), .8), 0, 1)[..., None]
    b = np.clip(nd.gaussian_filter((gold & ~lion & area).astype(float), .8), 0, 1)[..., None]
    tone = np.clip(old[sl].max(2) / 165, .6, 1.3)[..., None]
    part[:] = part * (1 - a) + plain * light * .95 * a
    part[:] = part * (1 - b) + GREEN * tone * b
    # texels per metre from the flag's large flat triangles
    g = next(g for g in m.groups if g.name == "STORMbanner")
    uv, P, r = uvs(m) * [w, h], np.array(m.positions(), "f8"), []
    for t in g.tris:
        q, p = uv[list(t)], P[list(t)]
        if q[:, 0].min() > x0 and q[:, 1].max() < 600:
            d = np.stack([q[1] - q[0], q[2] - q[0]])
            if abs(np.linalg.det(d)) > 1500:
                J = np.linalg.inv(d) @ np.stack([p[1] - p[0], p[2] - p[0]])     # metres per texel along u and v
                r.append(np.linalg.norm(J, axis=1))
    mu, mv = np.median(r, 0)
    size = 1.45 * 160 * mu                                           # cross: most of the flag's width
    yy, xx = np.mgrid[y0:y1, x0:x1]
    F.stamp(part, (xx + .5 - 1357) * mu / size, (yy + .5 - 325) * mv / size, area.astype(float), mu / size)
    return lion, sl


def horse(old, rgb):
    """the caparison: white cloth with its folds; a cross where the gold lion's head was (seven of them on the sheet)"""
    hue, s, v = F.hsv(old)
    gold = (hue > 28) & (hue < 50) & (s > .75) & (v > 150)
    lab, n = nd.label(nd.binary_closing(gold, iterations=4))
    blue = nd.binary_opening((hue > 205) & (hue < 250) & (s > .55) & (v > 22), iterations=2)
    near = nd.uniform_filter(blue.astype(float), 161)
    badges = []
    for i, o in enumerate(nd.find_objects(lab), 1):
        hh, ww = (k.stop - k.start for k in o)
        cy, cx = (o[0].start + o[0].stop) // 2, (o[1].start + o[1].stop) // 2
        if 70 < hh < 190 and 70 < ww < 190 and near[cy, cx] > .4:
            badges.append((cx, cy))
            blue[o[0].start - 4:o[0].stop + 4, o[1].start - 4:o[1].stop + 4] = True
    lab, n = nd.label(nd.binary_closing(blue, iterations=3))
    area = np.bincount(lab.ravel())
    big = area > 40000
    big[0] = False
    cloth = big[lab]
    lum = old.max(2)
    for cx, cy in badges:                                            # no fold to read under the badge
        b = np.s_[cy - 110:cy + 110, cx - 110:cx + 110]
        lum[b] = np.where(gold[b] | nd.binary_dilation(gold[b], iterations=8), np.median(lum[b][~gold[b]]), lum[b])
    lum = nd.gaussian_filter(lum, 2)
    folds = np.clip((lum / np.median(lum[cloth])) ** .4, .55, 1.08)
    a = np.clip(nd.gaussian_filter(nd.binary_dilation(cloth, iterations=1).astype(float), .8), 0, 1)
    plain = np.zeros_like(rgb)
    F.linen(plain, np.ones(cloth.shape, bool), 51)
    rgb[:] = rgb * (1 - a[..., None]) + plain * (folds * .93 * a)[..., None]
    for cx, cy in badges:
        b = np.s_[cy - 160:cy + 160, cx - 160:cx + 160]
        yy, xx = np.mgrid[b]
        F.stamp(rgb[b], (xx - cx) / 230, (yy - cy) / 230, cloth[b].astype(float), 1 / 230)
    print(f"  horse: {len(badges)} crosses, {big.sum()} cloths")


def strip(rgb, m):
    """royal guard: the front cloth shared the cape's art; it gets its own spot (turned a quarter) in the empty foot of the
    sheet, so the cape's cross does not show up on it squeezed"""
    h, w = rgb.shape[:2]
    g = next(g for g in m.groups if g.name == "tabard")
    v = np.unique(np.array(g.tris))
    assert not set(v) & {i for k in m.groups if k is not g for t in k.tris for i in t}
    raw = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).copy()
    u = raw[v] * [2, 1]
    lo, hi = u.min(0), u.max(0)
    q = (u - lo) / (hi - lo)
    raw[v] = np.stack([(.02 + q[:, 1] * .42) / 2, .875 + q[:, 0] * .11], 1)
    a = m.arr_offs[0] + 4
    m.rest = m.rest[:a] + raw.astype("<f4").tobytes() + m.rest[a + raw.nbytes:]
    P = np.array(m.positions(), "f8")[v]
    along, across = .42 * w / np.ptp(P[:, 1]), .11 * h / np.ptp(P[:, 0])
    sheet = silhouette(m, "tabard", (w, h))
    sl = np.s_[int(.865 * h):int(.995 * h), int(.01 * w):int(.45 * w)]
    s = sheet[sl]
    inner = nd.distance_transform_edt(s, sampling=(1 / across, 1 / along)) - .011
    k = np.clip(inner * across + .5, 0, 1)[..., None]
    cloth = np.zeros((*s.shape, 3))
    F.linen(cloth, np.ones(s.shape, bool), 61)
    art = GREEN * (1 - k) + cloth * .95 * k
    pos = F.places(m, g.cat, np.array((0, 0, 1.)), size=(w, h), name="tabard")[sl]
    size = .11
    F.stamp(art, (pos[..., 0] - P[:, 0].mean()) / size, (-.2 - pos[..., 1]) / size, k[..., 0], 1 / (size * across))
    rgb[sl] = art


def build(db):
    """paint every sheet; returns {old path: new path}"""
    _, _, entries = M.parse(db)
    E = {e["name"]: e for e in entries}
    row = lambda e, k: next((r for r in e[k] if r[0] == "stormwind"), None)
    man, new, meshes = Footman(), dict(DONE), {}
    sheets = {}
    for old in MODELS:
        for k in ("tex", "att"):
            r = row(E[old], k)
            if r and r[1] not in new:
                sheets.setdefault(r[1], [r[2], []])[1].append(old)
    (DATA / OUT).mkdir(parents=True, exist_ok=True)
    flat = {}
    for path, (normal, users) in sheets.items():
        im, head = texio.load(DATA / path)
        src = np.array(im).astype(float)
        old, alpha = src[..., :3], src[..., 3]
        print(Path(path).name, im.size)
        if "barded_horse" in path:
            rgb = old.copy()
            horse(old.copy(), rgb)
        else:
            rgb = F.blue_to_green(old)
        for u in dict.fromkeys(users):
            main = row(E[u], "tex")[1] == path
            if not main:
                continue
            m = Mesh(str(DATA / E[u]["lods"][0][0]))
            for part, first, piece in PIECES.get(u, []):
                k = man.fit(m, part, first, piece)
                man.put(rgb, k, piece)
                if piece == "shield":
                    flat.setdefault(normal, []).append(man.put(np.zeros(alpha.shape), k, "shield", "field"))
            for part in OWN_CAPE.get(u, []):
                own_cape(old, rgb, alpha, m, part, flying=u == "human_knights_new")
            if u == "human_banner_carrier":
                lion, sl = flag(old, rgb, m)
                f = np.zeros(alpha.shape)
                f[sl] = lion
                flat.setdefault(normal, []).append(f)
            if u == "human_knights_new":                             # the silver lion's head hid the cross on the breast
                g = next(g for g in m.groups if g.name == "LIONHEART")
                g.tris = [(g.tris[0][0],) * 3]
                meshes[u] = OUT + "knights_lazarus_lod0.mesh"
                m.save(str(DATA / meshes[u]))
            if u == "stormwind_royalf_guard":
                strip(rgb, m)
                meshes[u] = OUT + "royal_guard_lazarus_lod0.mesh"
                m.save(str(DATA / meshes[u]))
        new[path] = OUT + re.sub(r"_?stormwind_?", "_", Path(path).name).strip("_").replace("__", "_")
        texio.save(DATA / new[path], Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).round().astype("u1"), "RGBA"), head)
    for path, masks in flat.items():                                 # the lion's relief goes as well
        nm, nh = texio.load(DATA / path)
        a = np.array(nm)
        for k in masks:
            k = np.array(Image.fromarray((k * 255).astype("u1")).resize(nm.size, Image.BOX)) > 127
            a[nd.binary_erosion(k, iterations=2)] = (128, 128, 255, 0) if a[..., 3].mean() < 5 else np.median(a.reshape(-1, 4), 0)
        new[path] = OUT + Path(path).name
        texio.save(DATA / new[path], Image.fromarray(a, "RGBA"), nh)
    return E, new, meshes


def strip_out(db, edu, txt, mnt):
    for n in MODELS.values():
        if f"\n{len(n)} {n} " in db or f"\n{len(n)} {n}\r" in db or f"\n{len(n)} {n}\n" in db:
            a, b = entry_span(db, n)
            db = bump(db[:a] + db[b:], -1)
    for t, _ in UNITS.values():
        d = t.replace(" ", "_")
        edu = re.sub(rf"^type +{t}[ \t]*\r?\n.*?(?=^type |\Z)", "", edu, flags=re.S | re.M)
        txt = re.sub(rf"^\{{{d}(_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", txt, flags=re.M)
    edu = edu.replace("lazarus_banner_carrier", "human_banner_carrier")
    mnt = re.sub(r"^type\s+mount_barded_horse_lazarus\s*?\r?\n.*?(?=^type\s|\Z)", "", mnt, flags=re.S | re.M)
    return db, edu, txt, mnt


def main(remove):
    db, edu, txt, mnt = strip_out(rd(DB), rd(EDU), rd(TXT, "utf-16"), rd(MOUNT))
    if not remove:
        E, new, meshes = build(db)
        add = ""
        for old, name in MODELS.items():
            e = copy.deepcopy(E[old])
            e["name"] = name
            for k in ("tex", "att"):
                blue = next((r for r in e[k] if r[0] == "stormwind"), None)
                if blue:                                             # every faction wears the order's look
                    e[k] = [(r[0], new.get(blue[1], blue[1]), new.get(blue[2], blue[2]), r[3]) for r in e[k]]
            e["lods"] = [(meshes.get(old, p), d) for p, d in e["lods"]]
            add += M.emit(e)
        _, b = entry_span(db, F.OLD + "_4")                          # behind a counted entry, never at the end of the file
        db = bump(db[:b] + add + db[b:], len(MODELS))
        for old, (t, models) in UNITS.items():
            block = re.search(rf"^type +{old}[ \t]*\r?\n.*?(?=^type |\Z)", edu, re.S | re.M).group(0)
            d = t.replace(" ", "_")
            od = re.search(r"(?m)^dictionary\s+([^\s;]+)", block).group(1)
            n = re.sub(r"(?m)^type( +)[^\r\n]*", rf"type\g<1>{t}", block, count=1)
            n = re.sub(r"(?m)^dictionary(\s+)[^\r\n]*", rf"dictionary\g<1>{d}      ; {t}", n, count=1)
            for a, z in (models | SHARED).items():
                n = re.sub(rf"(?<![\w]){a}(?![\w])", z, n)
            edu = edu.rstrip("\r\n \t") + "\r\n\r\n" + n.rstrip() + "\r\n"
            txt += (f"{'' if txt.endswith(chr(10)) else chr(13) + chr(10)}{{{d}}}{t}\r\n"
                    f"{{{d}_descr}}{old} of Stormwind in the white and green of the Order of Saint Lazarus.\r\n"
                    f"{{{d}_descr_short}}Test look\r\n")
            for pic, name in (("card", "#{}.tga"), ("info", "{}_info.tga")):
                if (PICS / f"{d}_{pic}.tga").exists():
                    for c in {*(DATA / "ui").rglob(name.format(od))}:
                        shutil.copy2(PICS / f"{d}_{pic}.tga", c.with_name(name.format(d)))
        for t in OTHERS:
            edu = re.sub(rf"^type +{t}[ \t]*\r?\n.*?(?=^type |\Z)",
                         lambda k: k.group(0).replace("human_banner_carrier", "lazarus_banner_carrier"), edu, flags=re.S | re.M)
        block = re.search(r"^type\s+mount_barded_horse_tgc\s*?\r?\n.*?(?=^type\s|\Z)", mnt, re.S | re.M)
        mnt = (mnt[:block.end()] + block.group(0).rstrip().replace("mount_barded_horse_tgc", "mount_barded_horse_lazarus")
               + "\r\n\r\n" + mnt[block.end():])
    mdb.parse_text(db)                                               # must still read strictly before anything is written
    wr(DB, db)
    wr(EDU, edu)
    wr(TXT, txt, "utf-16")
    wr(MOUNT, mnt)
    if remove:
        shutil.rmtree(DATA / OUT, ignore_errors=True)
        for t, _ in UNITS.values():
            d = t.replace(" ", "_")
            for c in [*(DATA / "ui").rglob(f"#{d}.tga"), *(DATA / "ui").rglob(f"{d}_info.tga")]:
                c.unlink()
    print("removed" if remove else "installed", ", ".join(t for t, _ in UNITS.values()))


if __name__ == "__main__":
    main("--remove" in sys.argv)
