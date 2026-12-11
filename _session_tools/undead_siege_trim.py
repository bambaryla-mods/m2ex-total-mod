"""Trim undead artillery recruit pools in export_descr_buildings.txt (user 2026-12-10: "undead garrisons have too
many siege engines and cannons").
Each siege/cannon building level listed the same undead engine up to 4 times (one per vanilla siege line it replaced),
and the pools stack. Now, per capability block:
  - one line per unit (the first, highest rate), max 1;
  - siege / castle_siege buildings offer only the Tomb engines, cannon / castle_cannon only the Wreck guns.
usage: python undead_siege_trim.py [--apply]      backup: data/_backup_undead_siege_2026-12-10/
"""
import os, re, sys
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "export_descr_buildings.txt")
TOMB = {"Tomb Skull Catapult", "Tomb Casket of Souls"}
WRECK = {"Wreck Carronade", "Wreck Queen Bess"}
KEEP = {"siege": TOMB, "castle_siege": TOMB, "cannon": WRECK, "castle_cannon": WRECK}
raw = open(P, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
out, bld, seen, depth_cap, stats = [], None, set(), None, {"dropped": 0, "capped": 0}
for l in raw.split(nl):
    m = re.match(r"^building\s+(\S+)", l)
    if m:
        bld = m.group(1)
    if re.match(r"^\s*capability\s*$", l):
        seen = set()
    m = re.match(r'^(\s*recruit_pool\s+"([^"]+)"\s+)(\S+)(\s+)(\S+)(\s+)(\S+)(.*)$', l)
    if m and m.group(2) in TOMB | WRECK and "undead" in l:
        u = m.group(2)
        if bld not in KEEP:
            print("  ! unexpected building", bld, u)
        elif u not in KEEP[bld] or u in seen:
            stats["dropped"] += 1
            continue
        else:
            seen.add(u)
            if m.group(7) != "1":
                stats["capped"] += 1
                l = m.group(1) + m.group(3) + m.group(4) + m.group(5) + m.group(6) + "1" + m.group(8)
    out.append(l)
print(stats)
if "--apply" in sys.argv:
    open(P, "wb").write(nl.join(out).encode("latin-1"))
    print("written")
