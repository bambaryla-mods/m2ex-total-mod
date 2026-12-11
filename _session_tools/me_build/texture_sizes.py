"""DXT textures need sides that are a multiple of 4. Five DaC textures are not (2048x2046, 2047x2048, 1025x1024); M2EX
'resamples' such an attachment half to its diffuse's size and then crashes with a null texture in
Gfx::Texture::Update <- UNIT::MaterialSetFactionTextures (look-check 2026-11-24, ME_Look_5, every crash report).
- bad(): [(path, w, h)] of modeldb textures with a side not a multiple of 4;
- apply(): resizes each to the nearest power of two per side (its diffuse partner's size here), full mip chain.
usage: python texture_sizes.py [--dry]      originals: data/_backup_me_lookcheck_2026-11-24/textures/"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "unit_models")]
from modeldb import parse
import texio
from PIL import Image

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24", "textures")


def _dims(path):
    h = open(path, "rb").read(256)
    i = h.find(b"DDS ")
    if i < 0:
        return None
    hh, ww = struct.unpack("<II", h[i + 12:i + 20])
    return ww, hh


def bad():
    paths = set()
    for e in parse(open(DB, encoding="latin-1", newline="").read())[2]:
        paths |= {x for r in e["tex"] for x in r[1:3] if x} | {x for r in e["att"] for x in r[1:3] if x}
    out = []
    for p in sorted(paths):
        q = os.path.join(SD, p)
        d = os.path.exists(q) and _dims(q)
        if d and (d[0] % 4 or d[1] % 4):
            out.append((p, d[0], d[1]))
    return out


def _pow2(n):
    return min((1 << k for k in range(2, 14)), key=lambda v: (abs(v - n), -v))


def apply(dry):
    B = bad()
    for p, w, h in B:
        print(f"{p}: {w}x{h} -> {_pow2(w)}x{_pow2(h)}", "(dry)" if dry else "")
    if dry:
        return B
    for p, w, h in B:
        q = os.path.join(SD, p)
        dst = os.path.join(BACKUP, p.replace("/", "__"))
        os.makedirs(BACKUP, exist_ok=True)
        if not os.path.exists(dst):
            shutil.copy2(q, dst)
        img, hdr = texio.load(q)
        texio.save(q, img.resize((_pow2(w), _pow2(h)), Image.LANCZOS), hdr)
    return B


if __name__ == "__main__":
    apply("--dry" in sys.argv)
