"""descr_regions creator faction (the line after the settlement name) = the turn-0 owner (2026-11-14).
Why: a revolting settlement can defect to its region's creator faction if that faction is alive. 167 provinces had
creator `tanarukk` (copied from a donor by region_data.py) - harmless while Tanarukk was dead until its arrival, but
once it started on the map, Adunaim's freshly taken Tefe revolted on turn 1 and went to Tanarukk across the world.
Rebel-held provinces get the owner of the nearest faction-held settlement (vanilla never uses `slave` as a creator).
Deletes map.rwm (it must rebuild). usage: python fix_region_creators.py [--apply]"""
import os, re, sys, json
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(MOD, "data", "world", "maps", "base", "descr_regions.txt")
T = json.load(open(os.path.join(MOD, "_session_tools", "province_terrain.json")))
owner, fac = {}, None
for l in open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1"):
    m = re.match(r"faction\s+(\w+),", l); fac = m.group(1) if m else fac
    m = re.match(r"\s+region\s+(\S+)", l)
    if m: owner[m.group(1)] = fac
held = [p for p, f in owner.items() if f != "slave" and p in T]
def creator(p):
    f = owner.get(p)
    if f and f != "slave":
        return f
    x, y = T[p]["x"], T[p]["y"]
    return owner[min(held, key=lambda q: (T[q]["x"] - x) ** 2 + (T[q]["y"] - y) ** 2)]
raw = open(P, "rb").read().decode("latin-1"); NL = "\r\n" if "\r\n" in raw else "\n"
L = raw.split(NL); n = 0; from collections import Counter; c = Counter()
for i, l in enumerate(L):
    m = re.match(r"^(\S+_Province)\s*$", l)
    if not m or m.group(1) not in owner:
        continue
    j = i + 1 + (1 if L[i + 1].strip().startswith("legion") else 0)
    k = j + 1                       # j = settlement name, k = creator faction
    new = creator(m.group(1))
    if L[k].strip() != new:
        c[(L[k].strip(), new)] += 1
        L[k] = re.sub(r"\S+", new, L[k], count=1); n += 1
print(n, "creators changed;", c.most_common(12))
# descr_strat: each settlement block's `faction_creator` sets the settlement's CULTURE (strat model, building art).
# It was copied from donors too (Tefe said tanarukk -> Arabic domes for Adunaim). Same rule as the regions.
SP = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
sraw = open(SP, "rb").read().decode("latin-1"); SNL = "\r\n" if "\r\n" in sraw else "\n"
S = sraw.split(SNL); ns = 0; prov = None
for i in range(len(S)):                    # inside a settlement block: region ... then faction_creator
    m = re.match(r"\s+region\s+(\S+)", S[i])
    if m:
        prov = m.group(1); continue
    m = re.match(r"(\s*faction_creator\s+)(\w+)", S[i])
    if m and prov in owner:
        want = creator(prov)
        if m.group(2) != want:
            S[i] = m.group(1) + want; ns += 1
        prov = None
print(ns, "settlement faction_creator lines changed in descr_strat")
if "--apply" in sys.argv:
    open(SP, "wb").write(SNL.join(S).encode("latin-1"))
    open(P, "wb").write(NL.join(L).encode("latin-1"))
    rwm = os.path.join(MOD, "data", "world", "maps", "base", "map.rwm")
    if os.path.exists(rwm): os.remove(rwm)
    print("written; map.rwm deleted")
