"""Rebuild the 4 magnate-regiment flag sheets (y1648_flagger_luc_*) from clean Wikimedia Commons art, at 2x resolution.
2026-11-16: the Lucium-cell versions looked right but "very crispy" (low-res). Sources (downloaded to SRC):
  gb.png       File:Flag of Great Britain (1707-1800).svg            public domain
  pl_coa.png   File:Herb Rzeczypospolitej Obojga Narodow.svg         CC BY-SA 3.0
  koln_coa.png File:Coat of Arms of Electorate of Cologne.svg        CC BY-SA 4.0
  wal.png      File:Flag of Wallachia.svg (eagle, recoloured gold)   public domain
usage: python build_magnate_flags.py <SS6.3 mod dir> <1648 mod dir> <source png dir> [--dry] [--preview DIR]
Orientation: the flag cloth shows its sheet mirrored across the anti-diagonal (1648 tests 2026-11-16: crown right on
the sheet = crown up in game), so the upright art is written with Image.TRANSVERSE. The upright art is composed at
1.57:1, the proportion the Lucium cells had (the user confirmed those looked right)."""
import sys, os, math, shutil, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texio
from PIL import Image, ImageFilter, ImageChops

SS, YM, SRC = sys.argv[1], sys.argv[2], sys.argv[3]
DRY = "--dry" in sys.argv
PREV = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
TEMPLATE = os.path.join(YM, "_backup_poland_flags_2026-11-16", "flagger_poland.texture")
OUTDIR = os.path.join(SS, "data", "unit_models", "_Units", "y1648", "AttachmentSets")
# M2EX packs body + attachment side by side and RESAMPLES the attachment to the body's size ("data.invalid ... the
# attachment half will be resampled to fit"). So the flag sheet (768 originally) only gains detail if the body grows
# too: these flaggers get their own 2048 body/normal copies (BODY_2K) and 2048 flag sheets.
SIZE = 2048
SCALE = SIZE / 768
Y1648 = os.path.join(SS, "data", "unit_models", "_Units", "y1648")
BODY_2K = [("officers/textures/trommler_poland.texture", "officers/textures/trommler_poland_2k.texture"),
           ("officers/textures/trommler_normal.texture", "officers/textures/trommler_normal_2k.texture")]
# Pillow's DXT5 encoder posterises badly (the "ultra crunchy" look in game, 2026-11-16): encode with DirectXTex texconv
TEXCONV = os.environ.get("TEXCONV", "texconv.exe")  # DirectXTex texconv: set TEXCONV to its full path, or put it on PATH
NORM_SRC = os.path.join(SS, "data", "unit_models", "_Units", "y1648", "AttachmentSets", "flagger_all_norm.texture")
CLOTH = [(55, 48, 290, 282), (371, 47, 606, 280)]  # flag squares on the 768 sheet
W, H = 1080, 690                                    # upright flag art (as seen in game)


def src(name):
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    return im


def field(rgb):
    return Image.new("RGBA", (W, H), rgb + (255,))


def place(base, art, height_frac, cy=0.5):
    a = art.copy()
    h = int(H * height_frac); w = int(a.width * h / a.height)
    a = a.resize((w, h), Image.LANCZOS)
    base.alpha_composite(a, ((W - w) // 2, int(H * cy - h / 2)))
    return base


def gold_eagle(im):
    """the Wallachian eagle: black parts -> gold with a dark outline; the red cross/star and green tree stay"""
    px = im.load()
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); po = out.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a < 10 or (r > 235 and g > 235 and b > 235):
                continue  # white background
            if r < 90 and g < 90 and b < 90:
                po[x, y] = (226, 172, 36, 255)
            else:
                po[x, y] = (r, g, b, 255)
    alpha = out.split()[3]
    ring = ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(7)), alpha)
    outline = Image.new("RGBA", im.size, (70, 40, 5, 255)); outline.putalpha(ring)
    res = Image.new("RGBA", im.size, (0, 0, 0, 0)); res.alpha_composite(outline); res.alpha_composite(out)
    return res.crop(res.getbbox())


def flags():
    gb = src("gb.png").resize((W, H), Image.LANCZOS)
    pl = place(field((150, 18, 26)), src("pl_coa.png"), 0.84)
    koln = place(field((242, 240, 234)), src("koln_coa.png"), 0.70)
    wal = Image.new("RGBA", (W, H))
    for i, c in enumerate([(0, 40, 120), (200, 16, 30), (252, 205, 20)]):
        wal.paste(c + (255,), (0, i * H // 3, W, (i + 1) * H // 3 + 1))
    eagle = gold_eagle(src("wal.png"))
    place(wal, eagle, 0.78)
    return {"britain": gb, "poland": pl, "cologne": koln, "wallachia": wal}


def cloth_shade(im):
    """soft vertical folds + a little light falloff, so the flag reads as cloth, not paint"""
    sh = Image.new("L", (W, H)); p = sh.load()
    for x in range(W):
        f = 0.5 * math.sin(x / W * 2 * math.pi * 2.3 + 0.7) + 0.3 * math.sin(x / W * 2 * math.pi * 5.1 + 2.0)
        for y in range(H):
            v = 0.96 + 0.03 * f - 0.03 * (y / H)  # light: the folds now come from the smoothed normal map
            p[x, y] = max(0, min(255, int(v * 255)))
    rgb = ImageChops.multiply(im.convert("RGB"), Image.merge("RGB", [sh] * 3))
    return rgb


def save_tc(dst, img, hdr):
    """img -> BC3 DDS with a full mip chain via texconv, written as a .texture (48-byte header + DDS)"""
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "t.png")
        img.save(src)
        subprocess.run([TEXCONV, "-nologo", "-y", "-f", "BC3_UNORM", "-m", "0", "-o", td, src], check=True,
                       stdout=subprocess.DEVNULL)
        dds = open(os.path.join(td, "t.dds"), "rb").read()
    assert dds[:4] == b"DDS "
    open(dst, "wb").write(hdr + dds)


rect = lambda r: tuple(int(round(v * SCALE)) for v in r)


def smooth_normal():
    """the shared flag normal map has a crinkled-fabric noise on the cloth: keep the big folds, blur the noise away"""
    nm, _ = texio.load(NORM_SRC)
    nm = nm.resize((SIZE, SIZE), Image.LANCZOS)
    for r in CLOTH:
        r2 = rect(r)
        nm.paste(nm.crop(r2).filter(ImageFilter.GaussianBlur(9)), r2[:2])
    return nm


tpl, hdr = texio.load(TEMPLATE)
tpl2 = tpl.resize((SIZE, SIZE), Image.LANCZOS)
os.makedirs(OUTDIR, exist_ok=True)
for s_rel, d_rel in BODY_2K:  # the body half must match the 2048 flag sheet, or M2EX shrinks the sheet to the body
    b, bh = texio.load(os.path.join(Y1648, *s_rel.split("/")))
    if not DRY:
        save_tc(os.path.join(Y1648, *d_rel.split("/")), b.resize((SIZE, SIZE), Image.LANCZOS), bh)
    print("body ->", d_rel, "(dry)" if DRY else "")
for key, art in flags().items():
    up = cloth_shade(art)
    if PREV:
        up.save(os.path.join(PREV, f"upright_{key}.png"))
    sheet_art = up.transpose(Image.TRANSVERSE)  # upright -> as the cloth samples it
    img = tpl2.copy()
    for r in CLOTH:
        r2 = rect(r)
        e = sheet_art.resize((r2[2] - r2[0], r2[3] - r2[1]), Image.LANCZOS).convert("RGBA")
        e.putalpha(img.crop(r2).split()[3])
        img.paste(e, r2[:2])
    dst = os.path.join(OUTDIR, f"flagger_luc_{key}.texture")
    if not DRY:
        save_tc(dst, img, hdr)
    print(key, "->", "(dry)" if DRY else dst, img.size)

nm = smooth_normal()
ndst = os.path.join(OUTDIR, "flagger_luc_norm.texture")
if PREV:
    nm.save(os.path.join(PREV, "luc_norm.png"))
if not DRY:
    save_tc(ndst, nm, hdr)
print("normal ->", "(dry)" if DRY else ndst, nm.size)
