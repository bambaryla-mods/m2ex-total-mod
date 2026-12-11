"""ONE-SHOT seeding of regional_batch/rosters.json from the user's verdicts (2026-11-28). After seeding, rosters.json is the
source of truth (the user's look-gate swaps are edited there). Refuses to overwrite unless --force.
usage: python -m regional_batch.seed [--force]"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from regional_batch import rules, sources

OUT = os.path.join(HERE, "rosters.json")
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
T, C, M, P = "Tsardoms-3.0", "CRPFR", "MEDM_1185", "1648_2"

# the 19 protectorate slots: (tier, slot, role, weight, optional)
SLOTS = [("Militia", "Light Spearmen", "spear", 0, False), ("Militia", "Light Halberdiers", "halberd", 0, True),
         ("Militia", "Light Swords", "sword", 0, False), ("Militia", "Light Archers", "ranged", 0, False),
         ("Militia", "Light Cavalry", "cav", 0, False),
         ("Professional", "Medium Swords", "sword", 1, False), ("Professional", "Medium Spearmen", "spear", 1, True),
         ("Professional", "Medium Halberds", "halberd", 1, False), ("Professional", "Medium Pikes", "pike", 1, True),
         ("Professional", "Medium Cavalry", "cav", 1, False), ("Professional", "Medium Archers or Crossbows", "ranged", 1, False),
         ("Professional", "Medium Mounted Ranged", "mranged", 1, True),
         ("Elite", "Elite Archers or Crossbows", "ranged", 2, False), ("Elite", "Heavy Swords", "sword", 2, False),
         ("Elite", "Heavy Spearmen", "spear", 2, False), ("Elite", "Heavy Halberds", "halberd", 2, True),
         ("Elite", "Heavy Pikemen", "pike", 2, True), ("Elite", "Heavy Cavalry (maces or swords)", "cav", 2, False),
         ("Elite", "Heavy Cavalry (lances + swords)", "lance", 2, False)]

# candidates per new nation, best first: (mod, unit, faction)
def tz(fac, *names):
    return [(T, n, fac) for n in names]

CAND = {
    "bohemia": tz("bohemia", "Bohemian Swordsmen", "Bohemian Bodyguard", "Bohemian Archers", "Bohemian Flailmen",
                  "Bohemian Macemen", "Dienstleute Infantry", "Pavise Spearmen", "Pavise Crossbowmen", "Mounted Sergeants",
                  "Hussite Halberdiers", "Hussite Pavise Crossbowmen", "Hussite Pavise Handgunners", "Bidenhander")
               + [(C, n, "milan") for n in ("Bohemian Knights", "Bohemian Nobles", "Bohemian Auxiliary Cavalry",
                  "Dismounted Bohemian Knights", "Dismounted Bohemian Nobles", "Bohemian Crossbowmen",
                  "Bohemian Crossbow Militia", "Bohemian Pavise Spearmen", "Bohemian Heavy Spearmen", "Bohemian Footmen",
                  "Bohemian Axemen", "Bohemian Light Swordsmen", "Bohemian Swordsmen Militia", "Bohemian Infantry")]
               + [(C, "Hussites", "slave")],
    "austria": tz("austria", "Ritters", "Dismounted Ritter", "Doppelsoldner Swordsmen", "Austrian Bodyguard",
                  "Austrian Armoured Halberdiers", "Landsknecht Halberdiers", "Landsknecht Pikemen", "Landsknecht Arquebusiers",
                  "Bidenhander", "Dienstleute Infantry", "German Handgunners", "Austrian Heavy Crossbowmen",
                  "Fussknechte Pikemen", "German Polearm Militia", "Pavise Spearmen", "Pavise Crossbowmen",
                  "Mounted Sergeants", "Mounted Crossbowmen", "Dismounted Bavarian Knights"),
    "bavaria": tz("bavaria", "Ritters", "Dismounted Bavarian Knights", "Austrian Late Bodyguard", "German Knights",
                  "Bidenhander", "Dienstleute Infantry", "Austrian Armoured Halberdiers", "German Handgunners",
                  "Austrian Heavy Crossbowmen", "Burg Crossbowmen", "Burg Spearmen", "Pavise Spearmen", "Pavise Crossbowmen",
                  "Mounted Sergeants", "Mounted Crossbowmen", "Doppelsoldner Swordsmen", "Landsknecht Pikemen"),
    "romania": tz("wallachia", "Armas Guard", "Dismounted Boieri", "Mosneni Warband", "Maciucari Macemen", "Curteni Archers",
                  "Mosneni Archers", "Arbaletier Crossbowmen", "Lefegii Handgunners", "Voievod's Hunters",
                  "Fustasi Long Spearmen", "Lancieri Pikemen", "Slujitori Spearmen", "Voinici Spearmen", "Boieri Mici Lancers",
                  "Boieri Noble Cavalry", "Garda Domneasca", "Curteni Light Lancers", "Viteji Horse Archers",
                  "Calarasi Horse Archers")
               + tz("moldova", "Portar Guardsmen", "Slujitori Swordsmen", "Razesi Archers", "Hunters of Neamt",
                    "Nemesi Medium Cavalry", "Hansari", "Plaiesi Border Riders"),
    "vlach": tz("hungary", "Transilvanian Vlach Spearmen", "Szekely Archers", "Szekely Horse Archers")
             + tz("bosnia", "Vlach Warriors") + tz("croatia", "Vlach Horsemen")
             + [(M, n, "hungary") for n in ("Vlach Spearmen", "Vlach Axemen", "Vlach Archers", "Vlach Javelinmen")]
             + [(C, "Transylvanian Peasants", "slave"), (P, "Wallachen", "siebenbuergen")]
             + [(P, n, "siebenbuergen") for n in ("Guards of Hunedoara Castle", "Militia of Siebenbürgen", "Szekler Hussars")],
    "albania": tz("albania", "Albanian Veteran Halberdiers", "Tosk Heavy Macemen", "Albanian Swordsmen", "Albanian Spearmen",
                  "Albanian Heavy Archers", "Albanian Archers", "Durres Crossbowmen", "Mountain Javelinmen",
                  "Albanian Bodyguard", "Albanian Nobles") + tz("serbia", "Arvanite Heavy Lancers"),
    "bosnia": tz("bosnia", "Bosnian Royal Guard", "Bosnian Halberdiers", "Bosnian Swordsmen", "Bosnian Macemen",
                 "Slavonic Axemen", "Bosnian Medium Archers", "Bosnian Bowmen", "Bosnian Crossbowmen", "Bosnian Spearmen",
                 "Bosnian Bodyguard", "Bosnian Cavalry"),
    "croatia": tz("croatia", "Croatian Banderium", "Dalmatian Halberdiers", "Uskok Arquebusiers", "Hajduks",
                  "Bosnian Light Lancers", "Croatian Castle Spearmen", "Croatian Light Pikemen", "Croatian Spear Militia",
                  "Dinaric Archers", "Croatian Crossbow Militia", "Dalmatian Sailors")
               + [(P, "Kroaten", "hre"), (M, "Croat Axemen", "hungary")],
    "genoa": tz("genoa", "Genoese Arbalestiers", "Genoese Condotta Guard", "Genoese Marines", "Genoese Pavise Arbalestiers",
                "Archibugieri Arquebusiers", "Merchant Cavalry Militia", "Rotulari Swordsmen", "Signori Noble Cavalry",
                "Condotta Pikemen", "Pavesari Crossbowmen", "Condottieri Heavy Cavalry"),
    "florence": tz("florence", "Bargello Guard", "Florentine Citizen Pikemen", "Archibugieri Arquebusiers", "Italian Bodyguard",
                   "Rotulari Swordsmen", "Signori Noble Cavalry", "Sienese Handgunners", "Sienese Pavise Crossbowmen",
                   "Doppisoldi Longswordsmen", "Braccheschi Pikemen", "Pisan Archers", "Giavellottieri Skirmishers"),
    "naples": tz("naples", "Huissiers dArmes", "Scutiferi Cavalry", "Archibugieri Arquebusiers", "Italian Bodyguard",
                 "Rotulari Swordsmen", "Sforzeschi Knights", "Lanze Spezzate Cavalry", "Italian Lesser Knights",
                 "Schiopettieri Handgunners", "Guastatori Marauders", "Condotta Handgunners", "Italian Mounted Crossbowmen"),
    "papal": tz("papal_states", "Cohorta Pontifica Guard", "Pontifical Swiss Guard", "Archibugieri Arquebusiers",
                "Italian Bodyguard", "Rotulari Swordsmen", "Signori Noble Cavalry", "Braccheschi Targonieri Spearmen",
                "Bracceschi Knights", "Serragente Officers", "Ronconieri Militia", "Dismounted Armigeri"),
    "karaman": tz("karaman", "Fityan Braves", "Fityan Swordsmen", "Gonullu Assault Infantry", "Igdish Spearmen",
                  "Junior Kul Archers", "Junior Kul Horse Archers", "Karamanid Candar", "Mamluk Cavalry", "Senior Kul Guards",
                  "Senior Kul Lancers", "Thaqlah Axemen"),
    "tatars": tz("tatars", "Bey Heavy Horse Archers", "Dismounted Rus Boyars", "Kapi Kula Guard Spearmen", "Khan's Guard",
                 "Kishtim Slaves", "Mirza Lancers", "Nuker Horse Archers", "Ruthenian Spearmen", "Tatar Light Lancers",
                 "Tatar Light Spearmen", "Tribal Skirmishers", "Tatar Foot Archers", "Tatar Horse Archers",
                 "Mongol Heavy Archers", "Mongol Assault Infantry", "Mongol Arquebusiers", "Tatar Lancers"),
}
# candidates that re-model existing nations' units
SWAP_CAND = {
    "hungary": tz("hungary", "Armati Halberdiers", "Royal Banderium", "Baronial Banderium", "Hungarian Hussars",
                  "Hungarian Swordsmen", "Magyar Foot Archers", "Hungarian Crossbowmen", "Hungarian Pavise Crossbowmen",
                  "Castle Spearmen", "Militia Portalis", "Hungarian Crossbow Militia", "Clipeati Pavisers",
                  "Hungarian Spear Militia") + tz("austria", "Kosezi Axemen"),
    "serbia": tz("serbia", "Bastinik Heavy Swordsmen", "Dismounted Serbian Knights", "Serbian Halberdiers", "Vojvode Guards",
                 "Krajisnici", "Vlastelcic Macemen", "Serbian Bowmen", "Serbian Crossbowmen", "Serbian Spearmen",
                 "Vojnici Heavy Spearmen", "Serbian Knights", "Pronijar Cavalry", "Pronijar Horse Archers",
                 "Serbian Gusars", "Vitezi Heavy Horse Archers"),
    "bulgaria": tz("bulgaria", "Dvortsova Strazha Halberdiers", "Mechenostsi Swordsmen", "Zhelezoodezhdnitsi Heavy Macemen",
                   "Bulgarian Macemen", "Selyani Axemen", "Streltsi", "Bulgarian Infantry", "Samostreltsi Heavy Crossbowmen",
                   "Bulgarian Hooked Pikemen", "Kopienostsi Spearmen", "Strazha Spearmen", "Bolyars", "Pridvorni Retainers",
                   "Bulgarian Pronoiars", "Razuznavachi Light Horsemen"),
    "aragon": tz("trinacria", "Alabarderos Guardsmen", "Almogavar Archers", "Almogavar Long Spearmen", "Aragonese Peones",
                 "Catalan Crossbowmen", "Catalan Knights", "Domanial Men-at-arms", "Jinete Skirmishers", "Mesnaderos Horsemen",
                 "Mesnaderos Swordsmen", "Rodeleros Swordsmen") + tz("serbia", "Alforrats"),
    "sicily": tz("ragusa", "Council Guard", "Barabant Swordsmen", "Barabant Lancers", "Soldati Pikemen", "Ragusan Crossbowmen",
                 "Ragusan Patricians", "Ragusan City Militia", "ragusa Levy Halberdiers", "Croatian Light Pikemen"),
    "milan": tz("milan", "Provisionati Swordsmen", "Provisionati Targeteers", "Ronconieri Milanesi", "Merchant Cavalry Militia",
                "Rotulari Swordsmen", "Sforzeschi Knights", "Signori Noble Cavalry", "Famiglia Bodyguard"),
    "venice": tz("venice", "Arsenalotti Arbalestiers", "Excusati Guard", "Fanti da Mar", "Oltramarini",
                 "Venetian Colonial Archers", "Zaffones Cavalry", "Provisionati Pikemen", "Rotulari Swordsmen",
                 "Sforzeschi Knights", "Signori Noble Cavalry"),
    "lithuania": tz("tatars", "Lithuanian Boyars", "Lithuanian Heavy Spearmen"),
}

MISSING, SKIPPED, LOOKS = [], [], {}
GUN = re.compile(r"bullet|arquebus|gun|musket|pistol|hand_?cannon|culverin", re.I)
XBOW = re.compile(r"bolt|crossbow|arbalest|quarrel", re.I)


def role(r):
    """Slot role of a resolved unit: sword spear halberd pike ranged gun cav lance mranged (None = no slot)."""
    n, cat, proj = r["name"].lower(), r["category"], r["proj"]
    if cat == "cavalry":
        if proj not in ("no", "") and not re.search(r"lancer|knight", n):
            return "mranged"
        return "lance" if re.search(r"lancer|lance|knight|banderium|hussar|bolyar|boyar|candar", n) else "cav"
    if cat != "infantry":
        return None
    if proj not in ("no", ""):
        if GUN.search(proj) or GUN.search(n):
            return "gun"
        if re.search(r"javelin|skirmish|giavell|sulitasi|peltast", n) or "javelin" in proj:
            return None                                       # no javelin slot in the template
        return "ranged"
    if "pike" in r["attrs"] or re.search(r"\bpike|long spear|lancieri|fustasi|soldati", n):
        return "pike"
    if re.search(r"halberd|voulge|polearm|bill|ronc|alabard|glaive|dvortsova|oklopnici", n):
        return "halberd"
    if re.search(r"spear|kopie|strazha|targonieri|igdish|kapi kula", n):
        return "spear"
    return "sword"


def weight_of(r, pool):
    """0 light / 1 medium / 2 heavy: rank of armour+skill+shield among the same-role units of this nation."""
    same = sorted(sum(x["arm"]) for x in pool if x["_role"] == r["_role"])
    v = sum(r["arm"])
    if len(same) == 1:
        return 1 if r["klass"] != "light" else 0
    k = same.index(v) / (len(same) - 1)
    return 0 if k < 0.34 else (1 if k < 0.67 else 2)


def fill(nid, cands):
    pool = []
    for mod, unit, fac in cands:
        try:
            r = sources.resolve({"mod": mod, "unit": unit, "faction": fac})
        except KeyError as ex:
            MISSING.append(f"{nid}: {ex}"); continue
        r["_src"] = {"mod": mod, "unit": unit, "faction": fac}
        look = (mod, r["models"][0].lower(), r["tex_hash"])
        if LOOKS.setdefault(look, nid) != nid:                # one look per nation: the first nation (NATIONS order) keeps it
            SKIPPED.append(f"{nid}: {r['name']} (look taken by {LOOKS[look]})"); continue
        r["_role"] = role(r)
        if r["_role"]:
            pool.append(r)
    for r in pool:
        r["_w"] = weight_of(r, pool)
    used, slots = set(), []
    def pick(srole, w, exact):
        ok = lambda r: r["_role"] == srole or (srole == "ranged" and r["_role"] == "gun" and w > 0) \
            or (srole == "lance" and r["_role"] == "cav" and r["_w"] == 2) or (srole == "cav" and r["_role"] == "lance" and w < 2)
        c = [r for i, r in enumerate(pool) if i not in used and ok(r)]
        if exact:
            c = [r for r in c if r["_w"] == w]
        c.sort(key=lambda r: (r["_role"] != srole, abs(r["_w"] - w), pool.index(r)))   # exact role before substitutes
        return c[0] if c else None
    chosen = {}
    PRIO = {"lance": 0, "pike": 1, "halberd": 2, "mranged": 3, "spear": 4, "ranged": 5, "sword": 6, "cav": 7}
    order = sorted(range(len(SLOTS)), key=lambda i: (SLOTS[i][4], PRIO[SLOTS[i][2]], -SLOTS[i][3]))
    for pass_ in (1, 2):                    # 1: mandatory slots nearest weight, optional exact; 2: leftovers into empty slots
        for i in order:
            tier, slot, srole, w, opt = SLOTS[i]
            if i in chosen:
                continue
            r = pick(srole, w, opt and pass_ == 1) if (pass_ == 2 or not opt) else pick(srole, w, True)
            if r:
                used.add(pool.index(r)); chosen[i] = r
    for i, (tier, slot, srole, w, opt) in enumerate(SLOTS):
        r = chosen.get(i)
        slots.append({"tier": tier, "slot": slot, "src": r["_src"] if r else None, "keep_model": False,
                      "note": f"{r['name']} [{r['_role']}, w{r['_w']}]" if r else ""})
    left = [r["name"] for i, r in enumerate(pool) if i not in used]
    return slots, left


def existing_types(nid):
    edb = open(os.path.join(SD, "export_descr_buildings.txt"), encoding="latin-1").read()
    return sorted(set(re.findall(r'recruit_pool "([^"]+)"[^\r\n]*hidden_resource prot_%s\b' % nid, edb)))


def type_role(t):
    s = t.lower()
    w = 0 if "light" in s else (2 if re.search(r"heavy|elite|noble court", s) else 1)
    for k, rl in (("lancer", "lance"), ("mounted", "mranged"), ("horse", "cav"), ("noble court", "cav"), ("halberd", "halberd"),
                  ("pike", "pike"), ("spear", "spear"), ("crossbow", "ranged"), ("archer", "ranged"), ("sword", "sword")):
        if k in s:
            return rl, w
    return "sword", w


def swaps(nid, cands):
    pool = []
    for mod, unit, fac in cands:
        try:
            r = sources.resolve({"mod": mod, "unit": unit, "faction": fac})
        except KeyError as ex:
            MISSING.append(f"{nid}: {ex}"); continue
        r["_src"] = {"mod": mod, "unit": unit, "faction": fac}
        look = (mod, r["models"][0].lower(), r["tex_hash"])
        if LOOKS.setdefault(look, nid) != nid:                # one look per nation: the first nation (NATIONS order) keeps it
            SKIPPED.append(f"{nid}: {r['name']} (look taken by {LOOKS[look]})"); continue
        r["_role"] = role(r)
        if r["_role"] and r["_role"] != "gun":                # an existing bow/crossbow unit cannot become a gunner
            pool.append(r)
    for r in pool:
        r["_w"] = weight_of(r, pool)
    out, used = [], set()
    for t in existing_types(nid):
        rl, w = type_role(t)
        ranged_ok = lambda r: rl != "ranged" or bool(XBOW.search(r["proj"])) == ("crossbow" in t.lower())
        c = [r for i, r in enumerate(pool) if i not in used and r["_role"] == rl and ranged_ok(r)]
        c.sort(key=lambda r: (abs(r["_w"] - w), pool.index(r)))
        if c:
            used.add(pool.index(c[0]))
            out.append({"type": t, "src": c[0]["_src"], "note": f"{c[0]['name']} [{rl}, w{c[0]['_w']}]"})
    return out, [r["name"] for i, r in enumerate(pool) if i not in used]


def main(force):
    if os.path.exists(OUT) and not force:
        print("rosters.json exists; use --force to reseed"); return 1
    R, report = {}, []
    for n in rules.NATIONS:
        nid = n["id"]
        if n["kind"] == "realm":
            continue
        v = {"slots": [], "swaps": [], "regiment": []}
        if n["kind"] == "new":
            v["slots"], left = fill(nid, CAND[nid])
            report.append(f"{nid}: {sum(1 for s in v['slots'] if s['src'])} slots; unused: {', '.join(left) or '-'}")
        if n["kind"] == "swap":
            v["swaps"], left = swaps(nid, SWAP_CAND[nid])
            report.append(f"{nid}: {len(v['swaps'])} swaps of {len(existing_types(nid))}; unused: {', '.join(left) or '-'}")
        if n["regiment_faction"]:
            v["regiment"] = [{"kind": "pike", "src": {"mod": P, "unit": "Pikeniere", "faction": n["regiment_faction"]}},
                             {"kind": "musket", "src": {"mod": P, "unit": "Musketiere", "faction": n["regiment_faction"]}}]
        R[nid] = v
    json.dump({"nations": R}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    sys.exit(main("--force" in sys.argv))
