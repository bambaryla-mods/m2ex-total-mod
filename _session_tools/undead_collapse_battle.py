"""Test battle for script/ss63/undead_collapse.nut (2026-12-14, the crash with routing Tomb Skeleton Horsemen):
historical battle UND_Collapse_01, a Commonwealth line against undead cavalry.
--apply installs it, --remove takes only its own folder and text keys away. The automated run also needs
script/dev/undead_collapse_hooks.nut copied to script/ss63/dev_hooks.nut (delete the copy after)."""
import os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "me_build"))
import look_battles as lb

NAME = "UND_Collapse_01"
MAP = os.path.join(HERE, "fixtures", "AlpineRedux")
SIDES = [("commonwealth", [("Polish Knights", 0)] + [("Lithuanian Light Spears", 0)] * 6),
         ("undead", [("Tomb Skeleton Horsemen", 0)] * 10 + [("risen_elf_riders", 0)] * 3 + [("Tomb Skeleton Warriors", 0)] * 4)]
AREAS = {0: ((-380, -430), (-191, -190), 90), 1: ((-60, -430), (130, -190), -90)}


def texts(add):
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{UND_COLLAPSE_01_(TITLE|DESCR)\}[^\r\n]*(\r?\n)?", "", t)
    if add:
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.rstrip("\r\n") + nl + "{UND_COLLAPSE_01_TITLE}Undead collapse test: skeleton cavalry" + nl + \
            "{UND_COLLAPSE_01_DESCR}Undead cavalry that routs must fall dead without crashing the game." + nl
    open(lb.TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(lb.TXT + ".strings.bin"):
        os.remove(lb.TXT + ".strings.bin")


d = os.path.join(lb.CUSTOM, NAME)
if "--apply" in sys.argv:
    os.makedirs(d, exist_ok=True)
    for f in ("map.wfc", "snapshot_battle.tga"):
        shutil.copy2(os.path.join(MAP, f), os.path.join(d, f))
    txt = lb.descr_battle({"name": NAME, "sides": SIDES}, AREAS, 48, 36)
    open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(txt)
    texts(True); print("installed", d)
elif "--remove" in sys.argv:
    shutil.rmtree(d, ignore_errors=True); texts(False); print("removed", NAME)
else:
    print(__doc__)
