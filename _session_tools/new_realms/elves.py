"""Elves (spec, "Elves"). The neck samples the forehead strip of an unused gold-skinned face while the elf's own face is
pale: repainted in the skin tone of that face, in all four sheets. The hands are gauntlets. Three sets have dark ones; in
the gold set (aw) the fingers are yellow and read as skin, so they become dark leather gloves under the gold cuff (bare
pink fingers were tried: they end in a ragged line across the cuff). Re-runnable: always starts from the backup.
usage: python -m new_realms.elves [--apply] [preview.png]"""
import os, sys, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import common as C
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
import texio
from m2mesh import Mesh
from build_officer_flags_lib import save_tc

A = os.path.join(C.SD, "unit_models", "_Units", "tw_testwup", "aldmer")
MESH = os.path.join(A, "elfhead", "adsw_elfhead_lod0.mesh")      # neck and arms are the same in all four meshes
SHEETS = ("ax", "aw", "az", "ab")
FINGERS = (12, 16)
GLOVE = np.array([74., 54., 42.])                                 # dark brown leather
YELLOW_HANDS = ("aw",)


def original(path):
    """the file as it was before this module (backup)"""
    return C.backup(path)


def masks(size):
    """float masks 0..1 of the neck strip and of the finger tile"""
    m = Mesh(MESH); UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2); B = m.bone_idx()
    G = {g.cat: g for g in m.groups}
    out = []
    for tris in (G["Neck"].tris, [t for t in G["Arms"].tris if all(B[i, 2] in FINGERS for i in t)]):
        im = Image.new("L", (size, size), 0); d = ImageDraw.Draw(im)
        for t in tris:
            d.polygon([((2 * UV[i, 0] % 1) * size, (UV[i, 1] % 1) * size) for i in t], fill=255, outline=255)
        im = im.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2))
        out.append(np.asarray(im).astype(float) / 255)
    return out


def skin(att):
    """median of the cheek and nose texels of the first elf face on the attachment sheet"""
    a = np.asarray(att.convert("RGB")).astype(float); H, W = a.shape[:2]
    m = Mesh(MESH); UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    g = [g for g in m.groups if g.cat == "head"][0]
    vs = sorted({i for t in g.tris for i in t}); x, y = (2 * UV[vs, 0] - 1) * W, UV[vs, 1] * H
    cx, cy, w, h = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2, x.max() - x.min(), y.max() - y.min()
    box = a[int(cy - h * .12):int(cy + h * .12), int(cx - w * .2):int(cx + w * .2)].reshape(-1, 3)
    lum = box.mean(1)
    return np.median(box[(lum > np.percentile(lum, 35))], 0)


def repaint(diff, att, gloves):
    d = np.asarray(diff.convert("RGBA")).astype(float).copy()
    neck, fing = masks(d.shape[0])
    for m, colour, keep in ((neck, skin(att), 0.25), (fing if gloves else fing * 0, GLOVE, 0.7)):
        L = d[..., :3].mean(2); inside = m > 0.9
        if not inside.any():
            continue
        rel = np.clip(L / max(np.median(L[inside]), 8), 0.4, 1.7)
        new = colour[None, None] * (1 - keep + keep * rel)[..., None]
        d[..., :3] = d[..., :3] * (1 - m[..., None]) + new * m[..., None]
    return Image.fromarray(np.clip(d, 0, 255).astype("uint8"), "RGBA")


def main(argv):
    shots = []
    for k in SHEETS:
        dp = os.path.join(A, "textures", f"{k}_tx.texture")
        d, hd = texio.load(original(dp))
        att = texio.load(os.path.join(A, "elfhead", "textures", f"{k}_tx_elfhead_att.texture"))[0]
        d2 = repaint(d, att, k in YELLOW_HANDS)
        if "--apply" in argv:
            C.game_closed()
            save_tc(dp, d2, hd)
        shots.append((d2, att))
    print("elves:", "written" if "--apply" in argv else "dry", SHEETS)
    return shots


if __name__ == "__main__":
    main(sys.argv[1:])
