"""Undead recruit lines gated on the wrong faith (user 2026-12-10, "Orcish for undead?").
112 lines with 'factions { undead, }' required region_religion orcish 20/35/50 (copied from orc templates); the undead
faith is 'evil'. The gate becomes 'region_religion evil N' (same N). Wreck Deck Gunners (siege buildings, no
escalation gate, exp 4) get what Wreck Zombie Gunners have: event_counter ESC_SVARTA 1 and exp 1.
usage: python undead_faith_fix.py [--apply]       backup: data/_backup_undead_faith_2026-12-10/
"""
import os, re, sys
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "export_descr_buildings.txt")
raw = open(P, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
out, n_faith, n_deck = [], 0, 0
for l in raw.split(nl):
    if re.match(r'^\s*recruit_pool\s+"', l) and "factions { undead, }" in l:
        if "region_religion orcish" in l:
            l = l.replace("region_religion orcish", "region_religion evil"); n_faith += 1
        m = re.match(r'^(\s*recruit_pool\s+"Wreck Deck Gunners"\s+\S+\s+\S+\s+\S+\s+)(\d+)(\s+requires\s+)(.*?)(\s*)$', l)
        if m:
            cond = m.group(4) if "ESC_SVARTA" in m.group(4) else m.group(4) + " and event_counter ESC_SVARTA 1"
            l = m.group(1) + "1" + m.group(3) + cond + m.group(5); n_deck += 1
    out.append(l)
print(f"faith gates swapped: {n_faith}, Deck Gunners lines: {n_deck}")
if "--apply" in sys.argv:
    open(P, "wb").write(nl.join(out).encode("latin-1"))
    print("written")
