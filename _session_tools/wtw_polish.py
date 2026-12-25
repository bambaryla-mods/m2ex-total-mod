"""Smooth shading + sharper sheets for every visible model of UnitLibrary/WTW (user 2026-12-13).

    <toolkit>/runtime/python.exe wtw_polish.py --plan                 what would happen, nothing written
    <toolkit>/runtime/python.exe wtw_polish.py --stage [name ...]     build into _stage_wtw/ (only clusters with a name)
    <toolkit>/runtime/python.exe wtw_polish.py --meshes               only the meshes again, the staged sheets stay
    (--stage reuses installed sheets of clusters that did not change since; NEW/layout.json says how those were laid out)
    <toolkit>/runtime/python.exe wtw_polish.py --install              stage -> library
    <toolkit>/runtime/python.exe wtw_polish.py --remove               original meshes and modeldb back, new sheets gone

1. Parts whose triangles are lit one by one ("blocky colour regions") get averaged normals (wtw_knights_of_tyr.smooth).
2. The models use small corners of big shared sheets. Models that wear the same sheets form a cluster; the art the
   cluster uses is packed together, put through Real-ESRGAN and saved as sheets only the cluster names, and the UVs
   move with it. Every faction skin of a model gets the same layout. Art already sharp enough (SHARP px/m) is left.
3. Models bound off their skeleton are fitted to it (unit_models/wtw_fit.py): which, how and the joints of their rigs
   are in unit_models/wtw_fit_rigs.json.
4. Weapons and shields are put where the hands are, fingers closed round them (unit_models/wtw_grips.py + .json).
Always built from the originals: meshes kept as *.before_polish, the modeldb as battle_models.modeldb.before_polish.
Knights of Tyr keep what wtw_knights_of_tyr.py did.
"""
import json
import re
import shutil
import sys
from array import array
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parent / "unit_models"))
import wtw_fit  # noqa: E402
import wtw_grips  # noqa: E402
import wtw_knights_of_tyr as K  # noqa: E402
from unittransfer import edu as edu_mod, mesh, modeldb as mdb  # noqa: E402
from unittransfer.mod import Mod  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
DATA, DB, texio = K.DATA, K.DB, K.texio
DB_KEEP = DB.with_name(DB.name + ".before_polish")
STAGE = K.HERE / "_stage_wtw"
NEW = "unit_models/_Units/warcraft/polish/"
SKIP = {"knights_of_tyr"}
FIT = json.loads((K.HERE / "unit_models/wtw_fit_rigs.json").read_text())
FLAT = 25                          # % of a part's triangles lit flat before it is smoothed
BODY_DEG, ARMS_DEG = 68, 50        # faces meeting at less than this blend; weapons and shields keep more edges
SHARP, GOOD, TOP = 500, 620, 900   # px per metre: leave alone / the least a new sheet should reach / the most it needs
SIZES = [(1024, 1024), (2048, 1024), (2048, 2048), (4096, 2048), (4096, 4096)]
PAD, KEEP_GRAIN = 5, .6


def keep(p):
    return p.with_name(p.name + ".before_polish")


def src(p):
    return keep(p) if keep(p).exists() else p


def visible():
    """{entry name: entry} of every model a unit shows (levels, officers, mount) + any entry sharing their meshes"""
    e = edu_mod.parse_file(DATA / "export_descr_unit.txt")
    db = mdb.parse_text(src(DB).read_text(encoding=mdb.ENCODING))
    by = {x.name.lower(): x for x in db.entries}
    mounts = Mod(DATA.parent).mounts
    names = set()
    for u in e.main_units:
        names |= {str(n).lower() for n in (u.armour_ug_models or [u.soldier_model]) + list(u.officers or [])}
        if u.mount:
            names.add(mounts[u.mount].lower())
    meshes = {r.lower() for n in names for r, _ in by[n].lods}
    names |= {n for n, x in by.items() if any(r.lower() in meshes for r, _ in x.lods)}
    return {n: by[n] for n in sorted(names - SKIP)}


class Part:
    """one mesh: where every island of its UVs lies, per sheet"""

    def __init__(s, rel, mode):
        s.rel, s.mode = rel, mode
        s.m = mesh.read_mesh(src(DATA / rel), layout=True)
        s.P = np.array(s.m.positions, "f8").reshape(-1, 3)
        uv = np.array(s.m.uvs, "f8").reshape(-1, 2)
        if mode == "single":                                   # a mount's one sheet spans u 0..2
            uv[:, 0] /= 2
        s.uv = uv
        s.T = np.concatenate([np.array(g.indices, int).reshape(-1, 3) for g in s.m.groups])
        s.area = np.linalg.norm(np.cross(s.P[s.T[:, 1]] - s.P[s.T[:, 0]], s.P[s.T[:, 2]] - s.P[s.T[:, 0]]), axis=1) / 2
        key = np.unique(np.round(uv, 5), axis=0, return_inverse=True)[1].ravel()
        up = list(range(key.max() + 1))

        def root(a):
            while up[a] != a:
                up[a] = up[up[a]]
                a = up[a]
            return a
        for t in key[s.T]:
            for b in t[1:]:
                up[root(b)] = root(t[0])
        s.isle = np.array([root(k) for k in key])              # per vertex
        s.shift, s.slot = np.zeros((len(uv), 2)), np.zeros(len(uv), int)
        s.boxes = {0: [], 1: []}
        s.wide = 0.
        used = np.unique(s.T)
        for r in np.unique(s.isle[used]):
            v = used[s.isle[used] == r]
            lo, hi = uv[v].min(0), uv[v].max(0)
            f = np.floor((lo + hi) / 2)
            k = int(f[0]) % 2 if mode == "pair" else 0
            sel = s.isle == r
            s.shift[sel], s.slot[sel] = f, k
            s.boxes[k].append((lo - f).tolist() + (hi - f).tolist())
            s.wide = max(s.wide, *(f - lo), *(hi - f - 1))
        s.local = uv - s.shift

    def density(s, slot, size):
        t = s.T[s.slot[s.T[:, 0]] == slot]
        a = s.area[s.slot[s.T[:, 0]] == slot].sum()
        q = s.local[t] * np.array(size)
        px = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])).sum() / 2
        return px, a


def flat_groups(m):
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    out = []
    for i, g in enumerate(m.groups):
        T = np.array(g.indices, int).reshape(-1, 3)
        F = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
        n = np.linalg.norm(F, axis=1)
        ok = n > 1e-9
        if not ok.any():
            continue
        c = np.abs((N[T] * (F / np.maximum(n, 1e-12)[:, None])[:, None]).sum(2))
        if 100 * ((c > np.cos(np.radians(2))).all(1) & ok).sum() / ok.sum() >= FLAT:
            out.append(i)
    return out


def smooth(m):
    """average the normals of the flat parts only"""
    flat = flat_groups(m)
    all_groups = m.groups
    for arms, deg in ((False, BODY_DEG), (True, ARMS_DEG)):
        m.groups = [all_groups[i] for i in flat
                    if all_groups[i].name.lower().startswith(("primary", "secondary", "shield")) == arms]
        if m.groups:
            K.smooth(m, deg)
    m.groups = all_groups
    return len(flat)


def merge(B):
    B = [list(b) for b in B]
    while True:
        out = []
        for b in B:
            for o in out:
                if b[0] < o[2] and o[0] < b[2] and b[1] < o[3] and o[1] < b[3]:
                    o[:] = min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])
                    break
            else:
                out.append(b)
        if len(out) == len(B):
            return out
        B = out


def shelf(sizes, W, H):
    """places of rectangles on W x H, or None: each goes on the lowest skyline spot it fits"""
    sky, at = [(0, 0, W)], {}
    for i in sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0])):
        w, h = sizes[i]
        best = None
        for j, (x, _y, _w) in enumerate(sky):
            if x + w > W:
                continue
            y = max(s[1] for s in sky if s[0] < x + w and s[0] + s[2] > x)
            if y + h <= H and (best is None or (y, x) < best):
                best = (y, x)
        if best is None:
            return None
        y, x = best
        at[i] = (x, y)
        new = []
        for sx, sy, sw in sky:
            if sx + sw <= x or sx >= x + w:
                new.append((sx, sy, sw))
                continue
            if sx < x:
                new.append((sx, sy, x - sx))
            if sx + sw > x + w:
                new.append((x + w, sy, sx + sw - x - w))
        sky = sorted(new + [(x, y + h, w)])
    return [at[i] for i in range(len(sizes))]


def best_fit(sizes, sheet, top):
    """(scale, atlas size, places) of the biggest scale <= top the rectangles fit a sheet at"""
    lo, hi, got = .2, top, None
    for k in [top] + [None] * 12:
        k = k or (lo + hi) / 2
        A = (int(np.ceil(sheet[0] / k)), int(np.ceil(sheet[1] / k)))
        at = shelf(sizes, *A)
        if at:
            got, lo = (sheet[0] / A[0], A, at), k
            if k == top:
                break
        else:
            hi = k
    return got


_size = {}


def size_of(rel):
    if rel.lower() not in _size:
        _size[rel.lower()] = texio.load(str(DATA / rel))[0].size
    return _size[rel.lower()]


def clusters():
    vis = visible()
    parts, rows = {}, []
    for n, x in vis.items():
        main, att = [t for t in x.main_textures], [t for t in x.attach_textures]
        mode = "single" if not att else "same" if {t.texture.lower() for t in main} == {t.texture.lower() for t in att} else "pair"
        for rel in dict.fromkeys(r.lower() for r, _ in x.lods):
            p = parts.get(rel)
            if p is None:
                p = parts[rel] = Part(rel, mode)
            assert p.mode == mode, (n, rel, p.mode, mode)
            if p.area.sum() < 1e-6:
                continue
            for slot, tex in ((0, main), (1, att)):
                if p.boxes[slot] and tex:
                    rows.append((n, p, slot, {t.texture.lower(): t.normal.lower() for t in tex}))
    out = []
    for n, p, slot, tex in rows:
        hit = [c for c in out if c["slot"] == slot and (set(c["tex"]) == set(tex) or p.rel in c["parts"])]
        c = hit[0] if hit else {"slot": slot, "tex": {}, "parts": {}, "names": []}
        for h in hit[1:]:
            for k in ("tex", "parts"):
                c[k].update(h[k])
            c["names"] += h["names"]
            out.remove(h)
        if not hit:
            out.append(c)
        c["tex"].update(tex)
        c["parts"][p.rel] = p
        c["names"].append(n)
    for c in out:
        c["id"] = f"{c['names'][0]}_{'ab'[c['slot']]}"
        c["base"] = np.max([size_of(t) for t in c["tex"]], 0)
        d = np.array([p.density(c["slot"], c["base"]) for p in c["parts"].values()])
        c["dens"] = float(np.sqrt(d[:, 0].sum() / d[:, 1].sum()))
        c["wide"] = max(p.wide for p in c["parts"].values())
        c["do"] = c["dens"] < SHARP
        if not c["do"]:
            continue
        if c["wide"] > .25:                                    # art that tiles on purpose: no repacking
            c["whole"] = True
            c["sheet"] = tuple(int(min(4096, 2 * v)) for v in c["base"])
            c["k"] = c["sheet"][0] / c["base"][0]
            continue
        bx = [b for p in c["parts"].values() for b in p.boxes[c["slot"]]]
        bx = np.array(bx) * np.tile(c["base"], 2) + (-PAD, -PAD, PAD, PAD)
        c["box"] = [(int(np.floor(a)), int(np.floor(b)), int(np.ceil(d_)), int(np.ceil(e))) for a, b, d_, e in merge(bx)]
        wh = [(b[2] - b[0], b[3] - b[1]) for b in c["box"]]
        top = min(4., TOP / c["dens"])
        for s in SIZES:
            f = best_fit(wh, s, top)
            if f and f[0] >= min(top, GOOD / c["dens"]) * .999:
                break
        c["sheet"], (c["k"], c["atlas"], c["at"]) = s, f
    return vis, parts, out


def atlas_of(img, c):
    """the cluster's patches side by side, at the old scale (crops wrap round the sheet like the game's sampler)"""
    if tuple(img.size) != tuple(c["base"]):
        img = K.resize(img, tuple(int(v) for v in c["base"]))
    if c.get("whole"):
        return img
    a = np.asarray(img)
    H, W = a.shape[:2]
    out = np.empty((c["atlas"][1], c["atlas"][0], 4), np.uint8)
    out[:] = np.median(a.reshape(-1, 4)[::97], 0).astype(np.uint8)
    for b, (x, y) in zip(c["box"], c["at"]):
        out[y:y + b[3] - b[1], x:x + b[2] - b[0]] = a[np.arange(b[1], b[3])[:, None] % H, np.arange(b[0], b[2])[None] % W]
    return Image.fromarray(out)


def sharpen(at, size):
    """ESRGAN, then part of what it wiped (grain, small colour shifts) is put back from the original"""
    big = K.resize(K.esrgan(at), size)
    rgb = at.convert("RGB")
    diff = np.asarray(rgb, "f4") - np.asarray(K.resize(big, rgb.size), "f4")
    back = np.stack([np.asarray(Image.fromarray(diff[..., i]).resize(size, Image.BICUBIC)) for i in range(3)], 2)
    big = Image.fromarray(np.clip(np.asarray(big, "f4") + KEEP_GRAIN * back, 0, 255).astype(np.uint8))
    return Image.merge("RGBA", (*big.split(), at.getchannel("A").resize(size, Image.LANCZOS)))


def stem(rel):
    return Path(rel).name.rsplit(".", 1)[0]


def layout(c):
    """what a cluster's sheets depend on; same text = the installed sheets still fit"""
    return json.dumps([sorted(c["names"]), sorted(c["tex"].items()), [int(v) for v in c["base"]], [int(v) for v in c["sheet"]],
                       c.get("box"), c.get("at"), c.get("atlas")])


def refit(m, name):
    o = dict(FIT["models"][name])
    r = FIT["rigs"][o.pop("rig")]
    (wtw_fit.fit_mount if o.pop("horse", False) else wtw_fit.fit)(m, r["names"], r["pivots"], **o)


def build(only, sheets=True):
    vis, parts, cl = clusters()
    fits = {r.lower(): n for n in FIT["models"] for r, _ in vis[n].lods}
    grips = {r.lower(): n for n in wtw_grips.GRIPS for r, _ in vis[n].lods}
    STAGE.mkdir(exist_ok=True)
    swap = json.loads((STAGE / "swap.json").read_text()) if (STAGE / "swap.json").exists() else {}
    touched = set()
    done = json.loads((DATA / NEW / "layout.json").read_text()) if (DATA / NEW / "layout.json").exists() else {}
    for c in cl:
        if only and not set(only) & set(c["names"]):
            continue
        touched |= set(c["parts"])
        if not c["do"]:
            continue
        fresh = sheets and done.get(c["id"]) != layout(c)
        print("new " if fresh else "keep", c["id"], f"{c['dens']:.0f} px/m x{c['k']:.2f} -> {c['sheet']}", flush=True)
        flat = {}
        for tex in c["tex"]:
            new = f"{NEW}{c['id']}_{stem(tex)}.texture"
            if not fresh:
                assert (STAGE / Path(new).name).exists() or (DATA / new).exists(), new
                swap[f"{c['id']}|{tex}"] = new
                continue
            img, hdr = texio.load(str(DATA / tex))
            at = atlas_of(img.convert("RGBA"), c)
            K.save_texture(STAGE / Path(new).name, sharpen(at, c["sheet"]), hdr)
            swap[f"{c['id']}|{tex}"] = new
        pairs = {t.normal.lower() for n in c["names"] for t in (vis[n].attach_textures if c["slot"] else vis[n].main_textures)}
        for nrm in sorted(pairs):
            img, hdr = texio.load(str(DATA / nrm))
            img = img.convert("RGBA")
            if np.asarray(img).reshape(-1, 4).std(0).max() < 1.5:
                continue                                       # a blank normal map fits any layout
            new = f"{NEW}{c['id']}_{stem(nrm)}_n.texture"
            if fresh:
                K.save_texture(STAGE / Path(new).name, K.resize(atlas_of(img, c), tuple(v // 2 for v in c["sheet"])), hdr)
            swap[f"{c['id']}|{nrm}"] = new
        if c.get("whole"):
            continue
        box = np.array(c["box"], "f8")
        place = np.array(c["at"], "f8")
        for p in c["parts"].values():
            v = np.unique(p.T)
            v = v[p.slot[v] == c["slot"]]
            q = p.local[v] * c["base"]
            inside = (q[:, None, 0] >= box[:, 0]) & (q[:, None, 0] <= box[:, 2]) & (q[:, None, 1] >= box[:, 1]) & (q[:, None, 1] <= box[:, 3])
            assert inside.any(1).all(), p.rel
            b = inside.argmax(1)
            n = (q - box[b, :2] + place[b]) / c["atlas"]
            n[:, 0] += c["slot"]
            if p.mode == "single":
                n[:, 0] *= 2
            uv = np.array(p.m.uvs, "f8").reshape(-1, 2)
            uv[v] = n
            p.m.uvs = array("f", uv.ravel().tolist())
    (STAGE / "swap.json").write_text(json.dumps(swap, indent=1))
    names = json.loads((STAGE / "meshes.json").read_text()) if (STAGE / "meshes.json").exists() else {}
    for rel in sorted(touched):
        p = parts[rel]
        if rel in fits:
            refit(p.m, fits[rel])
        if rel in grips:
            wtw_grips.apply(p.m, grips[rel])
        n = smooth(p.m)
        mesh.write_mesh(p.m, STAGE / Path(rel).name)
        names[rel] = Path(rel).name
        print(" ", Path(rel).name, "smoothed parts", n, "of", len(p.m.groups), "fitted" * (rel in fits), "grip" * (rel in grips), flush=True)
    assert len(set(names.values())) == len(names)
    (STAGE / "meshes.json").write_text(json.dumps(names, indent=1))


def retargeted(swap):
    """the original modeldb text with every entry of a cluster on its new sheets"""
    vis, _parts, cl = clusters()
    with open(src(DB), encoding="latin-1", newline="") as f:
        t = f.read()
    for n, x in vis.items():
        ids = {c["slot"]: c["id"] for c in cl if n in c["names"]}
        same = {a.texture.lower() for a in x.main_textures} == {a.texture.lower() for a in x.attach_textures}
        hit = re.findall(rf"\n{len(x.name)} {re.escape(x.name)}(?=\s)", t, re.I)   # the parser lowers the names
        assert len(hit) == 1, (x.name, hit)
        i = t.index(hit[0]) + 1
        r = mdb._Reader(t)
        r.i = i
        mdb._read_entry(r)
        e, pos = t[i:r.i], 0
        for slot, tex in ((0, x.main_textures), (1, x.attach_textures)):
            cid = ids.get(0 if same else slot)
            for a in tex:
                for old in (a.texture, a.normal):
                    j = e.index(f"{len(old)} {old}", pos)
                    new = swap.get(f"{cid}|{old.lower()}", old)
                    e = e[:j] + f"{len(new)} {new}" + e[j + len(f"{len(old)} {old}"):]
                    pos = j + len(f"{len(new)} {new}")
        t = t[:i] + e + t[r.i:]
    mdb.parse_text(t)                                          # reads strictly, or nothing is written
    return t


def install():
    swap = json.loads((STAGE / "swap.json").read_text())
    t = retargeted(swap)
    if not DB_KEEP.exists():
        shutil.copy2(DB, DB_KEEP)
    (DATA / NEW).mkdir(exist_ok=True)
    for new in set(swap.values()):
        if (STAGE / Path(new).name).exists():
            shutil.copy2(STAGE / Path(new).name, DATA / new)
        assert (DATA / new).exists(), new
    wanted = {Path(n).name.lower() for n in swap.values()}
    for p in (DATA / NEW).glob("*.texture"):                   # sheets of clusters that are called otherwise now
        if p.name.lower() not in wanted:
            p.unlink()
    (DATA / NEW / "layout.json").write_text(json.dumps({c["id"]: layout(c) for c in clusters()[2] if c["do"]}))
    for rel, name in json.loads((STAGE / "meshes.json").read_text()).items():
        p = DATA / rel
        if not keep(p).exists():
            shutil.copy2(p, keep(p))
        shutil.copy2(STAGE / name, p)
    with open(DB, "w", encoding="latin-1", newline="") as f:
        f.write(t)
    print("installed", len(set(swap.values())), "sheets")


def remove():
    n = 0
    for p in list((DATA / "unit_models").rglob("*.mesh.before_polish")):
        shutil.move(str(p), str(p)[:-len(".before_polish")])
        n += 1
    if DB_KEEP.exists():
        shutil.move(str(DB_KEEP), str(DB))
    shutil.rmtree(DATA / NEW, ignore_errors=True)
    print("meshes back:", n)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "--plan"
    if arg == "--stage":
        build([a.lower() for a in sys.argv[2:]])
    elif arg == "--meshes":
        build([a.lower() for a in sys.argv[2:]], False)
    elif arg == "--install":
        install()
    elif arg == "--remove":
        remove()
    else:
        px = 0
        for c in clusters()[2]:
            line = f"{c['id']:34s} {len(c['names'])} models {len(c['tex'])} skins {tuple(int(v) for v in c['base'])} {c['dens']:.0f} px/m wide {c['wide']:.2f}"
            if c["do"]:
                px += len(c["tex"]) * c["sheet"][0] * c["sheet"][1]
                line += f" -> x{c['k']:.2f} = {c['dens'] * c['k']:.0f} on {c['sheet']}" + (" WHOLE" if c.get("whole") else f" ({len(c['box'])} patches)")
            print(line if c["do"] else line + "   sharp enough")
        print(f"about {px * 1.33 * 1.25 / 2**30:.1f} GB of sheets")
