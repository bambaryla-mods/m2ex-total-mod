"""WTW library unit "Knights of Tyr": smooth shading + a sharper body sheet of his own (user 2026-12-13).

    <toolkit>/runtime/python.exe wtw_knights_of_tyr.py            stage + install
    <toolkit>/runtime/python.exe wtw_knights_of_tyr.py --stage    only build into _stage_tyr/
    <toolkit>/runtime/python.exe wtw_knights_of_tyr.py --remove   original mesh and texture lines back

1. Nearly every triangle carried its own normals (flat, cut-gem light). Normals are averaged over the faces that meet at
   a point within SMOOTH degrees, per mesh part, so rounded parts blend and real edges stay. Shape/weights untouched.
2. His body art was ~320x285 px of units_10_body, a sheet 30-odd other entries share. The four patches he uses go
   through Real-ESRGAN (colour) / Lanczos (alpha, normal map) onto a sheet only he names, and his UVs move with them.
The weapon/shield sheet (units_10_arms) is not changed. The original mesh is kept as *.before_smooth.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from array import array
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "unit_models"), str(HERE.parents[1] / "Medieval2-GUI-Toolkit")]
import texio  # noqa: E402
from unittransfer import mesh, modeldb as mdb  # noqa: E402

DATA = HERE.parents[2] / "UnitLibrary" / "WTW" / "data"
TEXCONV = os.environ.get("TEXCONV", "texconv.exe")  # DirectXTex texconv: set TEXCONV to its full path, or put it on PATH
ESRGAN = HERE / "esrgan" / "realesrgan-ncnn-vulkan.exe"
MESH = DATA / "unit_models/_Units/warcraft/human/Knights_of_Tyr_lod0.mesh"
KEEP = MESH.with_name(MESH.name + ".before_smooth")
DB = DATA / "unit_models/battle_models.modeldb"
OLD = "unit_models/_Units/warcraft/troll/textures/units_10_body"
NEW = "unit_models/_Units/warcraft/human/textures/knights_of_tyr_body"
STAGE = HERE / "_stage_tyr"
SIZE, PAD, SMOOTH = 2048, 6, 62
GEM = 16           # a loose piece of this few faces (the shoulder clasps) is cut like a gem: its edges stay
#: part -> where its patch goes on the new sheet (x, y) and how much bigger it gets
PLACE = {"Body": (0, 0, 4.0), "equipment13": (1338, 0, 2.65), "equipment2": (0, 1190, 1.7), "Helmet": (424, 1190, 3.2)}
PLAIN = {"equipment2"}                  # the cape: ESRGAN wipes out its cloth grain, so it is only resized


def smooth(m, deg=SMOOTH):
    P = np.array(m.positions, "f8").reshape(-1, 3)
    N = np.array(m.normals, "f8").reshape(-1, 3)
    _, at = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    at = at.ravel()
    out = N.copy()
    for g in m.groups:
        T = np.array(g.indices, int).reshape(-1, 3)
        e = [P[T[:, k]] for k in range(3)]
        F = np.cross(e[1] - e[0], e[2] - e[0])
        F *= np.where((F[:, None] * N[T]).sum((1, 2)) < 0, -1, 1)[:, None]          # outward, as the old normals say
        U = F / np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-12)
        # a corner's share is the face's angle there, so a quad cut either way shades the same
        near, own = defaultdict(list), defaultdict(list)
        for t in range(len(T)):
            for k in range(3):
                a, b = e[(k + 1) % 3][t] - e[k][t], e[(k + 2) % 3][t] - e[k][t]
                w = np.arccos(np.clip(a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12), -1, 1))
                near[at[T[t, k]]].append((t, w))
                own[T[t, k]].append(t)
        piece = list(range(len(T)))                            # faces joined through shared points = one piece

        def root(t):
            while piece[t] != t:
                t = piece[t]
            return t
        for faces in near.values():
            for t, _ in faces[1:]:
                piece[root(t)] = root(faces[0][0])
        roots = np.array([root(t) for t in range(len(T))])
        gem = np.bincount(roots, minlength=len(T))[roots] <= GEM
        c = np.cos(np.radians(deg))
        for v, mine in own.items():
            ref = U[mine].sum(0)
            ref /= max(np.linalg.norm(ref), 1e-12)
            s = sum((U[t] * w for t, w in near[at[v]] if U[t] @ ref > (.985 if gem[mine[0]] else c)), np.zeros(3))
            if np.linalg.norm(s) > 1e-9:
                out[v] = s / np.linalg.norm(s)
    m.normals = array("f", out.ravel().tolist())


def resize(im, size):
    """channel by channel: Pillow's RGBA resize blackens texels whose alpha is 0"""
    return Image.merge(im.mode, [c.resize(size, Image.LANCZOS) for c in im.split()])


def esrgan(im):
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "i.png"), os.path.join(td, "o.png")
        im.convert("RGB").save(i)
        r = subprocess.run([str(ESRGAN), "-i", i, "-o", o, "-n", "realesrgan-x4plus", "-s", "4"], cwd=ESRGAN.parent,
                           capture_output=True, text=True)
        if not os.path.exists(o):
            raise SystemExit("realesrgan failed:\n" + r.stderr[-2000:])
        return Image.open(o).convert("RGB")


def save_texture(dst, img, hdr):
    with tempfile.TemporaryDirectory() as td:
        img.save(os.path.join(td, "t.png"))
        subprocess.run([TEXCONV, "-nologo", "-y", "-f", "BC3_UNORM", "-m", "0", "-o", td, os.path.join(td, "t.png")],
                       check=True, stdout=subprocess.DEVNULL)
        dds = open(os.path.join(td, "t.dds"), "rb").read()
    assert dds[:4] == b"DDS "
    Path(dst).write_bytes(hdr + dds)


def build():
    STAGE.mkdir(exist_ok=True)
    m = mesh.read_mesh(KEEP if KEEP.exists() else MESH, layout=True)
    smooth(m)
    uv = np.array(m.uvs, "f8").reshape(-1, 2)                  # the reader gives u 0..1 = body sheet, 1..2 = arms sheet
    img, hdr = texio.load(str(DATA / (OLD + ".texture")))
    nrm, nhdr = texio.load(str(DATA / (OLD + "_normal.texture")))
    img, nrm = img.convert("RGBA"), nrm.convert("RGBA")
    W, H = img.size
    sheet = Image.new("RGBA", (SIZE, SIZE), (96, 94, 96, 255))
    flat = Image.new("RGBA", (SIZE, SIZE), tuple(int(v) for v in np.median(np.asarray(nrm).reshape(-1, 4), 0)))
    moved = np.zeros(len(uv), bool)
    for g in m.groups:
        v = np.unique(np.array(g.indices, int))
        if uv[v, 0].min() >= 1:
            continue                                           # weapon / shield: the arms sheet
        x, y, k = PLACE[g.name]
        assert uv[v, 0].max() < 1 and not moved[v].any()
        moved[v] = True
        lo = np.floor(uv[v].min(0) * (W, H)).astype(int) - PAD
        hi = np.ceil(uv[v].max(0) * (W, H)).astype(int) + PAD
        box, size = (*lo, *hi), tuple(int(round(d * k)) for d in hi - lo)
        assert x + size[0] <= SIZE and y + size[1] <= SIZE, (g.name, size)
        c = img.crop(box)
        up = Image.merge("RGBA", (*resize(c.convert("RGB") if g.name in PLAIN else esrgan(c), size).split(), c.getchannel("A").resize(size, Image.LANCZOS)))
        sheet.paste(up, (x, y))
        flat.paste(resize(nrm.crop(box), size), (x, y))
        uv[v] = ((uv[v] * (W, H) - lo) * np.array(size) / (hi - lo) + (x, y)) / SIZE
        print(f"  {g.name}: {tuple((hi - lo).tolist())} px -> {size}")
    m.uvs = array("f", uv.ravel().tolist())
    save_texture(STAGE / "body.texture", sheet, hdr)
    save_texture(STAGE / "body_normal.texture", flat, nhdr)
    mesh.write_mesh(m, STAGE / "tyr.mesh")
    sheet.save(STAGE / "body.png")


def retarget(a, b, entry="knights_of_tyr"):
    """swap texture path a -> b in that one modeldb entry"""
    with open(DB, encoding="latin-1", newline="") as f:
        t = f.read()
    i = t.index(f"\n{len(entry)} {entry}") + 1
    r = mdb._Reader(t)
    r.i = i
    mdb._read_entry(r)
    e = t[i:r.i]
    for suf in (".texture", "_normal.texture"):
        e = e.replace(f"{len(a + suf)} {a + suf}", f"{len(b + suf)} {b + suf}")
    t2 = t[:i] + e + t[r.i:]
    mdb.parse_text(t2)                                         # reads strictly, or nothing is written
    with open(DB, "w", encoding="latin-1", newline="") as f:
        f.write(t2)
    return e.count(b)


def main():
    if "--remove" in sys.argv:
        if KEEP.exists():
            shutil.copy2(KEEP, MESH)
            KEEP.unlink()
        print("lines back:", retarget(NEW, OLD))
        for suf in (".texture", "_normal.texture"):
            (DATA / (NEW + suf)).unlink(missing_ok=True)
        return
    build()
    if "--stage" in sys.argv:
        return
    if not KEEP.exists():
        shutil.copy2(MESH, KEEP)
    shutil.copy2(STAGE / "body.texture", DATA / (NEW + ".texture"))
    shutil.copy2(STAGE / "body_normal.texture", DATA / (NEW + "_normal.texture"))
    shutil.copy2(STAGE / "tyr.mesh", MESH)
    print("texture lines changed:", retarget(OLD, NEW))


if __name__ == "__main__":
    main()
