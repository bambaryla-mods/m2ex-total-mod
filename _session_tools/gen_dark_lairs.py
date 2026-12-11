"""Dark lairs (2026-11-19): one EDB chain `dark_lair` with three levels the scripts plant in razed ruins.

    beast_lair   (forest / beastmen)   ossuary (undead)   hell_portal (hell)

Nobody can build them (the guard needs an event counter nothing sets); ss63/lairs.nut creates them with
Settlement.createBuilding when an evil faction razes or holds a ruin. They recruit that faction's units (base units at
once, the rest behind the same ESC_* escalation counters as its barracks). The harm they do to a living holder is
scripted (lairs.nut), so the text here only describes it.

Writes, idempotently (a marked block is replaced on re-run):
  data/export_descr_buildings.txt      the chain, appended at the end between ;### DARK LAIRS markers
  data/text/export_buildings.txt       names/descriptions (UTF-16 LE, CRLF)
  data/ui/<culture>/buildings/...      card, constructed and construction images, tinted from existing pictures
Backups: data/_backup_dark_lairs_2026-11-19/ (made once).

    python gen_dark_lairs.py            dry run (prints what it would do)
    python gen_dark_lairs.py --apply
"""
import os
import re
import shutil
import sys

from PIL import Image, ImageEnhance, ImageOps

MOD = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(MOD, "data")
EDB = os.path.join(DATA, "export_descr_buildings.txt")
TXT = os.path.join(DATA, "text", "export_buildings.txt")
BACKUP = os.path.join(DATA, "_backup_dark_lairs_2026-11-19")
CULTURES = ["eastern_european", "northern_european", "southern_european", "middle_eastern", "greek"]
START = ";######################## DARK LAIRS (gen_dark_lairs.py) ########################"
END = ";######################## END DARK LAIRS ########################"

# (unit, initial, per turn, max, escalation counter or None)
LEVELS = [
    {
        "level": "beast_lair", "faction": "forest", "name": "Beast Lair", "src": "tengir_sanctuary",
        "tint": (60, 90, 30), "dark": 0.55,
        "desc": "A herdstone raised in the rubble, hung with bones and trophies of the living. The beastmen gather here to "
                "breed and to feast, and the herds go out from it to raid. To anyone but the beastmen it is a curse: the "
                "town will not settle, the people of the land around live in dread, and the herds keep coming back for "
                "it. Tear it down.",
        "short": "Beastmen recruit here. Held by anyone else: unrest, dread around, raids. Tear it down.",
        "pools": [
            ("Ungor Spearmen", 1, 0.34, 3, None),
            ("Centigors", 1, 0.25, 2, None),
            ("Ungor Herd", 0, 0.25, 2, "ESC_ANGMAR"),
            ("Gor Herd", 0, 0.25, 2, "ESC_ANGMAR"),
            ("Gor Shieldbearers", 0, 0.2, 2, "ESC_ANGMAR"),
            ("Bestigor Herd", 0, 0.15, 1, "ESC_MORDOR"),
            ("Minotaurs", 0, 0.1, 1, "ESC_MORDOR"),
        ],
    },
    {
        "level": "ossuary", "faction": "undead", "name": "Ossuary", "src": "giltine_sanctuary",
        "tint": (70, 80, 95), "dark": 0.6,
        "desc": "The bones of the town's own dead, stacked into a charnel house by those who would not let them rest. "
                "The dead rise from it to march. To the living it is a curse: the town will not settle, the people of "
                "the land around live in dread, and the dead keep climbing out of it. Tear it down.",
        "short": "The undead raise their host here. Held by the living: unrest, dread around, the dead rise. Tear it down.",
        "pools": [
            ("Undead Skeleton Spearmen", 1, 0.34, 3, None),
            ("Tomb Skeleton Spearmen", 1, 0.34, 3, None),
            ("Tomb Skeleton Archers", 1, 0.25, 2, None),
            ("Grave guard", 0, 0.2, 2, None),
            ("Undead Zombies", 0, 0.34, 3, "ESC_ANGMAR"),
            ("Undead Skeleton Warriors", 0, 0.25, 2, "ESC_ANGMAR"),
            ("Undead Black Knights", 0, 0.15, 1, "ESC_ANGMAR"),
            ("Undead Crypt Ghouls", 0, 0.2, 2, "ESC_MORDOR"),
            ("Tomb Mummies", 0, 0.1, 1, "ESC_MORDOR"),
        ],
    },
    {
        "level": "hell_portal", "faction": "hell", "name": "Hell Portal", "src": "tengir_temple",
        "tint": (150, 25, 10), "dark": 0.5,
        "desc": "A wound torn in the world where the town's temple stood. Through it the Hell Host comes and goes. To "
                "anyone but the Host it is a curse: the town will not settle, the people of the land around live in "
                "dread, and daemons keep stepping through. Tear it down.",
        "short": "The Hell Host musters here. Held by anyone else: unrest, dread around, daemons. Tear it down.",
        "pools": [
            ("Hell Marauders", 1, 0.34, 3, None),
            ("Hell Marauder Horsemen", 1, 0.25, 2, None),
            ("Hell Nurglings", 0, 0.25, 2, "ESC_ANGMAR"),
            ("Hell Axe Marauders", 0, 0.25, 2, "ESC_ANGMAR"),
            ("Hell Bloodletters", 0, 0.2, 2, "ESC_LEVIES"),
            ("Hell Plaguebearers", 0, 0.2, 2, "ESC_LEVIES"),
            ("Hell Daemonettes", 0, 0.15, 1, "ESC_LEVIES"),
        ],
    },
]


def edb_block():
    out = [START, "", "building dark_lair", "{", "  levels " + " ".join(l["level"] for l in LEVELS), "  {"]
    for l in LEVELS:
        out.append(f"    {l['level']} requires event_counter ss63_lair_never 1")
        out += ["    {", "      capability", "      {"]
        for unit, ini, gain, mx, esc in l["pools"]:
            cond = f"factions {{ {l['faction']}, }}" + (f" and event_counter {esc} 1" if esc else "")
            out.append(f'        recruit_pool "{unit}"  {ini}   {gain}   {mx}  0  requires {cond}')
        out.append(f"        free_upkeep bonus 2 requires factions {{ {l['faction']}, }}")
        out += ["      }", "      material wooden", "      construction  1", "      cost  100",
                "      settlement_min village", "      upgrades", "      {", "      }", "    }"]
    out += ["  }", "  plugins", "  {", "  }", "}", "", END, ""]
    return "\n".join(out)


def text_lines():
    lines = ["{dark_lair_name}Dark Lairs"]
    for l in LEVELS:
        k = l["level"]
        lines += [f"{{{k}}}{l['name']}", f"{{{k}_desc}}{l['desc']}", f"{{{k}_desc_short}}{l['short']}"]
        for c in CULTURES:
            lines += [f"{{{k}_{c}}}{l['name']}", f"{{{k}_{c}_desc}}{l['desc']}", f"{{{k}_{c}_desc_short}}{l['short']}"]
    return lines


def tinted(path, tint, dark):
    im = Image.open(path).convert("RGBA")
    alpha = im.getchannel("A")
    rgb = im.convert("RGB")
    grey = ImageOps.grayscale(rgb)
    col = ImageOps.colorize(grey, black=(0, 0, 0), white=tuple(min(255, int(c * 2.2)) for c in tint), mid=tint)
    mixed = Image.blend(rgb, col, 0.7)
    mixed = ImageEnhance.Brightness(mixed).enhance(dark + 0.25)
    mixed = ImageEnhance.Contrast(mixed).enhance(1.25)
    out = mixed.convert("RGBA")
    out.putalpha(alpha)
    return out


def images(apply):
    src_dir = os.path.join(DATA, "ui", "eastern_european", "buildings")
    n = 0
    for l in LEVELS:
        for kind, sub, suffix in [("card", "", ""), ("constructed", "", "_constructed"), ("construction", "construction", "")]:
            src = os.path.join(src_dir, sub, f"#eastern_european_{l['src']}{suffix}.tga")
            if not os.path.exists(src):
                sys.exit(f"missing source image {src}")
            im = tinted(src, l["tint"], l["dark"])
            for c in CULTURES:
                d = os.path.join(DATA, "ui", c, "buildings", sub)
                dst = os.path.join(d, f"#{c}_{l['level']}{suffix}.tga")
                n += 1
                if apply:
                    os.makedirs(d, exist_ok=True)
                    im.save(dst)
    print(f"images: {n} files" + ("" if apply else " (dry run)"))


def main():
    apply = "--apply" in sys.argv
    edb = open(EDB, encoding="latin-1", newline="").read()
    edb = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", edb, flags=re.S).rstrip() + "\n\n"
    new_edb = edb + edb_block()
    raw = open(TXT, "rb").read()
    txt = raw.decode("utf-16")
    keep = [ln for ln in txt.split("\r\n") if not re.match(r"\{(dark_lair_name|beast_lair|ossuary|hell_portal)[}_]", ln)]
    while keep and keep[-1] == "":
        keep.pop()
    new_txt = "\r\n".join(keep + text_lines()) + "\r\n"
    print(edb_block()[:1200])
    print(f"text: {len(text_lines())} lines")
    images(apply)
    if not apply:
        print("dry run: pass --apply")
        return
    if not os.path.isdir(BACKUP):
        os.makedirs(BACKUP)
        shutil.copy2(EDB, BACKUP)
        shutil.copy2(TXT, BACKUP)
    open(EDB, "w", encoding="latin-1", newline="\n").write(new_edb)
    open(TXT, "wb").write(new_txt.encode("utf-16"))   # python's utf-16 writes the LE BOM on Windows
    print("applied")


main()
