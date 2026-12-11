"""Put the gunmen / mixes / faction artillery into the same sound lists as their templates.
usage: python sound_lists.py <SS6.3/data> [--apply]

M2TW keys battle sounds by unit type name lists (`unit a, b, c` in descr_sounds_weapons.txt, `type a, b` in
descr_sounds_units_fire.txt, ...). A unit on no list falls back to default (bow) sounds. For every list line that
contains the ANCHOR unit, the new units are appended (idempotent).
NOTE: the game reads the compiled data/sounds/events.dat, not these texts - rebuild it afterwards (see
rebuild_sound_events in the skill reference)."""
import sys, os, re, glob, shutil

GUNS_ANCHOR = "Handgunners"
GUNS = ["Gondor Arquebusiers", "Arnor Arquebusiers", "Dol Amroth Arquebusiers", "Rohan Bandolet Infantry",
        "Dale Bandolet Infantry", "Eriador Bandolet Infantry", "Uruk Arquebusiers", "Yrch Riflemen",
        "Goblin Bandolet Infantry", "Ondonti Bandolet Host", "Erynnor Riflemen", "Eldar Riflemen",
        "Lorien Bandolet Infantry", "Thorn Riflemen", "Angmarim Arquebusiers", "Adunaim Riflemen",
        "Elven Rifle Company", "Dunedain Arquebusier Company", "Northmen Bandolets"]
ARTILLERY = {  # template unit -> new units
    "Arnor Cannon": ["Mordor Cannon", "Isengard Cannon", "Adunaim Cannon", "Angmar Cannon"],
    "Arnor Serpentine": ["Eldar Serpentine", "Woodland Serpentine", "Lorien Serpentine", "Thorn Serpentine"],
    "Arnor Ribault": ["Rohirrim Ribault", "Dale Ribault", "Eriador Ribault"],
    "Arnor Rockets": ["Lorien Rocket Launcher", "Ondonti Rocket Launcher", "Goblin Rocket Launcher", "Thorn Rocket Launcher"],
    "Empire Mortar": ["Isengard Mortar", "Gondor Mortar", "Arnorian Mortar", "Dol Amroth Mortar", "Erebor Mortar",
                      "Ered Luin Mortar", "Khazad-dum Mortar"],
}


def main():
    DATA = sys.argv[1]; APPLY = "--apply" in sys.argv
    add = {GUNS_ANCHOR: GUNS, **ARTILLERY}
    files = sorted(glob.glob(os.path.join(DATA, "descr_sounds*.txt")) + glob.glob(os.path.join(DATA, "export_descr_sounds*.txt")))
    BK = os.path.join(DATA, "_backup_sound_lists_2026-11-09")
    total = 0
    for f in files:
        raw = open(f, "rb").read().decode("latin-1")
        lines = raw.split("\n"); n = 0
        for i, l in enumerate(lines):
            m = re.match(r"^(\s*(?:unit|type)\s+)(.*?)(\s*)(\r?)$", l)
            if not m:
                continue
            names = [x.strip() for x in m.group(2).split(",") if x.strip()]
            bare = {x.split(":")[0] for x in names}
            new = []
            for anchor, units in add.items():
                for a in [x for x in names if x.split(":")[0] == anchor]:
                    suffix = a[len(anchor):]                       # keep :pri / :sec qualifiers
                    new += [u + suffix for u in units if u not in bare and u + suffix not in new]
            if new:
                lines[i] = m.group(1) + ", ".join(names + new) + m.group(3) + m.group(4); n += len(new)
        if n:
            print(f"{os.path.basename(f)}: +{n}")
            total += n
            if APPLY:
                os.makedirs(BK, exist_ok=True)
                dst = os.path.join(BK, os.path.basename(f))
                if not os.path.exists(dst):
                    shutil.copy2(f, dst)
                open(f, "wb").write("\n".join(lines).encode("latin-1"))
    print("total entries added:", total, "" if APPLY else "[DRY RUN]")


if __name__ == "__main__":
    main()
