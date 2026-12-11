"""Beastmen (faction forest) starting armies: put a Bestigor Herd FIRST, so it becomes the general's unit.
descr_strat makes the first unit of a character's army his bodyguard; the armies listed Bestigor Herd last.
- army with a Bestigor Herd: the first one moves to the top
- army without one: its first unit is replaced by a Bestigor Herd (army size unchanged)
Idempotent. usage: python fix_forest_generals.py [--dry]   (edits data/world/maps/campaign/imperial_campaign/descr_strat.txt)
"""
import os, re, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
FAC, UNIT = "forest", "Bestigor Herd"
DRY = "--dry" in sys.argv

raw = open(P, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
L = raw.split(nl)
fac = None
i = 0
moved = replaced = ok = 0
is_unit = lambda l: re.match(r"^\s*unit\s+(.+?)\s+exp\b", l)
while i < len(L):
    m = re.match(r"^faction\s+(\w+)", L[i])
    if m:
        fac = m.group(1)
    if fac == FAC and re.match(r"^\s*army\s*$", L[i]):
        j = i + 1
        while j < len(L) and is_unit(L[j]):
            j += 1
        units = list(range(i + 1, j))
        if units:
            names = [is_unit(L[k]).group(1).strip() for k in units]
            if names[0] == UNIT:
                ok += 1
            elif UNIT in names:
                k = units[names.index(UNIT)]
                line = L.pop(k)
                L.insert(units[0], line)
                moved += 1
            else:
                L[units[0]] = re.sub(r"(^\s*unit\s+)(.+?)(\s+exp\b)",
                                     lambda m: m.group(1) + UNIT.ljust(len(m.group(2))) + m.group(3), L[units[0]])
                replaced += 1
        i = j
        continue
    i += 1
print(f"forest armies: already first {ok}, moved to first {moved}, first unit replaced {replaced}")
if not DRY:
    open(P, "wb").write(nl.join(L).encode("latin-1"))
