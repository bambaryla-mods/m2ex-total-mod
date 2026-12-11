"""Tanarukk recruitment fix (2026-11-22).
Tanarukk was a turn-205 arriver; its roster waited on ESC_* counters and started at the 3rd barracks tier, so at turn 0 it
could recruit nothing. This: ungates the basic line (Mutate Boyz / Stabbas / Arrer Boyz), mirrors Uruks' Orc Band /
Mordor Scouts slots at the low levels, and lets Tanarukk build tdp_ferry like the other orc factions.
python tanarukk_recruit.py [--apply]   (idempotent)"""
import re, sys
P = "data/export_descr_buildings.txt"
raw = open(P, "rb").read().decode("latin-1"); nl = "\r\n" if "\r\n" in raw else "\n"
L = raw.split(nl)
out, bld, lvl, stats = [], None, None, {"ungate": 0, "add": 0, "ferry": 0}
BASIC = ("Mutate Boyz", "Mutate Stabbas", "Mutate Arrer Boyz")
# what tanarukk already has per (building, level), to avoid duplicates
have = {}
for l in L:
    m = re.match(r"^building\s+(\S+)", l); bld = m.group(1) if m else bld
    m = re.match(r"^\s+(\w+)\s+(city|castle)\s+requires", l); lvl = m.group(1) if m else lvl
    u = re.search(r'recruit_pool\s+"([^"]+)".*factions \{ tanarukk, \}', l)
    if u: have.setdefault((bld, lvl), set()).add(u.group(1))
bld = lvl = None
for l in L:
    m = re.match(r"^building\s+(\S+)", l); bld = m.group(1) if m else bld
    m = re.match(r"^\s+(\w+)\s+(city|castle)\s+requires", l); lvl = m.group(1) if m else lvl
    u = re.search(r'recruit_pool\s+"([^"]+)"', l)
    if u and u.group(1) in BASIC and "factions { tanarukk, }" in l and re.search(r" and event_counter ESC_\w+ 1", l) \
            and "0.000001" not in l:
        l = re.sub(r" and event_counter ESC_\w+ 1", "", l); stats["ungate"] += 1
    if u and u.group(1) == "tdp_ferry" and "goblins" in l and "tanarukk" not in l:
        l = l.replace("factions { ", "factions { tanarukk, ", 1); stats["ferry"] += 1
    out.append(l)
    # mirror Uruks' ungated basic slots
    if u and "factions { uruks, } and region_religion orcish 20" in l and l.rstrip().endswith("orcish 20"):
        h = have.setdefault((bld, lvl), set())
        new = {"Orc Band": ["Mutate Boyz", "Mutate Stabbas"], "Mordor Scouts": ["Mutate Arrer Boyz"]}.get(u.group(1), [])
        for n in new:
            if n not in h:
                out.append(l.replace(f'"{u.group(1)}"', f'"{n}"').replace("factions { uruks, }", "factions { tanarukk, }"))
                h.add(n); stats["add"] += 1
print(stats)
if "--apply" in sys.argv:
    open(P, "wb").write(nl.join(out).encode("latin-1")); print("written")
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
