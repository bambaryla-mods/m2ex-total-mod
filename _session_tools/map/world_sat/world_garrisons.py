"""Start garrisons of the new provinces and of those that changed hands (2026-12-17): writes start_garrison_overrides.json,
then run gen_start_garrisons.py. Sizes follow the level; units are the owner's own rank and file."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.abspath(os.path.join(HERE, "..", "..")); MOD = os.path.dirname(T)
sys.path.insert(0, HERE); import new_provinces as N
KIT = {  # cycled; the first ones fill the villages
 "saurians": ["bt_saurus_spears", "bt_saurus", "bt_cold_one_riders"],
 "forest": ["Ungor Raiders", "Ungor Herd", "Ungor Spearmen", "Gor Herd", "Gor Shieldbearers"],
 "lizards": ["hs_skink_spears", "hs_skink_warriors", "bt_skink_cohort", "bt_kroxigors"],
 "uruks": ["Mordor Orcs", "Mordor Halberd", "Morannon Guard", "Guldur Slayers", "2handed Orcs"],
 "dominion": ["Angmarim Levies", "Angmarim Infantry", "Angmarim Archers", "Iron Crown Warriors", "Northguard"],
 "yrch": ["Snaga Skirmishers", "Uruk-Hai Raiders", "Uruk-Hai Pikemen", "Uruk-Hai Infantry", "Wargs"],
 "svart": ["Svartalf Axemen", "Svartalf Norse Warriors", "Svartalf Warriors", "Svartalf Axe Rangers"],
 "deadelves": ["Undead Skeleton Spearmen", "Undead Skeleton Warriors", "bt_dreadspears", "bt_bleakswords"],
 "numeriil": ["num_mil_spearmen", "tw_sejm_levy_infantry", "tw_sejm_levy_archers", "num_mil_halberdiers", "num_mil_crossbowmen"],
 "sudmerigo": ["tw_cascadian_legion_phalanx", "tw_cascadian_legion_swordsmen", "tw_cascadian_legion_archers", "sud_cas_halberdiers", "sud_cas_crossbowmen"],
 "slave": ["Clansmen Spearmen", "Tribal Axemen", "Enedwaith Stalkers"]}
# every other owner (faction moves 2026-12-18): the distinct units of its castle garrison list (castle_data.nut)
_cd = open(MOD + "/script/ss63/castle_data.nut", encoding="utf-8").read(); _cd = _cd[_cd.index("  garrison = {"):]
for _f, _l in re.findall(r'(?m)^    (\w+) = \[([^\]]*)\]', _cd[:_cd.index("\n  }")]):
    KIT.setdefault(_f, list(dict.fromkeys(re.findall(r'"([^"]+)"', _l)))[:5])
SIZE = {"village": 3, "town": 4, "large_town": 5, "city": 7, "large_city": 9, "huge_city": 10}
REBEL = {"village": 2, "town": 4, "large_town": 6, "city": 9, "large_city": 12, "huge_city": 14}
edu = {m.split(";")[0].strip(): o for m, o in re.findall(r"(?ms)^type\s+([^\n]+)\n.*?^ownership\s+([^\n]*)", open(MOD + "/data/export_descr_unit.txt", encoding="latin-1").read())}
for f, k in KIT.items():
    for u in k: assert f in re.split(r"[,\s]+", edu[u]), (f, u)
s = open(MOD + "/data/world/maps/campaign/imperial_campaign/descr_strat.txt", encoding="latin-1").read()
lev = {r: l for l, r in re.findall(r"(?ms)^settlement[^{]*\{\s*level\s+(\w+)\s*region\s+(\w+)", s)}
P = T + "/start_garrison_overrides.json"; o = json.load(open(P, encoding="utf-8")); n = 0
for x in N.REMOVED: o.pop(x, None)
for sett, f in [(p["sett"], p["owner"]) for p in N.NEW] + list(N.OWNER.items()):
    l = lev[sett + "_Province"]; k = KIT[f]; o[sett] = [k[i % len(k)] for i in range((REBEL if f == "slave" else SIZE)[l])]; n += 1
txt = json.dumps(o, indent=1, ensure_ascii=False)
open(P, "w", encoding="utf-8").write(txt); print(n, "garrisons set,", len(o), "overrides")
