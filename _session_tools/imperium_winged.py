"""Kislev Winged Lancers made a real Imperium unit (2026-11-22).
Before: 3 core_castle lines '0 0 0.1 0 ... event_counter ESC_MORDOR 1' (cap 0.1 = never a whole unit).
After: those removed; one line next to every Imperium 'Knights of Origo' line, same pool numbers and gates.
usage: python imperium_winged.py [--dry]     backup: data/_backup_imperium_winged_2026-11-22
Then re-run the EDB chain (see memory ss63-cw-power-pass).
"""
import os, re, sys, shutil
SS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
BK = os.path.join(SS, "data", "_backup_imperium_winged_2026-11-22")
UNIT, PEER = "Kislev Winged Lancers", "Knights of Origo"

dry = "--dry" in sys.argv
t = open(EDB, encoding="latin-1", newline="").read()
out, removed, added = [], 0, 0
for ln in t.split("\n"):
    if f'recruit_pool "{UNIT}"' in ln:
        removed += 1; continue
    out.append(ln)
    if f'recruit_pool "{PEER}"' in ln and "factions { imperium, }" in ln:
        out.append(ln.replace(f'"{PEER}"', f'"{UNIT}"')); added += 1
print(f"EDB: -{removed} dead lines, +{added} lines next to {PEER}")
if not dry:
    os.makedirs(BK, exist_ok=True)
    if not os.path.exists(os.path.join(BK, "export_descr_buildings.txt")):
        shutil.copy2(EDB, BK)
    open(EDB, "w", encoding="latin-1", newline="").write("\n".join(out))
