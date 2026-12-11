"""Lazarite plate sheet upscale (2026-12-07, user: "let's try it" - AI upscaling the Lazarite textures).
SS_pplate_lazarus (1024; Knights ug1/ug2, spear, dism, twoh_1/2, halb - Lazarite-only) -> 2048 from a Real-ESRGAN
4x of the original (realesrgan-ncnn-vulkan -n realesrgan-x4plus -s 4, kept as _stage_lazarus/pplate_esrgan_x4.png).
The alpha channel is upscaled plainly (Lanczos); the magenta DXT specks (pink rivets on the green crosses) are
desaturated. Its normal map SS_pplate_normal is already 2048 (shared with noble_spearmen_ug1): left alone.
usage: python lazarus_pplate.py [--apply]"""
import os, sys, shutil
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "unit_models"))
import texio

SD = os.path.abspath(os.path.join(HERE, "..", "data"))
TEX = os.path.join(SD, "unit_models/_Units/SS_Templars/textures/SS_pplate_lazarus.texture")
BAK = os.path.join(SD, "_backup_lazarus_2026-12-07", "SS_pplate_lazarus.texture")
STAGE = os.path.join(HERE, "_stage_lazarus")
ESRGAN = os.path.join(STAGE, "pplate_esrgan_x4.png")
N = 2048


def build():
    img, hdr = texio.load(BAK if os.path.exists(BAK) else TEX)
    A = np.array(img).astype(float)
    rgb = np.array(Image.open(ESRGAN).convert("RGB").resize((N, N), Image.LANCZOS)).astype(float)
    alpha = np.array(Image.fromarray(A[..., 3].astype(np.uint8)).resize((N, N), Image.LANCZOS)).astype(float)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    magenta = (r - g > 25) & (b - g > 25)
    grey = rgb.mean(2)
    rgb[magenta] = grey[magenta, None]
    print("magenta specks greyed:", int(magenta.sum()))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), "RGBA"), hdr


if __name__ == "__main__":
    im, hdr = build()
    out = os.path.join(STAGE, "SS_pplate_lazarus.texture")
    texio.save(out, im, hdr)
    im.convert("RGB").save(os.path.join(STAGE, "pplate_lazarus_2048.png"))
    print("staged", out)
    if "--apply" in sys.argv:
        if not os.path.exists(BAK):
            shutil.copy2(TEX, BAK)
        shutil.copy2(out, TEX)
        print("installed; original in", BAK)
