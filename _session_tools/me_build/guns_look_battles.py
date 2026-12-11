"""ME plan 2, Task 6: look-check historical battles for the gun units (2026-11-25). Every installed gun unit (new and
re-modelled, me_build/guns_built.json) plus the re-crewed artillery (stage units.json "recrew"), grouped by owning
faction, two factions per battle, gunners first (the general never stands on a cannon crew), at armour 0.
Written like look_battles.py (AlpineRedux map, Massive head counts) as ME_Guns_<n>.
usage: python guns_look_battles.py [--dry]      remove: python guns_look_battles.py --remove"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look_battles as lb

BUILT = os.path.join(HERE, "guns_built.json")
UNITS = os.path.join(HERE, "guns_stage", "units.json")
MAX = 20


def by_faction():
    own = lb.ownership()
    blocks = lb._blocks()
    types = [t for ts in json.load(open(BUILT, encoding="utf-8")).values() for t in ts if t]
    types += [r["type"] for r in json.load(open(UNITS, encoding="utf-8"))["recrew"]]
    out = {}
    for t in dict.fromkeys(types):
        if t not in blocks:
            continue
        fac = own[t][0]
        out.setdefault(fac, []).append(t)
    for fac, ts in out.items():                         # gunners first, then crews and engines
        ts.sort(key=lambda t: (re.search(r"(?m)^category[ \t]+siege", blocks[t]) is not None, t))
    return out


# side-by-side checks (user round 2: 'still crunchy'): each gun unit next to the DaC unit its model came from
EXTRA = [("Crunch check A: Eldar riflemen and their source vs Ringlo Pikemen",
          ("eldar", ["Eldar Riflemen", "me_amanyar_pikes"]), ("gondor", ["me_ringlo_pikemen"])),
         ("Crunch check B: Thorn Guard (banner bearer) vs Dol Amroth riflemen",
          ("thorns", ["Thorn Guard"]), ("amroth", ["gun_amroth_rifle", "Amrothian Archers"]))]


def plan():
    F = by_faction()
    pages = []
    for fac, ts in sorted(F.items()):
        for i in range(0, len(ts), MAX):
            pages.append((fac, [(t, 0) for t in ts[i:i + MAX]]))
    out = []
    for n, k in enumerate(range(0, len(pages), 2), 1):
        a = pages[k]
        b = pages[k + 1] if k + 1 < len(pages) else None
        if b is None or b[0] == a[0]:                   # an odd last page fights a faction with no guns shown
            b = ("rhun" if a[0] != "rhun" else "gondor", [])
        sides = [a, b]
        out.append({"name": f"ME_Guns_{n}", "title": f"Gun check {n}: {a[0]} and {b[0]}", "sides": sides})
    for title, a, b in EXTRA:
        n = len(out) + 1
        out.append({"name": f"ME_Guns_{n}", "title": f"Gun check {n}: {title}",
                    "sides": [(a[0], [(t, 0) for t in a[1]]), (b[0], [(t, 0) for t in b[1]])]})
    return out


def apply(dry):
    B = plan()
    for bt in B:
        print(bt["name"], [(f, [t for t, _ in u]) for f, u in bt["sides"]])
    if dry:
        return
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    add = []
    for bt in B:
        if not bt["sides"][1][1]:                       # descr_battle needs units on both sides: a token unit
            bt["sides"][1] = (bt["sides"][1][0], lb.look_units(bt["sides"][1][0], 0)[:1] or [])
        d = os.path.join(lb.CUSTOM, bt["name"])
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(lb.BASE_MAP, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(lb.descr_battle(bt))
        key = bt["name"].upper()
        if "{" + key + "_TITLE}" not in t:
            add += ["{%s_TITLE}%s" % (key, bt["title"]),
                    "{%s_DESCR}Gun check for the Middle-earth gun units: %s." % (key, " vs ".join(f for f, _ in bt["sides"]))]
    if add:
        open(lb.TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n")
    if os.path.exists(lb.TXT + ".strings.bin"):
        os.remove(lb.TXT + ".strings.bin")
    print("written", len(B), "battles")


def remove():
    for d in os.listdir(lb.CUSTOM):
        if re.fullmatch(r"ME_Guns_\d+", d):
            shutil.rmtree(os.path.join(lb.CUSTOM, d), ignore_errors=True)
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{ME_GUNS_\d+_(TITLE|DESCR)\}[^\r\n]*\r?\n", "", t)
    open(lb.TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(lb.TXT + ".strings.bin"):
        os.remove(lb.TXT + ".strings.bin")
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
