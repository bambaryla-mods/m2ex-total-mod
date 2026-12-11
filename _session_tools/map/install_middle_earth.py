"""ME plan 4, Task 1: install the staged Middle-earth world (build_middle_earth.py -> me_stage) into the live mod.
Every file the stage holds under me_stage/data/ is copied over the same path under data/; each live file is backed up
once into data/_backup_me_map_2026-11-24/ (same relative path). map.rwm is deleted (the game rebuilds it); the names
file's .strings.bin cache is deleted.
usage: python install_middle_earth.py [--dry]
       python install_middle_earth.py --revert     only valid before shift_scripts.py runs (state.json says so)"""
import os, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
STAGE = os.path.join(HERE, "me_stage", "data")
BACKUP = os.path.join(SD, "_backup_me_map_2026-11-24")
STATE = os.path.join(BACKUP, "state.json")


def _files():
    out = []
    for root, _, names in os.walk(STAGE):
        for n in names:
            src = os.path.join(root, n)
            out.append((src, os.path.join(SD, os.path.relpath(src, STAGE))))
    return sorted(out)


FILES = _files()


def _state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def apply(dry):
    print(f"{len(FILES)} files", "(dry)" if dry else "")
    for src, dst in FILES:
        print("  ", os.path.relpath(dst, SD), "(new)" if not os.path.exists(dst) else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    st = _state()
    for src, dst in FILES:
        bk = os.path.join(BACKUP, os.path.relpath(dst, SD))
        if os.path.exists(dst) and not os.path.exists(bk):
            os.makedirs(os.path.dirname(bk), exist_ok=True)
            shutil.copy2(dst, bk)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    for p in (os.path.join(SD, "world", "maps", "base", "map.rwm"),
              os.path.join(SD, "text", "imperial_campaign_regions_and_settlement_names.txt.strings.bin")):
        if os.path.exists(p):
            os.remove(p)
    st["installed"] = True
    json.dump(st, open(STATE, "w"), indent=1)
    print("installed")


def revert():
    st = _state()
    if st.get("scripts_shifted"):
        raise SystemExit("scripts were shifted after the install: a whole-file revert would undo later work")
    for src, dst in FILES:
        bk = os.path.join(BACKUP, os.path.relpath(dst, SD))
        if os.path.exists(bk):
            shutil.copy2(bk, dst)
    rwm = os.path.join(SD, "world", "maps", "base", "map.rwm")
    if os.path.exists(rwm):
        os.remove(rwm)
    st["installed"] = False
    json.dump(st, open(STATE, "w"), indent=1)
    print("reverted")


if __name__ == "__main__":
    revert() if "--revert" in sys.argv else apply("--dry" in sys.argv)
