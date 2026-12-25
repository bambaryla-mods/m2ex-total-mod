"""python -m outposts [--apply | --remove]   (from _session_tools; the game must be closed). Re-run --apply LAST after any tool
that rewrites the building file: it takes its own lines out first and puts them in again."""
import json, os, shutil, sys
from . import art, edb
from new_realms.common import game_closed

BACKUP = os.path.join(edb.SS, "data", "_backup_outposts_2026-12-18")


def write(text):
    with open(edb.EDB + ".tmp", "w", encoding="latin-1", newline="") as f:
        f.write(text)
    os.replace(edb.EDB + ".tmp", edb.EDB)


def main(flags):
    assert set(flags) <= {"--apply", "--remove"} and len(flags) < 2, __doc__
    text = edb.read()
    src = edb.remove_if_present(text)
    new, man = edb.build(src)
    print(f"{len(man['swaps'])} lines changed, {len(man['taken'])} artillery lines moved, {new.count(chr(10) + 'building ')} chains, "
          f"{len(art.pictures())} pictures; {'installed' if text != src else 'not installed'}")
    if not flags:
        return
    game_closed()
    os.makedirs(BACKUP, exist_ok=True)
    for p in (edb.EDB, art.TXT):
        if not os.path.exists(os.path.join(BACKUP, os.path.basename(p))):
            shutil.copy2(p, BACKUP)
    if flags == ["--remove"]:
        write(src)
        art.uninstall()
    else:
        with open(edb.MANIFEST, "w", encoding="utf-8") as f:     # first: the file is only readable back with it
            json.dump(man, f, indent=0)
        write(new)
        art.install()
    print("done:", flags[0])


if __name__ == "__main__":
    main(sys.argv[1:])
