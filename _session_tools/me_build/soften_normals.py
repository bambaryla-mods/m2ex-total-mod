"""Soften DaC's embossed normal maps (user look-check round 2, 2026-11-25: 'still crunchy'). DaC's normal maps carry
deep relief on faces, mail and helmets; under SS6.3's battle lighting it reads as speckle. Each listed normal map is
blended toward flat (0, 0, 1) by STRENGTH, lightly blurred and renormalised, then re-encoded (BC3, full mips).
TRIAL set first (the units the user flagged); if the user likes it, the rest of the DaC imports follow.
usage: python soften_normals.py [--dry] [--revert]      backup: data/_backup_me_normals_2026-11-25/"""
import os, sys, json, shutil
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "unit_models")]
import texio
from build_officer_flags_lib import save_tc

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
BACKUP = os.path.join(SD, "_backup_me_normals_2026-11-25")
MANIFEST = os.path.join(HERE, "soften_normals.json")
STRENGTH = 0.3          # 1 = unchanged, 0 = flat
BLUR = 1.0              # px Gaussian before renormalising
TRIAL = [  # the one outlier: Ringlo's face/helmet sheet, grain 33 vs 2-15 for every native and other DaC map measured
    "unit_models/_Units/me_dac/GAW/attachments/ringlovale_pike_atch_normal.texture",   # Ringlo Pikemen
    "unit_models/_Units/me_guns/gun_amroth_rifle_att_norm.texture",                   # Dol Amroth riflemen (its copy)
]


def soften(img, strength=STRENGTH, blur=BLUR):
    """RGBA normal map -> softened RGBA (alpha kept). Pixels that are not normals (black gaps) stay as they are."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    n = a[..., :3] / 127.5 - 1.0
    valid = a[..., :3].sum(-1) > 30
    flat = np.array([0.0, 0.0, 1.0], np.float32)
    m = flat + (n - flat) * strength
    if blur:
        rgb = Image.fromarray(np.clip((m + 1) * 127.5, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(blur))
        m = np.asarray(rgb).astype(np.float32) / 127.5 - 1.0
    m /= np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-6)
    out = a.copy()
    out[..., :3] = np.where(valid[..., None], np.clip((m + 1) * 127.5, 0, 255), a[..., :3])
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def grain(img):
    """mean |normal - normal blurred 1.5 px| over painted texels (R, G): the fine emboss noise that reads as crunch."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    b = np.asarray(img.convert("RGB").filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)
    v = a.sum(-1) > 30
    return float(np.abs(a - b)[..., :2].mean(-1)[v].mean())


def relief(img):
    """mean angle (deg) of the painted normals from flat: the 'crunch' measure the test uses."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    valid = a.sum(-1) > 30
    n = a / 127.5 - 1.0
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    return float(np.degrees(np.arccos(np.clip(n[..., 2], -1, 1)))[valid].mean())


def apply(paths, dry):
    done = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else []
    for rel in paths:
        if rel in done:
            print("already softened:", rel)
            continue
        p = os.path.join(SD, *rel.split("/"))
        img, hdr = texio.load(p)
        new = soften(img)
        print(f"{rel}: relief {relief(img):.1f} -> {relief(new):.1f} deg", "(dry)" if dry else "")
        if dry:
            continue
        bk = os.path.join(BACKUP, *rel.split("/"))
        if not os.path.exists(bk):
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            shutil.copy2(p, bk)
        save_tc(p, new, hdr)
        done.append(rel)
        json.dump(done, open(MANIFEST, "w"), indent=1)


def revert():
    for rel in json.load(open(MANIFEST)):
        bk = os.path.join(BACKUP, *rel.split("/"))
        if os.path.exists(bk):
            shutil.copy2(bk, os.path.join(SD, *rel.split("/")))
    os.remove(MANIFEST)
    print("reverted")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply(TRIAL, "--dry" in sys.argv)
