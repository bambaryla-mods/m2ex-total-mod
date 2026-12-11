"""RETIRED 2026-11-30: replaced by unit_models/card_weapon_icons.py (background colour + weapon badge in one pass,
from kept clean originals). Do not run: kept for history and its 2026-11-16 backup.

School-coloured backgrounds on Commonwealth unit cards (user's scheme, 2026-11-16).
usage: python card_backgrounds.py [--apply]       (dry run by default; backup data/_backup_card_bg_2026-11-16)

The card the game shows is ui/units/mercs/#<dict>.tga for mercenary_unit units, else ui/units/commonwealth/.
The tint is a flat colour at alpha 100 under the card (card composited over it), like the user's own cards.
Colours: Polonus blue, Britonus green, Romanus red, Burgher black, mixed (native lore regiments + the Native
artillery set) orange, European (european group, Renaissance school and its nations) grey.
Which colour: recruit_groups.nut (gen_recruit_filter.py). A unit offered by exactly one school group takes that
school; a unit only in native lore groups is mixed; only european/renaissance groups -> European. Units in several
kinds of group, and cards that already have a background (opaque-ish corner), are left alone."""
import os, re, sys, shutil
from PIL import Image

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(MOD, "data")
BK = os.path.join(DATA, "_backup_card_bg_2026-11-16")
ALPHA = 100
COL = {"polonus": (0, 19, 127), "british": (0, 127, 14), "romanus": (127, 0, 0), "burgher": (0, 0, 0),
       "mixed": (127, 51, 0), "european": (110, 110, 110)}
SCHOOL = {"polonus", "british", "romanus", "burgher"}
LORE = {"dunedain", "dwarves", "elves", "northmen", "native"}
EURO = {"european", "renaissance"}

groups = {}
for m in re.finditer(r'^\s*\["(.+?)"\] = \[([^\]]*)\]', open(os.path.join(MOD, "script", "ss63", "recruit_groups.nut"),
                                                           encoding="utf-8").read(), re.M):
    groups[m.group(1).replace('\\"', '"')] = set(re.findall(r'"(\w+)"', m.group(2)))

edu = open(os.path.join(DATA, "export_descr_unit.txt"), encoding="latin-1").read()
info = {}
for b in re.split(r"\n(?=type\s)", edu):
    m = re.match(r"type\s+(.+?)\s*$", b.split("\n")[0])
    if m:
        d = re.search(r"^dictionary\s+(\S+)", b, re.M)
        info[m.group(1)] = (d.group(1).rstrip(";") if d else None, bool(re.search(r"^attributes.*\bmercenary_unit\b", b, re.M)))


# per-unit colour overrides (unit -> colour key); the professional Polonus units stay Burgher (user, 2026-11-16)
OVERRIDE = {}


def colour_of(gs):
    gs = {g if not g.startswith("ren_") else "renaissance" for g in gs} - {"other"}
    if not gs:
        return None
    if gs <= LORE:
        return "mixed"
    if gs <= EURO:
        return "european"
    sch = gs & SCHOOL
    if len(sch) == 1 and gs <= SCHOOL:
        return next(iter(sch))
    return None


def has_bg(im):
    w, h = im.size
    return all(im.getpixel(p)[3] > 40 for p in [(0, 0), (w - 1, 0)])   # top corners: the figure often reaches the bottom ones


apply = "--apply" in sys.argv
done, skipped, missing = {}, [], []
for unit, gs in sorted(groups.items()):
    c = OVERRIDE.get(unit) or colour_of(gs)
    if c is None or unit not in info or not info[unit][0]:
        continue
    dic, merc = info[unit]
    folder = os.path.join(DATA, "ui", "units", "mercs" if merc else "commonwealth")
    path = os.path.join(folder, "#" + dic + ".tga")
    if not os.path.exists(path):
        missing.append(unit); continue
    im = Image.open(path).convert("RGBA")
    if has_bg(im):
        skipped.append(unit); continue
    done.setdefault(c, []).append(unit)
    if apply:
        rel = os.path.relpath(path, DATA)
        b = os.path.join(BK, rel)
        if not os.path.exists(b):
            os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(path, b)
        bg = Image.new("RGBA", im.size, COL[c] + (ALPHA,))
        Image.alpha_composite(bg, im).save(path)
# the school artillery sets (cw_artillery_sets.py): cards were copied from the old guns' (already tinted) merc cards,
# so they are rebuilt from the untinted commonwealth copy of their own or their template's card
import json
ART_SCHOOL = {"Polonus": "polonus", "Britonus": "british", "Romanus": "romanus", "Army": "burgher",
              "Renaissance": "european", "Native": "mixed"}
TEMPLATE_DICT = {"Cannon": "Arnor_Cannon", "Cannons": "Arnor_Cannon", "Serpentine": "Arnor_Serpentine",
                 "Serpentines": "Arnor_Serpentine", "Ribault": "Arnor_Ribault", "Ribaults": "Arnor_Ribault",
                 "Launcher": "Arnor_Rockets", "Launchers": "Arnor_Rockets", "Mortar": "Empire_Mortar",
                 "Mortars": "Empire_Mortar"}
art = json.load(open(os.path.join(DATA, "_backup_cw_artillery_2026-11-16", "new_units.json"))) + ["Arnor Cannon"]
for unit in art:
    c = "burgher" if unit == "Arnor Cannon" else ART_SCHOOL[unit.split()[0]]
    dic = info[unit][0]
    tdic = "Arnor_Cannon" if unit == "Arnor Cannon" else TEMPLATE_DICT[unit.split()[-1]]
    src = os.path.join(DATA, "ui", "units", "commonwealth", "#" + tdic + ".tga")
    dst = os.path.join(DATA, "ui", "units", "mercs", "#" + dic + ".tga")
    for k in list(done):
        if unit in done[k]:
            done[k].remove(unit)
    done.setdefault(c, []).append(unit)
    if apply:
        b = os.path.join(BK, os.path.relpath(dst, DATA))
        if not os.path.exists(b):
            os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(dst, b)
        im = Image.open(src).convert("RGBA")
        Image.alpha_composite(Image.new("RGBA", im.size, COL[c] + (ALPHA,)), im).save(dst)
for c, us in done.items():
    print(f"{c:9s} {len(us):3d}: {', '.join(us)}")
print(f"already coloured, left alone: {len(skipped)}; no card file: {len(missing)} {missing[:10]}")
print("applied" if apply else "dry run; --apply to write")
