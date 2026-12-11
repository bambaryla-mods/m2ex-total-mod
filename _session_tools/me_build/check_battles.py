"""Look-check historical battles (2026-11-25, user): the 11 units taken over from DaC (dac_takeover.json) and every gun
infantry unit with the new gun cards (guns_built.json, crews left out), grouped by owning faction, two factions per
battle, battles with taken-over units first. Written like look_battles.py (AlpineRedux map, Massive head counts) as
ME_Check_<n>.  usage: python check_battles.py [--dry]      remove: python check_battles.py --remove"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look_battles as lb


def by_faction():
    own, B = lb.ownership(), lb._blocks()
    take = [u["type"] for u in json.load(open(os.path.join(HERE, "dac_takeover.json"), encoding="utf-8"))["units"]]
    guns = [t for ts in json.load(open(os.path.join(HERE, "guns_built.json"), encoding="utf-8")).values() for t in ts
            if t and t in B and not re.search(r"(?m)^category[ \t]+siege", B[t])]
    out = {}
    for t in dict.fromkeys(take + guns):
        out.setdefault(own[t][0], []).append(t)
    return out, set(take)


def short_names():
    """faction id -> the short display name the letters use (noldor = Noldor, galadhrim = Galadhrim)"""
    t = open(os.path.join(lb.SS, "script", "ss63", "letters_data.nut"), encoding="utf-8").read()
    return dict(re.findall(r'(?m)^    (\w+)\s*= \{ grp = "\w+",\s*people = "[^"]*", short = "([^"]+)"', t))


def plan():
    F, take = by_faction()
    S = short_names()
    facs = sorted(F, key=lambda f: (-sum(t in take for t in F[f]), f))
    out = []
    for n, k in enumerate(range(0, len(facs), 2), 1):
        a = facs[k]
        b = facs[k + 1] if k + 1 < len(facs) else ("rhun" if a != "rhun" else "gondor")
        ub = [(t, 0) for t in F.get(b, [])] if k + 1 < len(facs) else []
        sides = [(a, [(t, 0) for t in F[a]]), (b, ub)]
        tag = lambda f: (f"{S.get(f, f)} ({sum(t in take for t in F.get(f, []))} taken over)"
                         if any(t in take for t in F.get(f, [])) else S.get(f, f))
        out.append({"name": f"ME_Check_{n}", "title": f"Unit check {n}: {tag(a)} and {tag(b) if ub else S.get(b, b)}", "sides": sides})
    return out


def apply(dry):
    B = plan()
    for bt in B:
        print(bt["name"], "|", bt["title"], "|", [(f, [t for t, _ in u]) for f, u in bt["sides"]])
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
                    "{%s_DESCR}Look check: the units taken over from DaC and the gun units' new cards." % key]
    if add:
        open(lb.TXT, "w", encoding="utf-16", newline="").write(t.rstrip("\r\n") + "\r\n" + "\r\n".join(add) + "\r\n")
    try:
        if os.path.exists(lb.TXT + ".strings.bin"):
            os.remove(lb.TXT + ".strings.bin")
    except OSError as e:
        print("could not delete strings.bin (game running?):", e)
    print("written", len(B), "battles")


def remove():
    for d in os.listdir(lb.CUSTOM):
        if re.fullmatch(r"ME_Check_\d+", d):
            shutil.rmtree(os.path.join(lb.CUSTOM, d), ignore_errors=True)
    t = open(lb.TXT, encoding="utf-16", newline="").read()
    t = re.sub(r"(?m)^\{ME_CHECK_\d+_(TITLE|DESCR)\}[^\r\n]*\r?\n", "", t)
    open(lb.TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(lb.TXT + ".strings.bin"):
        os.remove(lb.TXT + ".strings.bin")
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
