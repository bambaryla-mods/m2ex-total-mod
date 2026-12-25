"""The large unit pictures (432x172) of the five Warcraft orders: three men of the unit, the best armour in front.
Run with the GUI Toolkit's python from _session_tools:  <toolkit>/runtime/python.exe wtw_orders/pictures.py [--only SLOT,..] [--install]"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "unit_cards"), str(HERE.parent)]
import numpy as np  # noqa: E402
from PIL import Image, ImageEnhance, ImageFilter  # noqa: E402
import build_cards as B  # noqa: E402
from export_posed import export_mount, export_posed  # noqa: E402
from unittransfer.mod import Mod  # noqa: E402
from orders_build import roster as RS  # noqa: E402

ORDERS = ["teutonic", "montesa", "tau", "eaglewatch", "lazarus"]
TMP, OUT = HERE / "_stage/pictures", HERE / "pictures"
POLE = {"halb", "royalguard"}
MISSILE, HORSE = {"bow", "gun", "xbow", "sxbow", "marines"}, {"lcav", "knights", "tyr"}


def figures(only):
    """[(unit, picture files)] + the render jobs"""
    mod, jobs, units = Mod(B.MOD), [], []
    for o in ORDERS:
        for sl in RS.pool_slots(RS.BY_ID[o]):
            if only and sl not in only:
                continue
            models = [m for _, m in RS.BY_ID[o]["slots"][sl]]
            gear = "missile" if sl in MISSILE else "melee"
            first = (B.MISSILE_ACTS, .5, 40) if sl in MISSILE else (["ready"], .3, -25)
            files = []
            for i, (acts, frac, yaw) in enumerate((first, (["stand_a_idle"], 0, -15), (["ready"], 0, 20))):
                m, k = models[max(0, len(models) - 1 - i)], str(TMP / f"{o}_{sl}_{i}")
                parts, extra, H = [], {}, 2.2
                if sl in HORSE:
                    yaw, H, frac = (35, 20, -30)[i], 3.2, 0
                    horse = "eorlingas horse" if sl == "lcav" else f"wo_{o}_horse"
                    h = export_mount(mod, m, horse, "commonwealth", ["stand_a_idle"], k + "h.glb", frac=0)
                    r = export_posed(mod, m, "commonwealth", ["stand_a_idle"], k + ".glb", mount="horse", gear=gear)
                    parts, extra = [{"glb": k + "h.glb", "action": h["action"], "frac": 0}], {"carry": h["carry"]}
                else:
                    r = export_posed(mod, m, "commonwealth", acts, k + ".glb", gear=gear)
                jobs.append({"out": k + ".png", "yaw": yaw, "res": [700, 700], "frame": {"mode": "bust", "H": 3.3 if sl in POLE else H, "above": 1.45 if sl in POLE else .95},
                             "parts": parts + [{"glb": k + ".glb", "action": r["action"], "frac": frac, "focus": True, **extra}]})
                files.append(k + ".png")
            units.append((f"Ord_{o}_{sl}", files))
    return units, jobs


def ground():
    """hills under a pale sky"""
    y = np.linspace(0, 1, 344)[:, None, None]
    a = np.repeat(np.array([126, 146, 172.]) * (1 - y) + np.array([204, 198, 184.]) * y, 864, 1)
    x = np.arange(864)
    for h, amp, c, f in ((150, 55, (128, 138, 150), .009), (205, 40, (104, 112, 92), .013), (262, 18, (86, 90, 58), .021)):
        r = h - amp * (np.abs(np.sin(x * f + h)) + .35 * np.abs(np.sin(x * f * 3.1 + h * 2)) + .15 * np.abs(np.sin(x * f * 7.3)))
        a[np.arange(344)[:, None] > r[None]] = c
    a += np.random.default_rng(1).normal(0, 3, (344, 864, 1))
    return Image.fromarray(a.clip(0, 255).astype("u1")).filter(ImageFilter.GaussianBlur(1.6))


def main():
    TMP.mkdir(parents=True, exist_ok=True), OUT.mkdir(exist_ok=True)
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    units, jobs = figures(only)
    (TMP / "jobs.json").write_text(json.dumps(jobs))
    r = subprocess.run([B.BLENDER, "-b", "-P", str(HERE.parent / "unit_cards/render_card.py"), "--", str(TMP / "jobs.json")],
                       capture_output=True, text=True)
    print(sum("CARD_OK" in l for l in r.stdout.splitlines()), "of", len(jobs), "renders")
    back = ground()
    for n, files in units:
        im = back.copy()
        for i, x, s in ((1, 40, .8), (2, 450, .8), (0, 190, 1)):
            f = Image.open(files[i]).convert("RGBA")
            w = int(490 * s)
            f = f.resize((w, w), Image.LANCZOS)
            if s < 1:
                d = ImageEnhance.Brightness(f).enhance(.8)
                d.putalpha(f.getchannel("A"))
                f = d
            im.paste(f, (x, 344 - int(w * (.70 if s == 1 else .76))), f)
        im.resize((432, 172), Image.LANCZOS).convert("RGBA").save(OUT / f"{n}_info.tga")
    cols = 5
    sheet = Image.new("RGB", (cols * 437, (len(units) + cols - 1) // cols * 178))
    for i, (n, _) in enumerate(units):
        sheet.paste(Image.open(OUT / f"{n}_info.tga").convert("RGB"), (i % cols * 437, i // cols * 178))
    sheet.save(TMP / "sheet.png")
    if "--install" in sys.argv:
        for p in OUT.glob("*_info.tga"):
            for d in ("commonwealth", "merc"):
                (B.MOD / "data/ui/unit_info" / d / p.name).write_bytes(p.read_bytes())


if __name__ == "__main__":
    main()
