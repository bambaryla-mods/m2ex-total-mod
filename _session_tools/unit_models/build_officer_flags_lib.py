"""Helpers shared by the flag builders (copies of build_officer_flags.py's, which runs as a script on import)."""
import os, subprocess, tempfile, math
import numpy as np
from PIL import Image

TEXCONV = os.environ.get("TEXCONV", "texconv.exe")  # DirectXTex texconv: set TEXCONV to its full path, or put it on PATH


def save_tc(dst, img, hdr):
    """BC3 via texconv (Pillow's DXT5 encoder posterizes); .texture = 48-byte header + DDS.
    -sepalpha: else the small copies go black where alpha is 0, which is most of a relief map (2026-12-23)"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, "t.png"); img.save(src)
        subprocess.run([TEXCONV, "-nologo", "-y", "-f", "BC3_UNORM", "-m", "0", "-sepalpha", "-o", td, src], check=True,
                       stdout=subprocess.DEVNULL)
        dds = open(os.path.join(td, "t.dds"), "rb").read()
    open(dst, "wb").write(hdr + dds)


def rs(im, size):
    """resize without Pillow's premultiplied RGBA path (it turns alpha-0 texels black)"""
    if im.mode != "RGBA":
        return im.resize(size, Image.LANCZOS)
    return Image.merge("RGBA", [c.resize(size, Image.LANCZOS) for c in im.split()])


def shade(im):
    W, H = im.size
    xs = np.arange(W) / W
    f = 0.5 * np.sin(xs * 2 * math.pi * 2.3 + 0.7) + 0.3 * np.sin(xs * 2 * math.pi * 5.1 + 2.0)
    v = 0.96 + 0.03 * f[None, :] - 0.03 * (np.arange(H)[:, None] / H)
    a = np.asarray(im.convert("RGB")).astype(np.float32) * v[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    out.putalpha(im.convert("RGBA").split()[3])
    return out
