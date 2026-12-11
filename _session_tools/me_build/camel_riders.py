"""Desert Uruk Camel-Riders' own name and card (user 2026-11-25). DaC gives them the Black Uruk Warg-Riders' dictionary,
so they showed that name and card. New dictionary me_desert_uruk_camel_riders: name, description, a card (48x64) and an
info picture rendered from the rider together with the camel, in every owner's folder.
usage: python camel_riders.py [--dry] [--revert]      backup: data/_backup_me_lookcheck_2026-11-25/"""
import os, re, sys, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "unit_models")]
import modeldb as mdb
import texio
import guns_mesh

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, TXT = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-25")
MANIFEST = os.path.join(HERE, "camel_riders.json")
TYPE, OLD, NEW = "me_desert_uruk_camel_riders", "me_black_uruk_wargs", "me_desert_uruk_camel_riders"
RIDER, MOUNT = "me_ghash_rider_upg0", "me_mount_warg_camel_isen"
TEXTS = [(NEW, "Desert Uruk Camel-Riders"),
         (NEW + "_descr", "\\n\\nUruks bred for the far south ride the great desert camels of Harad, beasts taller than any "
                          "horse and twice as foul-tempered. Horses shy from their smell, and men on foot do not like to stand "
                          "where they charge. The riders are Uruks first and horsemen a distant second, but on sand and stone "
                          "they reach places no warg could, and they arrive angry."),
         (NEW + "_descr_short", "Light cavalry: Uruk raiders on desert camels. Frightens horses and infantry.")]


def _entry(E, name, fac):
    e = E[name.lower()]
    tex = next((r for r in e["tex"] if r[0] == fac), e["tex"][0])
    att = next((r for r in e["att"] if r[0] == fac), e["att"][0] if e["att"] else None)
    return os.path.join(SD, *e["lods"][0][0].split("/")), os.path.join(SD, *tex[1].split("/")), \
        os.path.join(SD, *att[1].split("/")) if att else None


def render(parts, size, deg=-35.0):
    """rider + mount in one frame (both models share the origin). parts = [(mesh, body, att)]."""
    tris, P_all = [], []
    for mesh, body, att in parts:
        m = guns_mesh.Mesh(mesh)
        P = m.positions().astype(float)
        UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
        B = np.asarray(texio.load(body)[0].convert("RGB")).astype(np.float32)
        A = np.asarray(texio.load(att)[0].convert("RGB")).astype(np.float32) if att else B
        seen = set()
        for g in m.groups:
            if len(g.tris) <= 1 or g.cat.lower().startswith("secondaryactive") or g.cat in seen:
                continue
            seen.add(g.cat)
            for t in g.tris:
                tris.append((P[list(t)], UV[list(t)], B, A))
        P_all.append(P[sorted({i for g in m.groups if len(g.tris) > 1 for t in g.tris for i in t})])
    allp = np.vstack(P_all)
    lo, hi = allp.min(0), allp.max(0)
    sc = size / (max(hi - lo) * 1.05)
    c = (lo + hi) / 2
    a = np.radians(deg)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    prepared = []
    for pts, uv, B, A in tris:
        q = (pts - c) @ R.T
        prepared.append((-q[:, 2].mean(), q, uv, B, A))
    for _, q, uv, B, A in sorted(prepared, key=lambda x: x[0]):
        n = np.cross(q[1] - q[0], q[2] - q[0])
        ln = np.linalg.norm(n)
        sh = 0.55 + 0.45 * abs(n[2] / ln) if ln > 0 else 0.7
        u, v = uv.mean(0)
        T, x = (B, 2 * u) if u < 0.5 else (A, 2 * u - 1)
        H, W = T.shape[:2]
        col = T[int(np.clip(v * H, 0, H - 1)), int(np.clip(x * W, 0, W - 1))]
        d.polygon([(p[0] * sc + size / 2, size / 2 - p[1] * sc) for p in q], fill=tuple(int(x * sh) for x in col) + (255,))
    return im


def fit(img, w, h, bg=(0, 0, 0, 0)):
    x0, y0, x1, y1 = img.getbbox()
    crop = img.crop((x0, y0, x1, y1))
    s = min(w / crop.width, h / crop.height)
    crop = Image.merge("RGBA", [ch.resize((max(1, round(crop.width * s)), max(1, round(crop.height * s))), Image.LANCZOS)
                                for ch in crop.split()])
    out = Image.new("RGBA", (w, h), bg)
    out.alpha_composite(crop, ((w - crop.width) // 2, h - crop.height))
    return out.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=1))


def apply(dry):
    if os.path.exists(MANIFEST):
        raise SystemExit("already applied; --revert first")
    edu = open(EDU, encoding="latin-1", newline="").read()
    m = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % TYPE, edu)
    blk = m.group(0)
    new_blk = re.sub(r"(?m)^(dictionary[ \t]+)%s([ \t]*\r?)$" % OLD, r"\g<1>%s\g<2>" % NEW, blk, count=1)
    assert new_blk != blk
    own = [x.strip() for x in re.search(r"(?m)^ownership\s+([^\r\n]*)", blk).group(1).split(",") if x.strip()]
    db = open(os.path.join(SD, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read()
    E = {e["name"].lower(): e for e in mdb.parse(db)[2]}
    big = render([_entry(E, MOUNT, own[0]), _entry(E, RIDER, own[0])], 640)
    card, info = fit(big, 48, 64), fit(big, 432, 172, (24, 22, 20, 255))
    files = {}
    for f in own:
        files[f"ui/units/{f}/#{NEW}.tga"] = card
        files[f"ui/unit_info/{f}/{NEW}_info.tga"] = info
    print(f"{TYPE}: dictionary {OLD} -> {NEW}; owners {own}; {len(files)} card files", "(dry)" if dry else "")
    if dry:
        S = os.environ.get("PREVIEW")
        if S:
            card.resize((192, 256), Image.NEAREST).save(os.path.join(S, "camel_card.png"))
            info.save(os.path.join(S, "camel_info.png"))
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (EDU, TXT):
        bk = os.path.join(BACKUP, os.path.basename(p) + ".before_camel")
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    open(EDU, "w", encoding="latin-1", newline="").write(edu.replace(blk, new_blk, 1))
    t = open(TXT, encoding="utf-16", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.rstrip("\r\n") + nl + nl.join("{%s}%s" % kv for kv in TEXTS) + nl
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    for rel, img in files.items():
        p = os.path.join(SD, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        img.save(p)
    json.dump({"block_old": blk, "block_new": new_blk, "files": sorted(files)}, open(MANIFEST, "w"), indent=1)


def revert():
    M = json.load(open(MANIFEST))
    edu = open(EDU, encoding="latin-1", newline="").read()
    open(EDU, "w", encoding="latin-1", newline="").write(edu.replace(M["block_new"], M["block_old"], 1))
    t = open(TXT, encoding="utf-16", newline="").read()
    keys = {k for k, _ in TEXTS}
    t = "".join(l for l in t.splitlines(True) if not (re.match(r"\{([^}]+)\}", l) and re.match(r"\{([^}]+)\}", l).group(1) in keys))
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    for rel in M["files"]:
        p = os.path.join(SD, *rel.split("/"))
        if os.path.exists(p):
            os.remove(p)
    os.remove(MANIFEST)
    print("reverted")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
