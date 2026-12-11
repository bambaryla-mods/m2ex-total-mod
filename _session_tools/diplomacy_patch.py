"""Patch the starting diplomacy at the end of descr_strat.txt in place (2026-11-13 rehome pass).
Parses every `faction_standings` / `faction_relationships` line into tables, applies CHANGES, rewrites the section.
usage: python diplomacy_patch.py [--apply]
"""
import os, re, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
ELVES = ["galadhrim", "eldar", "silvan"]
ORCS = ["goblins", "uruks", "ondonti", "tanarukk", "papal_states"]
DUNEDAIN = ["gondor", "arnor", "amroth"]
MEN = ["rhun", "gondor", "rohan", "dale", "eriador", "commonwealth", "arnor", "thorns", "harad", "amroth", "europa", "dominion",
       "adunaim", "imperium"]


def changes(st, war, ally, NS):
    def s(a, bs, v):
        for b in ([bs] if isinstance(bs, str) else bs):
            if a != b:
                st[(a, b)] = v
    # Hell Host: hates everyone, at war with everyone
    for f in NS:
        s("hell", f, -1.0); war.add(frozenset(("hell", f)))
    # Ar Adunaim: dislikes the other Dunedain (and they return it)
    s("adunaim", DUNEDAIN, -0.9)
    for d in DUNEDAIN:
        s(d, "adunaim", -0.6)
    # Altishar-Luin: no longer cares about Gondor / Arnor, friendly with Rhun, hates Goblins and Ondonti
    s("alpenluin", ["gondor", "arnor"], 0.0); s("gondor", "alpenluin", 0.0); s("arnor", "alpenluin", 0.0)
    ally.discard(frozenset(("gondor", "alpenluin")))
    s("alpenluin", "rhun", 0.8); s("rhun", "alpenluin", 0.6)
    s("alpenluin", ["goblins", "ondonti"], -1.0); s("goblins", "alpenluin", -0.6); s("ondonti", "alpenluin", -0.6)
    # Svartalfar: hate Yrch, elves and Ar Adunaim
    s("svart", ["yrch", "adunaim"] + ELVES, -1.0)
    s("yrch", "svart", -0.6); s("adunaim", "svart", -0.6)
    for e in ELVES:
        s(e, "svart", -0.6)
    # Yrch: don't mind other orcs, hate elves, semi-neutral to Men (never met them)
    s("yrch", ORCS, 0.0)
    for o in ORCS:
        s(o, "yrch", max(st.get((o, "yrch"), 0.0), 0.0))
    s("yrch", ELVES, -1.0)
    s("yrch", MEN, -0.1)
    # Harad: Southmen, not Northmen; keep their Rhun friendship, nothing else changes


def main():
    raw = open(P, "rb").read().decode("latin-1")
    NL = "\r\n" if "\r\n" in raw else "\n"
    L = raw.split(NL)
    ALL = [m.group(1) for m in re.finditer(r"(?m)^faction\t(\w+),", raw)]
    NS = [f for f in ALL if f != "slave"]
    first = next(i for i, l in enumerate(L) if l.startswith("faction_standings") or l.startswith("faction_relationships"))
    st, war, ally, other = {}, set(), set(), []
    for l in L[first:]:
        m = re.match(r"faction_standings\s+(\w+),\s+(-?[\d.]+)\s+(.*)$", l)
        if m:
            for b in [x.strip() for x in m.group(3).split(",") if x.strip()]:
                st[(m.group(1), b)] = float(m.group(2))
            continue
        m = re.match(r"faction_relationships\s+(\w+),\s+(at_war_with|allied_with)\s+(.*)$", l)
        if m:
            for b in [x.strip() for x in m.group(3).split(",") if x.strip()]:
                (war if m.group(2) == "at_war_with" else ally).add(frozenset((m.group(1), b)))
            continue
        if l.strip():
            other.append(l)
    before = dict(st)
    changes(st, war, ally, NS)
    for (a, b), v in sorted(st.items()):
        if before.get((a, b)) != v:
            print(f"  {a} -> {b}: {before.get((a, b))} -> {v}")
    out = []
    for a in ALL:
        vals = sorted({v for (x, _), v in st.items() if x == a}, reverse=True)
        for v in vals:
            bs = [b for b in ALL if st.get((a, b)) == v]
            if bs and v != 0.0:
                out.append(f"faction_standings\t{a},\t\t{v:.2f}\t" + ", ".join(bs))
    out += ["", ""]
    for a in ALL:
        ws = [b for b in ALL if b != a and frozenset((a, b)) in war]
        if ws:
            out.append(f"faction_relationships \t{a}, at_war_with \t" + ", ".join(ws))
    for a in ALL:
        al = [b for b in ALL if b != a and frozenset((a, b)) in ally]
        if al:
            out.append(f"faction_relationships \t{a}, allied_with \t" + ", ".join(al))
    assert not other, other[:5]
    new = L[:first] + out + [""]
    if "--apply" in sys.argv:
        open(P, "wb").write(NL.join(new).encode("latin-1"))
        print("written")


main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
