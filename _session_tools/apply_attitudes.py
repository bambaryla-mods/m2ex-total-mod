"""Apply attitudes.py to the campaign start (2026-11-14). New campaign needed.
descr_strat.txt:
  - faction_standings a -> b = STANDING[kind] for every pair in the spec (other pairs keep their value)
  - alliances that break a never-ally rule are dropped; START_ALLIANCES added; START_WARS declared
  - every faction's ai_label = its own label (gen_ai_db_ex.py makes one per faction); PERSONALITY on the faction line
campaign_script.txt:
  - link_faction_ai f <anything>        -> link_faction_ai f f
  - link_faction_ai f <anything>surge   -> link_faction_ai f f_surge
usage: python apply_attitudes.py [--apply]
"""
import os, re, sys
from attitudes import relations, STANDING, PERSONALITY, START_ALLIANCES, START_WARS, FACTIONS

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")
P, CSP = os.path.join(C, "descr_strat.txt"), os.path.join(C, "campaign_script.txt")


def build():
    """(new descr_strat text, new campaign_script text). Only the standings/relationships section is rewritten; anything
    generated after it (the WATCHTOWERS section, 2026-11-15) is kept as it is."""
    REL, NOALLY, NEAR = relations()
    raw = open(P, "rb").read().decode("latin-1")
    NL = "\r\n" if "\r\n" in raw else "\n"
    L = raw.split(NL)
    ALL = [m.group(1) for m in re.finditer(r"(?m)^faction\t(\w+),", raw)]
    assert set(FACTIONS) | {"slave"} == set(ALL), set(ALL) ^ set(FACTIONS)
    first = next(i for i, l in enumerate(L) if l.startswith("faction_standings") or l.startswith("faction_relationships"))
    tail_at = next((i for i in range(first, len(L)) if L[i].startswith(";;; WATCHTOWERS begin")), len(L))
    tail = L[tail_at:]
    st, war, ally = {}, set(), set()
    for l in L[first:tail_at]:
        m = re.match(r"faction_standings\s+(\w+),\s+(-?[\d.]+)\s+(.*)$", l)
        if m:
            for b in [x.strip() for x in m.group(3).split(",") if x.strip()]:
                st[(m.group(1), b)] = float(m.group(2))
            continue
        m = re.match(r"faction_relationships\s+(\w+),\s+(at_war_with|allied_with|allied_to)\s+(.*)$", l)
        if m:
            for b in [x.strip() for x in m.group(3).split(",") if x.strip()]:
                (war if m.group(2) == "at_war_with" else ally).add(frozenset((m.group(1), b)))
            continue
        assert not l.strip(), l
    n_st = 0
    for (a, b), k in REL.items():
        if st.get((a, b), 0.0) != STANDING[k]:
            st[(a, b)] = STANDING[k]; n_st += 1
    for p in sorted(ally, key=sorted):
        a, b = sorted(p)
        if (a, b) in NOALLY or (b, a) in NOALLY or p in war:
            ally.discard(p); print("  alliance dropped:", a, b, REL.get((a, b)), REL.get((b, a)))
    for a, b in START_ALLIANCES:
        ally.add(frozenset((a, b))); war.discard(frozenset((a, b)))
    # the monster hordes (and the rebels) start at war with everyone HERE, so forest_war.nut finds the wars already set
    # and no "declares war" events fire on turn 1 (user 2026-11-25; the Middle-earth factions of 2026-11-24 had none)
    # fury pairs too (elves vs orcs, CW vs Tanarukk): "at war from turn 0" per attitudes.py (user 2026-11-25)
    horde_wars = {frozenset((a, b)) for (a, b), k in REL.items() if k in ("horde", "fury")}
    horde_wars |= {frozenset(("slave", b)) for b in ALL if b != "slave"}
    n_hw = len(horde_wars - war)
    for a, b in START_WARS:
        war.add(frozenset((a, b))); ally.discard(frozenset((a, b)))
    war |= horde_wars
    ally -= horde_wars
    print(n_hw, "horde/fury/rebel wars added")
    print(n_st, "standings changed;", len(ally), "alliances:", sorted(tuple(sorted(p)) for p in ally))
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
            out.append(f"faction_relationships \t{a}, allied_to \t" + ", ".join(al))   # M2's keyword (descr_strat was fixed by hand)
    L = L[:first] + out + [""] + tail
    # ai_label + personality
    fac, n_lab = None, 0
    for i, l in enumerate(L):
        m = re.match(r"faction\t(\w+), (\w+)( .*)$", l)
        if m:
            fac = m.group(1)
            if fac in PERSONALITY and m.group(2) != PERSONALITY[fac]:
                L[i] = f"faction\t{fac}, {PERSONALITY[fac]}{m.group(3)}"; print("  personality", fac, m.group(2), "->", PERSONALITY[fac])
            continue
        m = re.match(r"(ai_label\s+)(\S+)", l)
        if m and fac and fac != "slave" and m.group(2) != fac:
            L[i] = m.group(1) + fac; n_lab += 1
    print(n_lab, "ai_label lines changed")
    cs = open(CSP, "rb").read().decode("latin-1")

    def lab(m):
        f, old = m.group(2), m.group(3)
        if f == "slave":
            return m.group(0)
        return m.group(1) + (f + "_surge" if old.endswith("surge") else f)
    cs2, n_cs = re.subn(r"(link_faction_ai\s+(\w+)\s+)(\w+)", lab, cs)
    print(sum(a != b for a, b in zip(re.findall(r"link_faction_ai\s+\w+\s+\w+", cs), re.findall(r"link_faction_ai\s+\w+\s+\w+", cs2))),
          "of", n_cs, "link_faction_ai lines changed")
    return NL.join(L), cs2


def main():
    strat, cs2 = build()
    if "--apply" in sys.argv:
        open(P, "wb").write(strat.encode("latin-1"))
        open(CSP, "wb").write(cs2.encode("latin-1"))
        print("written")


if __name__ == "__main__":
    main()
