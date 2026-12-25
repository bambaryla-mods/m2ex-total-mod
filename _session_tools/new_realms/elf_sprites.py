"""The elves' distance pictures in their own coat: past 80 m all four coats fell back on one gold sprite sheet (seen in
SUD_Elves_01, 2026-12-18). Copies of the sheet, its brightness kept, tinted with the mean colour of the coat's armour.
usage: python -m new_realms.elf_sprites [--apply]      (re-runnable: always from the gold sheet)"""
import glob, io, os, re, shutil, sys
import numpy as np
from PIL import Image
from . import common as C
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
import texio
SPR = os.path.join(C.SD, "unit_sprites", "tw_testwup")
TEX = os.path.join(C.SD, "unit_models", "_Units", "tw_testwup", "aldmer", "textures")
DB = os.path.join(C.SD, "unit_models", "battle_models.modeldb")
KINDS, COATS = ("halberds", "archers", "cavalry", "swordsmen"), {"black": "ax", "red": "aw", "blue": "az", "green": "ab"}


def body(path):
    return np.asarray(Image.open(io.BytesIO(open(path, "rb").read()[48:])).convert("RGBA")).astype(np.float32)


def coat(c):
    """mean colour of the breast and back plates on the cloth sheet"""
    a = body(os.path.join(TEX, COATS[c] + "_tx.texture"))[..., :3]; n = a.shape[0] / 400
    a = a[int(50 * n):int(145 * n), int(105 * n):int(280 * n)].reshape(-1, 3)
    return a[a.sum(1) > 30].mean(0)


def main(argv):
    t = C.rd(DB); new = t; L = {c: coat(c) for c in COATS}; top = max(v.mean() for v in L.values())
    for c, v in L.items():
        print(c, v.round())
    for k in KINDS:
        for c in COATS:
            m = f"tw_aldmeri_{k}_{c}"; i = new.find(f"\n{len(m)} {m} ")
            if i < 0:
                continue
            j = min((x for x in (new.find(f"\n{len(n)} {n} ", i + 5) for n in (f"tw_aldmeri_{q}_{d}" for q in KINDS for d in COATS)) if x > 0), default=-1)
            e = re.search(r"\n\d+ \S+ ?\r?\n\d+(?:\.\d+)? \d+ ?\r?\n\d+ \S+\.mesh", new[i + 5:])
            j = i + 5 + e.start() if e else j
            old, spr = f"unit_sprites/tw_testwup/byzantium_aldmeri_{k}_sprite.spr", f"unit_sprites/tw_testwup/aldmeri_{k}_{c}_sprite.spr"
            new = new[:i] + new[i:j].replace(f"{len(old)} {old}", f"{len(spr)} {spr}") + new[j:]
            if "--apply" in argv:
                shutil.copy2(os.path.join(SPR, f"byzantium_aldmeri_{k}_sprite.spr"), os.path.join(C.SD, spr))
                for p in glob.glob(os.path.join(SPR, f"byzantium_aldmeri_{k}_sprite_*.texture")):
                    a = body(p); lum = a[..., :3].mean(-1, keepdims=True); on = a[..., 3] > 100
                    want = L[c] * (.55 + .45 * top / L[c].mean())                      # the dark coat stays dark, not a black shape
                    a[..., :3] = np.clip(lum / lum[on].mean() * want * .8, 0, 255)
                    texio.save(os.path.join(SPR, f"aldmeri_{k}_{c}_sprite_{p[-11:-8]}.texture"), Image.fromarray(a.astype(np.uint8), "RGBA"), open(p, "rb").read(48))
    print("changed sprite lines:", sum(a != b for a, b in zip(t.splitlines(), new.splitlines())), "| same length:", t.count("\n") == new.count("\n"))
    if "--apply" in argv and new != t:
        C.game_closed(); C.backup(DB); C.wr(DB, new)


if __name__ == "__main__":
    main(sys.argv[1:])
