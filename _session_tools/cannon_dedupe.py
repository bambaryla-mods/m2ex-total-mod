"""One recruit line per unit per capability block in the siege / cannon buildings for the given factions
(2026-12-10). Those levels repeated each faction's gun block up to 4 times (one copy per vanilla siege line it
replaced) and the pools stacked. Keeps the first line (the highest rate); caps unchanged. See undead_siege_trim.py.
usage: python cannon_dedupe.py imperium,svart [--apply]      backup: data/_backup_cannon_dedupe_2026-12-10/
"""
import os, re, sys, collections
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "export_descr_buildings.txt")
FACS = set(sys.argv[1].split(","))
BLD = {"siege", "castle_siege", "cannon", "castle_cannon"}
raw = open(P, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
out, bld, seen, dropped = [], None, set(), collections.Counter()
for l in raw.split(nl):
    m = re.match(r"^building\s+(\S+)", l)
    if m:
        bld = m.group(1)
    if re.match(r"^\s*capability\s*$", l):
        seen = set()
    m = re.match(r'^\s*recruit_pool\s+"([^"]+)"', l)
    f = re.search(r"factions \{ ([^}]*)\}", l)
    if m and f and bld in BLD:
        fs = {x.strip() for x in f.group(1).split(",") if x.strip()}
        if fs and fs <= FACS:
            k = (m.group(1), l.split("requires", 1)[1].strip() if "requires" in l else "")
            if k in seen:
                dropped[m.group(1)] += 1
                continue
            seen.add(k)
    out.append(l)
print(sum(dropped.values()), "lines dropped:", dict(dropped))
if "--apply" in sys.argv:
    open(P, "wb").write(nl.join(out).encode("latin-1"))
    print("written")
