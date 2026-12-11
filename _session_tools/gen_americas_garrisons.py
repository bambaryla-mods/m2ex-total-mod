"""Strong starting garrisons for the rebel Americas (2026-11-15): writes level-scaled unit lists into
start_garrison_overrides.json for every REBEL-owned settlement of regions_americas_dense.json plus the bumped old
ones (plan_americas_existing_2026-11-15.json). North America gets an English/French colonial kit, Mexico, South
America and the Caribbean an Iberian one, both mixed with tribal levies. Then run gen_start_garrisons.py.
usage: python gen_americas_garrisons.py [--apply]"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
LEVY = ["Clansmen Spearmen", "Tribal Axemen", "Enedwaith Stalkers", "Tribal Pikemen", "Hillmen"]
KIT = {
 "NA": dict(inf=["Billmen", "Scots Pikemen", "Reislaufer Pikemen"], miss=["Welsh Longbowmen", "Burgundian Archers"],
            gun=["Sienese Handgunners"], cav=["Hobilars"], elite=["Gendarmes", "Banner of Saint George"]),
 "SA": dict(inf=["Rodeleros Swordsmen", "Reislaufer Pikemen", "Almogavar Skirmishers"], miss=["Catalan Crossbowmen", "Genoese Pavise Arbalestiers"],
            gun=["Uskok Arquebusiers"], cav=["Jinetes"], elite=["Knights of Santiago", "Catalan Knights"]),
}
# per level: (levy, inf, missile, gun, light cav, elite)
SHAPE = {"village": (2, 0, 0, 0, 0, 0), "town": (2, 1, 1, 0, 0, 0), "large_town": (2, 2, 1, 0, 1, 0),
         "city": (2, 3, 2, 1, 1, 0), "large_city": (3, 3, 2, 1, 1, 1), "huge_city": (3, 4, 3, 1, 2, 1)}
CASTLE_EXTRA = {"village": 0, "town": 1, "large_town": 1, "city": 2, "large_city": 2}


def roster(level, part, castle):
    k = KIT["NA" if part == "NA" else "SA"]
    lv, inf, mi, gu, cv, el = SHAPE[level]
    if castle:
        cv += CASTLE_EXTRA[level]; el += 1 if level in ("city", "large_city") else 0
    cyc = lambda lst, n: [lst[i % len(lst)] for i in range(n)]
    return cyc(LEVY, lv) + cyc(k["inf"], inf) + cyc(k["miss"], mi) + cyc(k["gun"], gu) + cyc(k["cav"], cv) + cyc(k["elite"], el)


edu = set(m.split(";")[0].strip() for m in re.findall(r"(?m)^type\s+(.+)$", open(os.path.join(MOD, "data", "export_descr_unit.txt"), encoding="latin-1").read()))
strat = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
facs = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^faction\s+(\w+)", strat)]
info = {}
for m in re.finditer(r"(?ms)^settlement( castle)?\s*\{(.*?)^\}", strat):
    reg_ = re.search(r"region\s+(\w+)", m.group(2)).group(1)
    info[reg_] = ([n for p, n in facs if p < m.start()][-1], bool(m.group(1)), re.search(r"level\s+(\w+)", m.group(2)).group(1))
spec = json.load(open(os.path.join(HERE, "map", "regions_americas_dense.json"), encoding="utf-8"))["new"]
items = [(e["sett"], e["prov"], e["part"]) for e in spec]
old = json.load(open(os.path.join(HERE, "plan_americas_existing_2026-11-15.json")))
NA_OLD = {"Tenochtitlan", "Tamtoc", "Onondaga"}
items += [(p[:-9], p, "SA" if p[:-9] not in NA_OLD else "NA") for p in old]
# Mexico (the gazetteer's Mexico block, plus Tenochtitlan / Tamtoc) -> Iberian kit
src = open(os.path.join(HERE, "map", "americas_dense_spec.py"), encoding="utf-8").read()
MEX = set(re.findall(r'\("(\w+)",', src[src.index("# --- Mexico"):src.index("\nSA = [")])) | {"Tenochtitlan", "Tamtoc"}
items = [(s, p, "SA" if s in MEX else part) for s, p, part in items]
ovr_p = os.path.join(HERE, "start_garrison_overrides.json")
ovr = json.load(open(ovr_p, encoding="utf-8"))
n = 0
for sett, prov, part in items:
    fac, castle, level = info[prov]
    if fac != "slave":
        continue
    r = roster(level, part, castle)
    bad = [u for u in r if u not in edu]
    assert not bad, bad
    ovr[sett] = r; n += 1
print(n, "rebel garrisons; e.g.", {k: ovr[k] for k in ("Chicago", "Monterrey", "Havana", "Bangor") if k in ovr})
if "--apply" in sys.argv:
    json.dump(ovr, open(ovr_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("written", ovr_p)
