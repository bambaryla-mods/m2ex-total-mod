"""Variag flag (2026-12-07; user: "Variags shouldnt use Rhun Banners and officers"). The Variags had no flag of their own;
their own Khand units carry back-banners (DaC khand art, variag_nobles2_att): a gold sun with a red trident and gold
diamonds in the corners, on red or on black. The BLACK one becomes the Variag flag (Rhun's is red).

  1. crop the black back-banner from variag_nobles2_att, Real-ESRGAN x4 (x4plus)
  2. lift the sun and one corner diamond off the dark cloth (bright/saturated pixels, connected components)
  3. draw them on a flat field of the cloth's own dark colour, 1.75:1 (the banner cloth's aspect)
Output: flag_sources/factions/variags.png (+ sources.tsv row). usage: python variags_flag.py [preview.png]"""
import os, sys, subprocess, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import texio

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(SS, "data", "unit_models", "_Units", "me_dac", "khand", "textures", "variag_nobles2_att.texture")
BOX = (458, 738, 612, 1023)                  # the black back-banner on that 1024 sheet
EXE = os.path.join(HERE, "..", "esrgan", "realesrgan-ncnn-vulkan.exe")
OUT = os.path.join(HERE, "flag_sources", "factions", "variags.png")
W, H = 1750, 1000


def upscale(img):
    d = tempfile.mkdtemp()
    i, o = os.path.join(d, "i.png"), os.path.join(d, "o.png")
    img.save(i)
    subprocess.run([EXE, "-i", i, "-o", o, "-n", "realesrgan-x4plus", "-s", "4"], cwd=os.path.dirname(EXE),
                   check=True, capture_output=True)
    return Image.open(o).convert("RGB")


def main():
    im, _ = texio.load(SRC)
    crop = im.convert("RGB").crop(BOX)
    big = np.asarray(upscale(crop)).astype(np.float32)
    lum = big.mean(2)
    sat = big.max(2) - big.min(2)
    field = np.median(big[(lum < np.percentile(lum, 50))], axis=0)
    ink = (lum > field.mean() + 45) | (sat > 60)
    ink = ndimage.binary_closing(ink, iterations=2)
    ink = ndimage.binary_fill_holes(ink)
    lab, n = ndimage.label(ink)
    objs = ndimage.find_objects(lab)
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    h, w = lum.shape
    sun_i = max(range(n), key=lambda k: sizes[k] if abs((objs[k][1].start + objs[k][1].stop) / 2 - w / 2) < w * 0.2 else 0)
    corners = [k for k in range(n) if k != sun_i and sizes[k] > sizes[sun_i] * 0.03]
    dia_i = min(corners, key=lambda k: objs[k][0].start + objs[k][1].start)      # the top-left one

    def piece(k):
        sl = objs[k]
        rgb = big[sl].copy()
        a = (lab[sl] == k + 1).astype(np.float32)
        a = ndimage.gaussian_filter(a, 0.8)
        return Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype(np.uint8), "RGBA")

    sun, dia = piece(sun_i), piece(dia_i)
    fcol = tuple(int(c) for c in field)
    out = Image.new("RGBA", (W, H), fcol + (255,))
    sh = int(H * 0.56)
    sun = sun.resize((round(sun.width * sh / sun.height), sh), Image.LANCZOS)
    out.alpha_composite(sun, ((W - sun.width) // 2, (H - sun.height) // 2))
    dh = int(H * 0.16)
    dia = dia.resize((round(dia.width * dh / dia.height), dh), Image.LANCZOS)
    m = int(H * 0.07)
    for x, y in ((m, m), (W - m - dia.width, m), (m, H - m - dh), (W - m - dia.width, H - m - dh)):
        out.alpha_composite(dia, (x, y))
    out.convert("RGB").save(OUT)
    print("field", fcol, "sun", objs[sun_i], "diamond", objs[dia_i], "->", OUT)
    tsv = os.path.join(os.path.dirname(OUT), "sources.tsv")
    rows = open(tsv, encoding="utf-8").read()
    if "\nvariags\t" not in rows:
        open(tsv, "a", encoding="utf-8").write("variags\tself-made 2026-12-07 from the Variags' own Khand back-banner "
                                               "(variag_nobles2_att, black), ESRGAN x4, sun + diamonds on flat field\n")
    if len(sys.argv) > 1:
        out.convert("RGB").resize((875, 500)).save(sys.argv[1])


if __name__ == "__main__":
    main()
