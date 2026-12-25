"""The kinds, chains, units and texts of the outposts. Data only; edb.py and art.py build from it."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cw_tiers

CW = "commonwealth"
# kind: (upkeep a turn, recruitment slots). Upkeep cut to a third by the user 2026-12-21 (was 500, 1000 and the Keep's 200-800);
# all but the fortress free since 2026-12-23 (were 170, 330)
MARKERS = {"village": (0, 1), "foundry": (0, 4), "inn": (0, 1), "manor": (0, 1), "monastery": (0, 4), "muster": (0, 4)}
# the Keep's upkeep in the source lines -> what we pay
KEEP_UPKEEP = {200: 70, 300: 100, 400: 130, 600: 200, 800: 270}
ORDER_BONUS = 3       # law_bonus of every open outpost, so that a modest garrison keeps it calm

_militia = {s: [t for t, v in cw_tiers.T.items() if v[0] == s and v[2] == "militia"] for s in ("polonus", "romanus", "burgher")}
# kind -> school -> EDU types (user 2026-12-18): 1 of each at most, a new one every 3 years, the school is the only condition
RECRUITS = {
    "village": dict(_militia, britonus=["British Swordsmen of Empire", "British Halberdmen", "British Empire archers",
                                        "British Handgunners", "British Swordsmen of Empire mounted"]),
    "inn": {"romanus": ["Roman legion", "Hastati Bowmen"],
            "burgher": ["Swordsmen of Empire Hv", "Ostland spearman", "Burgher City Handguns", "Swordsmen of Empire mounted Hv"]},
    "manor": {"polonus": ["Dismounted Polish Nobles", "Noble Spearmen", "Luchniki", "Polish Nobles"],
              "romanus": ["Romanus Equites"], "britonus": ["Greystokes Cuirassers"], "burgher": ["Reiksguard", "dismounted Reiksguard"]},
}

# new chain: (source chain, {source level: new level}, kind whose marker it needs | "fortress")
_smith = "leather_tanner blacksmith armourer heavy_armourer plate_armourer gothic_armourer".split()
COPIES = {
    "village_farms": ("hinterland_farms", {"farms": "v_farms_1", "farms+1": "v_farms_2", "farms+2": "v_farms_3", "farms+3": "v_farms_4"}, "village"),
    "village_mines": ("hinterland_mines", {"mines": "v_mines_1", "mines+1": "v_mines_2"}, "village"),
    "village_logging": ("logging_camp", {"logging_camp": "v_logging"}, "village"),
    "foundry_siege": ("siege", {x: "f_" + x for x in ("ballista_range", "catapult_range", "siege_works")}, "foundry"),
    "foundry_cannon": ("cannon", {x: "f_" + x for x in ("gunsmith", "cannon_maker", "cannon_foundry")}, "foundry"),
    "inn_house": ("taverns", {x: "i_" + x for x in ("brothel", "inn", "tavern", "coaching_house", "pleasure_palace")}, "inn"),
    "monastery_temple": ("temple_polish", {"polish_altar": "t_altar", "polish_sanctuary": "t_sanctuary", "polish_temple": "t_temple"}, "monastery"),
    "fortress_smith": ("castle_smith", {"c_" + x: "fs_" + x for x in _smith}, "fortress"),
    "fortress_tower": ("castle_tower", {"c_" + x: "fs_" + x for x in ("ballista_towers", "cannon_towers")}, "fortress"),
}
# level: (cost, turns, happiness)
MANOR = {"m_hamlet": (1000, 2, 1), "m_manor": (4000, 4, 2), "m_palace_complex": (10000, 6, 3)}
KEEP = {"keep_wooden": (1500, 3), "keep_castle": (3500, 4), "keep_fortress": (7000, 5), "keep_citadel": (12000, 6)}
# artillery workshop -> the Keep level whose protectorate cannon it takes over
KEEP_GUNS = {"ballista_range": "keep_castle", "catapult_range": "keep_fortress", "siege_works": "keep_citadel"}

# names and texts of what is not a copy: level -> (name, description, short)
TEXTS = {
    "open_outpost": ("Open Ground", "An open place without walls. Nothing is built here but what the place was raised for.", "An open place without walls."),
    "outpost_village_site": ("Village", "A farming village. Farms, mines and a logging camp can be raised here. It pays 200 florins of rent a turn, less for every further village in the province, and pays back the upkeep of five militia units quartered in it and raises a few militia of the province's school.",
                             "Pays rent and the upkeep of 5 militia units."),
    "outpost_foundry_site": ("Foundry", "Furnaces, timber yards and proving grounds. The Commonwealth's siege engines and cannon are made in foundries and nowhere else; a workshop captured in a city makes us none. All but the lightest pieces need the whole region in our hands.",
                             "The only place that makes artillery."),
    "outpost_inn_site": ("Inn", "A great roadside inn. The best inn of a province earns a share of the main town's trade, 20% to 50% by the level of the house. It pays back the upkeep of ten professional units quartered here, and the companies under its roof, legions and knightly orders excepted, fill their ranks again, faster as the house grows.",
                         "Earns from trade, pays back the upkeep of 10 professional units and refills troops."),
    "outpost_manor_site": ("Noble Manor", "The seat of a noble house. The best manor of a province collects 100 to 300 florins a turn from every village there, by the level of the seat. It pays back the upkeep of ten noble units quartered here, and the companies on its land, legions and knightly orders excepted, fill their ranks again, faster as the seat grows.",
                           "Collects rent from villages, pays back the upkeep of 10 noble units and refills troops."),
    "outpost_monastery_site": ("Monastery", "Brothers of the knightly orders live and pray here. The companies of every order can be retrained in a monastery.",
                               "Knightly orders are retrained here."),
    "outpost_muster_site": ("Mustering Grounds", "Tents, drill fields and the eagles of old legions. A whole army of the province's school can be trained here from the recruitment pools of all our cities (Army window, Train an army). Legions are retrained here, and the Sejm's legion gathers here when one is granted.",
                            "Trains whole armies from our cities' pools; legions retrain and gather here."),
    "m_hamlet": ("Hamlet", "Cottages around a lord's house. Companies quartered here, legions and knightly orders excepted, regain 2% of their men every turn.", "Refills troops by 2% a turn."),
    "m_manor": ("Manor", "A walled garden, stables and a proper hall. Companies quartered here, legions and knightly orders excepted, regain 5% of their men every turn.", "Refills troops by 5% a turn."),
    "m_palace_complex": ("Palace Complex", "Wings, courts and parks fit for a prince. Companies quartered here, legions and knightly orders excepted, regain 10% of their men every turn.", "Refills troops by 10% a turn."),
}
CHAIN_NAMES = {"outpost_open": "Outpost", "outpost_village": "Village", "outpost_foundry": "Foundry", "outpost_inn": "Inn",
               "outpost_manor": "Noble Manor", "outpost_monastery": "Monastery", "outpost_muster": "Mustering Grounds",
               "village_farms": "Farms", "village_mines": "Mines", "village_logging": "Logging Camp", "foundry_siege": "Siege Workshops", "foundry_cannon": "Cannon Workshops",
               "inn_house": "Inns", "manor_house": "Manor", "monastery_temple": "Temple", "fortress_smith": "Smiths", "fortress_tower": "Towers"}
# the refill of the inn line, told in its texts
INN_REFILL = {"i_brothel": 2, "i_inn": 2, "i_tavern": 5, "i_coaching_house": 5, "i_pleasure_palace": 10}
LOGGING_PAY = 100      # florins a turn from a village's logging camp (user 2026-12-21)
PICTURES = {"m_hamlet": "town_hall", "m_manor": "council_chambers", "m_palace_complex": "mayors_palace"}   # markers: montesa_encampment


def sources():
    """new level -> the level it copies"""
    return {new: old for _, lv, _ in COPIES.values() for old, new in lv.items()}
