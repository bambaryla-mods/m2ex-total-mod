"""AI-upscale an M2TW diffuse .texture with Real-ESRGAN (2026-12-07; first used for the Lazarite sheets and the
Albanian Light Archers' cloth). The RGB goes through realesrgan-x4plus (4x, GPU) and is resized to --size (default
2048); the alpha channel is resized plainly (Lanczos - ESRGAN only takes RGB). The first --apply keeps the original in
data/_backup_esrgan/<path>, and every later run starts from that original, so re-running never upscales twice.
Normal maps: do NOT feed them through ESRGAN (it treats them as a picture); leave them or resize plainly.
usage: python esrgan_texture.py <texture path relative to data/> [--size 2048] [--model realesrgan-x4plus] [--apply]
  without --apply: writes _stage_esrgan/<name>.texture and a before/after crop sheet <name>_cmp.png"""
import os, sys, shutil, subprocess, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import texio

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
EXE = os.path.join(HERE, "esrgan", "realesrgan-ncnn-vulkan.exe")
BAK = os.path.join(SD, "_backup_esrgan")
STAGE = os.path.join(HERE, "_stage_esrgan")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def upscale(rel, size, model):
    src = os.path.join(SD, rel)
    bak = os.path.join(BAK, rel)
    img, hdr = texio.load(bak if os.path.exists(bak) else src)
    A = np.array(img)
    with tempfile.TemporaryDirectory() as td:
        i, o = os.path.join(td, "in.png"), os.path.join(td, "out.png")
        Image.fromarray(A[..., :3]).save(i)
        r = subprocess.run([EXE, "-i", i, "-o", o, "-n", model, "-s", "4"], cwd=os.path.dirname(EXE),
                           capture_output=True, text=True)
        if not os.path.exists(o):
            raise SystemExit("realesrgan failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
        rgb = Image.open(o).convert("RGB").resize((size, size), Image.LANCZOS)
    alpha = Image.fromarray(A[..., 3]).resize((size, size), Image.LANCZOS)
    out = Image.merge("RGBA", (*rgb.split(), alpha))
    return img, out, hdr


def compare(before, after, path, n=4, crop=360):
    """n crops spread over the sheet's busiest areas: plain resize (top) vs upscale (bottom)"""
    size = after.size[0]
    b = before.convert("RGB").resize((size, size), Image.LANCZOS)
    a = after.convert("RGB")
    g = np.array(b.convert("L").resize((size // crop, size // crop), Image.BOX)).astype(float)
    std = np.array(b.convert("L")).astype(float)
    cells = []
    for y in range(size // crop):
        for x in range(size // crop):
            c = std[y * crop:(y + 1) * crop, x * crop:(x + 1) * crop]
            if g[y, x] > 25:                                  # skip empty atlas background
                cells.append((c.std(), x, y))
    cells.sort(reverse=True)
    pick = cells[:n]
    sheet = Image.new("RGB", (crop * len(pick), crop * 2))
    for k, (_, x, y) in enumerate(pick):
        box = (x * crop, y * crop, (x + 1) * crop, (y + 1) * crop)
        sheet.paste(b.crop(box), (k * crop, 0)); sheet.paste(a.crop(box), (k * crop, crop))
    sheet.save(path)


def main():
    rel = sys.argv[1].replace("\\", "/")
    size, model = int(arg("--size", "2048")), arg("--model", "realesrgan-x4plus")
    before, after, hdr = upscale(rel, size, model)
    os.makedirs(STAGE, exist_ok=True)
    name = os.path.splitext(os.path.basename(rel))[0]
    staged = os.path.join(STAGE, name + ".texture")
    texio.save(staged, after, hdr)
    compare(before, after, os.path.join(STAGE, name + "_cmp.png"))
    print("staged", staged, "(top: plain resize, bottom: upscale in", name + "_cmp.png)")
    if "--apply" in sys.argv:
        src, bak = os.path.join(SD, rel), os.path.join(BAK, rel)
        if not os.path.exists(bak):
            os.makedirs(os.path.dirname(bak), exist_ok=True)
            shutil.copy2(src, bak)
        shutil.copy2(staged, src)
        print("installed", rel, "; original in", bak)


if __name__ == "__main__":
    main()
