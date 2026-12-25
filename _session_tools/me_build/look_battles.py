"""Look-check historical battles for the Middle-earth imports (2026-11-24): 8 battles, 2 factions x up to 20 units, on
the AlpineRedux map (copied: map.wfc + snapshot). Arnor's armies pair every original with its DaC clone.
usage: python look_battles.py [--dry]      writes data/world/maps/battle/custom/ME_Look_<n>/ + titles in battle_descriptions.txt
Remove with: python look_battles.py --remove"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
CUSTOM = os.path.join(SD, "world", "maps", "battle", "custom")
BASE_MAP = os.path.join(CUSTOM, "AlpineRedux")
TXT = os.path.join(SD, "text", "battle_descriptions.txt")
PLAN = os.path.join(HERE, "roster_plan.json")
rd = lambda p: open(p, encoding="latin-1", newline="").read()
PAIRS = [("gondor", 0, "arnor", 0), ("gondor", 1, "arnor", 0), ("eriador", 0, "thorns", 0), ("lindon", 0, "noldor", 0),
         ("scros", 0, "duergar", 0), ("dunland", 0, "variags", 0), ("anduin", 0, "rhudaur", 0), ("ondonti", 0, "uruks", 0),
         # 2026-11-24 (user: 'i dont see a historical battle for yrch or dale'): every other faction with changed units
         ("rohan", 0, "dale", 0), ("rohan", 1, "amroth", 0), ("adunaim", 0, "harad", 0), ("adunaim", 1, "harad", 1),
         ("rhun", 0, "eldar", 0), ("rhun", 1, "galadhrim", 0), ("silvan", 0, "norgebor", 0), ("alpenluin", 0, "laconum", 0),
         ("yrch", 0, "goblins", 0)]
TITLES = ["Gondor and Arnor I", "Gondor and Arnor II", "Eriador and Thorns", "Lindon and the Noldor",
          "Scros and Duergar", "Dunland and the Variags", "Anduin Vale and Rhudaur", "Ondonti and Uruks",
          "Rohan and Dale", "Rohan II and Dol Amroth", "Adunaim and Harad", "Adunaim II and Harad II", "Rhun and the Eldar",
          "Rhun II and the Galadhrim", "Silvan and Norgebor", "Alpenluin and Lacon-Um", "Yrch and Goblins"]
# a battle file's 'soldiers' is an absolute head count (the unit-size option does not scale it): write the user's
# Massive size (descr_unit_sizes.txt 4.0, engine cap 600) so the look battles match campaign / custom battles
UNIT_SCALE = 4.0
AREAS = {0: ((-380, -236), (-191, -114), 90), 1: ((-60, -236), (130, -114), -90)}   # (min, max, facing)


def _blocks():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", rd(os.path.join(SD, "export_descr_unit.txt"))):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b
    return out


def ownership():
    return {t: [x.strip() for x in (re.search(r"(?m)^ownership[ \t]+([^;\r\n]*)", b) or [0, ""])[1].split(",") if x.strip()]
            for t, b in _blocks().items()}


def _men(b):
    # "soldier model, men, ..." or M2EX's mixed-model "soldiers men, extras, mass" (was read as 40, 2026-12-09)
    m = re.search(r"(?m)^soldiers?[ \t]+(?:[A-Za-z_][^,]*,\s*)?(\d+)", b)
    return int(m.group(1)) if m else 40


def look_units(fac, page):
    """[(type, armour level)] worth looking at for a faction, 20 per page. Arnor = the remaining original + clone pairs,
    then every unit of the user's look-check decisions once per armour-upgrade look (arnor_lookcheck.UPGRADE); others =
    re-modelled units first, then the new me_ units, at armour 0."""
    P = json.load(open(PLAN, encoding="utf-8"))
    own = ownership()
    f = P["factions"].get(fac, {"replace": [], "clone_ss": [], "new": []})
    if fac == "arnor":
        import arnor_lookcheck as al
        blocks = _blocks()
        pairs = [r["ss_type"] for r in f["replace"] + f["clone_ss"]]
        seq = [(x, 0) for t in pairs if t not in al.UPGRADE and fac in own.get(t, []) and fac in own.get(f"{t} me", [])
               for x in (t, f"{t} me")]
        for t in al.UPGRADE:
            if fac in own.get(t, []):
                lv = re.search(r"(?m)^armour_ug_levels[ \t]+([^;\r\n]*)", blocks[t])
                seq += [(t, int(x)) for x in (lv.group(1).split(",") if lv else ["0"]) if x.strip()]
    else:
        changed = [r["ss_type"] for r in f["replace"] if r["ss_type"] in own and fac in own[r["ss_type"]]]
        new = sorted(t for t, o in own.items() if t.startswith("me_") and o[:1] == [fac])
        seq = [(x, 0) for x in changed + new]
    blocks = _blocks()                                   # ships cannot fight on a battle map (fatal assert)
    seq = [(t, a) for t, a in seq if not re.search(r"(?m)^category[ \t]+ship", blocks[t])]
    return seq[page * 20:(page + 1) * 20]


def _name(fac):
    t = rd(os.path.join(SD, "descr_names.txt"))
    blk = re.split(r"(?m)^(?=faction:\s*\S+)", t)
    b = next(p for p in blk if re.match(rf"faction:\s*{fac}\s*$", p.split("\n")[0].strip()))
    words = [l.strip() for l in b.split("\n")[1:] if l.strip() and not l.strip().startswith(";")]
    first = next(w for w in words if w not in ("characters", "surnames", "women"))
    sur = words[words.index("surnames") + 1] if "surnames" in words and words.index("surnames") + 1 < len(words) else "the_Bold"
    return f"{first} {sur}"


def plan():
    out = []
    for i, ((a, pa, b, pb), title) in enumerate(zip(PAIRS, TITLES), 1):
        out.append({"name": f"ME_Look_{i}", "title": f"Look check {i}: {title}",
                    "sides": [(a, look_units(a, pa)), (b, look_units(b, pb))]})
    return out


def battle_tile():
    """(x, y) every look battle is fought on: the Lombardy custom battle location (map/custom_locations.py keeps it on land)"""
    t = rd(os.path.join(SD, "custom_locations.txt"))
    return tuple(map(int, re.search(r"custom_location\s+Lombardy\s*\{\s*location\s+(\d+)\s+(\d+)", t).groups()))


def descr_battle(bt, areas=None, step=24, width=20):
    """step = metres between the rows of units, width = front of each unit"""
    areas = areas or AREAS
    blocks = _blocks()
    facs = [f for f, _u in bt["sides"]]
    k = len(facs) - 1                                   # the last side defends, every side before it attacks in one alliance
    play = facs if k == 1 else facs[:1]                 # with allies only the first side is playable, as in the base game's Pavia
    L = ["; ME look-check battle (generated by _session_tools/me_build/look_battles.py)", "",
         f"battle\t\t{bt['name']}", "playable", *(f"\t{f}" for f in play), "end", "nonplayable", *(f"\t{f}" for f in facs if f not in play), "end", "", "",
         "start_date\t1200 summer", "end_date\t1200 summer", "", "", "; >>>> start of factions section <<<<", ""]
    for fac, units in bt["sides"]:
        L += [f"faction\t{fac}", f"character\t{_name(fac)}, general, male, age 30, x {battle_tile()[0]}, y {battle_tile()[1]}", "army"]
        L += [f"unit\t\t{t}\t\t\t\tsoldiers {min(600, round(_men(blocks[t]) * UNIT_SCALE))} exp 0 armour {ar} weapon_lvl 0"
              for t, ar in units]
        L.append("")
    L += ["; >>>> start of battle section <<<<", "", "battle\t%d, %d" % battle_tile(), "battle_time\t12.00\t0.00", "weather\tclear", "",
          f"home_faction\t{facs[0]}", f"alliance\t{', '.join(facs[:k])}, attacking", f"alliance\t{facs[k]}, defending", ""]
    for side, (fac, units) in enumerate(bt["sides"]):
        (x0, y0), (x1, y1), face = areas[side]
        L += [f"army\t{fac}, 0, no_withdraw, supporting_armies 0", ""]
        L += [f"deployment_area_point\t{x:.3f}, {y:.3f}" for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0))]
        L.append("")
        for i in range(len(units)):
            col, row = divmod(i, 5)
            x = (x1 - 25 - col * 40) if face == 90 else (x0 + 25 + col * 40)
            y = y0 + 15 + row * step
            L.append(f"unit\t\t\t{i}, {x:.3f}, {y:.3f}, {face}, formation_type square, formation_width {width:.3f}")
        L += ["", ""]
    L += ["objectives", "alliance 0", "condition destroy_or_rout_enemy", "", "alliance 1", "condition destroy_or_rout_enemy", ""]
    return "\r\n".join(L)


def apply(dry):
    B = plan()
    for bt in B:
        print(bt["name"], [(f, len(u)) for f, u in bt["sides"]])
    if dry:
        return
    t = open(TXT, encoding="utf-16", newline="").read()
    add = []
    for bt in B:
        d = os.path.join(CUSTOM, bt["name"])
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(BASE_MAP, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(descr_battle(bt))
        key = bt["name"].upper()
        if "{" + key + "_TITLE}" not in t:
            add += ["{%s_TITLE}%s" % (key, bt["title"]),
                    "{%s_DESCR}Look check for the Middle-earth imports: %s." % (key, " vs ".join(f for f, _ in bt["sides"]))]
    if add:
        open(TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n")
    bin_ = TXT + ".strings.bin"
    if os.path.exists(bin_):
        os.remove(bin_)
    print("written", len(B), "battles")


def remove():
    for bt in plan():
        shutil.rmtree(os.path.join(CUSTOM, bt["name"]), ignore_errors=True)
    t = open(TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{ME_LOOK_\d+_(TITLE|DESCR)\}[^\r\n]*\r?\n", "", t)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
