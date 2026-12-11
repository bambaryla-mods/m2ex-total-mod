"""Beastmen of the open country (2026-11-14): forest-held provinces whose climate is mostly steppe / semi-arid
(steppe, prairie, savanna; province_climate.json share >= OPEN) field centigors instead of an all-infantry host.
- start garrison overrides: a centigor-heavy list sized by level
- descr_strat forest armies standing in those provinces: every other infantry unit becomes a centigor unit
usage: python centigor_pass.py [--apply]     (then gen_start_garrisons.py)"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.dirname(HERE)
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
OPEN = 0.4
CLI = json.load(open(os.path.join(HERE, "province_climate.json")))
T = json.load(open(os.path.join(HERE, "province_terrain.json")))
SIZE = {"village": 3, "town": 4, "large_town": 5, "city": 6, "large_city": 7, "huge_city": 8}
MIX = ["Centigors", "Ungor Raiders", "Centigor Raiders", "Gor Herd", "Centigors", "Centigor Raiders", "Bestigor Herd", "Centigors"]
CAV = ["Centigors", "Centigor Raiders"]
INF = {"Ungor Herd", "Ungor Spearmen", "Gor Herd", "Gor Shieldbearers", "Bestigor Herd", "Ungor Raiders"}
raw = open(STRAT, "rb").read().decode("latin-1"); NL = "\r\n" if "\r\n" in raw else "\n"
L = raw.split(NL)
owner, level, fac, lev = {}, {}, None, None
for l in L:
    m = re.match(r"faction\s+(\w+),", l); fac = m.group(1) if m else fac
    m = re.match(r"\s*level\s+(\w+)", l); lev = m.group(1) if m else lev
    m = re.match(r"\s+region\s+(\S+)", l)
    if m: owner[m.group(1)] = fac; level[m.group(1)] = lev
openp = {p for p, sh in CLI.items() if owner.get(p) == "forest" and sh.get("steppe", 0) + sh.get("semi_arid", 0) >= OPEN}
print(len(openp), "open-country beastmen provinces:", ", ".join(sorted(T[p]["settlement"] for p in openp)))
ovp = os.path.join(HERE, "start_garrison_overrides.json"); ovr = json.load(open(ovp, encoding="utf-8"))
for p in openp:
    ovr[T[p]["settlement"]] = MIX[:SIZE.get(level[p], 3) + 1]
# armies: which province is a tile in? (province_terrain gives settlement tiles only -> nearest settlement)
sett_xy = {p: (v["x"], v["y"]) for p, v in T.items()}
def prov_of(x, y):
    return min(sett_xy, key=lambda p: (sett_xy[p][0] - x) ** 2 + (sett_xy[p][1] - y) ** 2)
fac, changed, inarmy, k = None, 0, False, 0
for i, l in enumerate(L):
    m = re.match(r"faction\s+(\w+),", l)
    if m: fac = m.group(1)
    m = re.match(r"character\s.*x (\d+), y (\d+)", l)
    if m:
        inarmy = fac == "forest" and prov_of(int(m.group(1)), int(m.group(2))) in openp; k = 0; continue
    if inarmy and l.startswith("unit"):
        name = re.split(r"\s{2,}|\t", l.strip())[1]
        if name in INF:
            if k % 2 == 1:
                L[i] = l.replace(name, CAV[(k // 2) % 2], 1); changed += 1
            k += 1
    elif l.strip() and not l.startswith(("unit", "traits", "army", "ancillaries")) and not l.startswith("character"):
        inarmy = inarmy and not re.match(r"(settlement|character_record|relative|faction)", l)
print(changed, "army units turned into centigors")
if "--apply" in sys.argv:
    json.dump(ovr, open(ovp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(STRAT, "wb").write(NL.join(L).encode("latin-1")); print("written")
