"""Recruit lines gated on a faith that is not the recruiting faction's own (user 2026-12-10: "Fix all").
For every recruit_pool line with ONE faction whose 'region_religion R N' names another faith, R becomes the faction's
own religion (descr_sm_factions), N unchanged. Afterwards a line that is an exact twin of an earlier one in the same
capability block (same unit, same requires) is dropped when the swap made it one, so pools do not stack; older
twins are left alone. undead_faith_fix.py did the undead.
usage: python faith_gate_fix.py [--apply]        backup: data/_backup_faith_gates_2026-12-10/
"""
import os, re, sys, collections
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "export_descr_buildings.txt")
sm = open(os.path.join(MOD, "data", "descr_sm_factions.txt"), encoding="latin-1").read()
FREL = {}
for m in re.finditer(r"(?ms)^faction\s+(\w+)(.*?)(?=^faction\s|\Z)", sm):
    r = re.search(r"(?m)^religion\s+(\w+)", m.group(2))
    if r:
        FREL[m.group(1)] = r.group(1)
raw = open(P, "rb").read().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
out, seen, swapped, dropped = [], {}, collections.Counter(), collections.Counter()
for l in raw.split(nl):
    if re.match(r"^\s*capability\s*$", l):
        seen = {}
    m = re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+\S+\s+\S+\s+\S+\s+\S+\s+requires\s+(.*?)\s*$', l)
    if m:
        f = re.search(r"factions \{ ([^}]*)\}", l)
        fs = [x.strip() for x in f.group(1).split(",") if x.strip()] if f else []
        did = False
        if len(fs) == 1 and fs[0] in FREL:
            own = FREL[fs[0]]
            r = re.search(r"region_religion (\w+) (\d+)", l)
            if r and r.group(1) != own:
                l = l[:r.start(1)] + own + l[r.end(1):]
                swapped[f"{fs[0]}: {r.group(1)} -> {own}"] += 1
                did = True
        m = re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+\S+\s+\S+\s+\S+\s+\S+\s+requires\s+(.*?)\s*$', l)
        key = (m.group(1), re.sub(r"\s+", " ", m.group(2)))
        if key in seen and (did or seen[key]):      # a twin this swap created (older twins are left alone)
            dropped[fs[0]] += 1
            continue
        seen[key] = seen.get(key, False) or did
    out.append(l)
for k, v in sorted(swapped.items()):
    print(f"  {k}: {v}")
print("twins dropped:", dict(dropped))
if "--apply" in sys.argv:
    open(P, "wb").write(nl.join(out).encode("latin-1"))
    print("written")
