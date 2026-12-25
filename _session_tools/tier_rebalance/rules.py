"""Every number and name of the tier rebalance (spec docs/superpowers/specs/2026-12-07-tier-rebalance-design.md).

A unit's LEVEL = TIER_NUM[tier] + RUNG[home]. `home` is a faction id or one of the people ids
(eneidain, elves, dwarves, northmen) used for refugee / people / protectorate units of the Commonwealth.
"""
import math

TIER_NUM = {"volunteer": 0.5, "militia": 1, "prof": 2, "elite": 3, "royal": 4}
TIER_ORDER = ("militia", "prof", "elite", "royal")

ENEIDAIN = ("gondor", "arnor", "amroth", "adunaim")
ELVES = ("eldar", "noldor", "silvan", "galadhrim", "lindon")
DWARVES = ("norgebor", "laconum", "alpenluin", "svart", "duergar")
NORTHMEN = ("eriador", "rohan", "dale", "thorns", "anduin", "dunland", "dominion", "harad", "variags")
EVIL = ("forest", "undead", "ratswarm", "ratclans", "marshkin", "lizards", "saurians",      # horde split 2026-12-11:
        "ironbound", "marshknights", "drowned", "cairndead", "deadelves")                  # the families sit with their template

REALMS = ("numeriil", "sudmerigo")                   # 2026-12-18: armed with units the Commonwealth used to have


def _table(groups):
    return {name: value for value, names in groups for name in names}


RUNG = _table([
    (0.5, ("hell",)),
    (0, ("commonwealth", "tanarukk") + REALMS),
    (-0.5, ENEIDAIN + ELVES + DWARVES + ("yrch", "rhudaur", "eneidain", "elves", "dwarves")),
    (-1, ("rhun", "uruks", "scros", "europa", "imperium")),
    (-1.5, NORTHMEN + ("ondonti", "northmen")),
    (-2, ("goblins",)),
    (-2.5, EVIL),
])
SIZE = _table([
    (1.5, ("hell", "tanarukk")),                                                          # Swarm
    (1.3, ("ondonti", "goblins", "uruks", "scros", "yrch") + EVIL),                       # Horde
    (1.0, ("commonwealth", "rhudaur", "northmen") + NORTHMEN + REALMS),                            # Large
    (0.85, ENEIDAIN + ("rhun", "europa", "imperium", "eneidain")),                        # Standard
    (0.65, ELVES + DWARVES + ("elves", "dwarves")),                                       # Few
])

# protectorate nation id -> home; nations not listed are European and sit at Europa level
CW_NATIONS = {"kievan_rus", "pskov", "vladimir_suzdal", "lithuania", "hungary", "bohemia", "poland", "jerusalem"}
NATION_HOME = {"eneidain": "eneidain", "rohan": "rohan", "eriador": "eriador", "dale": "dale",
               "anduin": "anduin", "dorwinion": "thorns", "enedwaith": "dunland", "erebor": "dwarves",
               "khazad_dum": "dwarves", "imladris": "elves", "lorien": "elves", "woodland": "elves"}
NATION_HOME.update({n: "commonwealth" for n in CW_NATIONS})


def nation_home(nation_id):
    return NATION_HOME.get(nation_id, "europa")


# knightly orders: ord_<order>_<slot>
ORDER_SLOT_TIER = {"spear": "prof", "sword": "prof", "bow": "prof", "lcav": "prof", "gun": "prof",
                   "knights": "elite", "dism": "elite", "xbow": "elite", "twoh": "elite", "halb": "elite",
                   # the Warcraft orders' extra slots (2026-12-14)
                   "sxbow": "prof", "marines": "elite", "vanguard": "elite", "royalguard": "elite", "tyr": "elite",
                   "silverhand": "elite", "paladins": "elite"}
ROYAL_ORDERS = {"dawnguard", "hunters", "oathkeepers"}

# units no source gives a tier (spec: "Units with no tier anywhere")
FALLBACK_TIER = _table([
    ("militia", ("tw_sejm_levy_infantry", "tw_sejm_levy_archers", "tw_sejm_levy_patrolmen", "Breeland Militia Spawn",
                 "Goblin Orcs Mercs", "Mercenary Wardogs", "Mordor Archers Mercs", "Southron Spearmen Mercs2",
                 "Harad Archers Mercs2", "Easterling Clansmen Mercs2", "Mordor Orcs Crusade", "Mordor Archers Crusade",
                 "Mordor Archers Invasion", "Southron Spearmen Mercs", "Harad Archers Mercs", "Balchoth Horde Mercs",
                 "Easterling Archers Mercs", "Easterling Archers Mercs2", "Dol Amroth Arquebusiers")),
    ("prof", ("gun_dol_amroth_rifle", "Corsairs Mercs2", "me_desert_uruk_camel_riders", "Corsairs Mercs")),
    ("elite", ("Moria Orcs Mercs", "Scythed Chariot", "bt_rat_ogres", "bt_kroxigors")),   # big beasts: horde split 2026-12-11
    ("royal", ("Royal Guard BG", "Mounted Nazgul", "Black Numenorians1", "Black Numenorians2", "me_melkor_s_chosen")),
])
NEVER = {"Mordor Orcs Super"}
NOT_REFUGEE = {"Romanus Equites"}            # a Romanus unit that happens to carry the lore_northmen gate
HP_DROP_TYPES = set()                        # other ordinary multi-hit-point units the user confirms (Task 4 review)

MEN = {"volunteer": 80, "militia": 80, "prof": 60, "elite": 45, "royal": 40}
CAVALRY = 0.65
PRICE = {0.5: 200, 1: 300, 1.5: 550, 2: 1000, 2.5: 1700, 3: 3000, 3.5: 4200, 4: 6000, 4.5: 8000}
POOL_START = {"volunteer": 2, "militia": 2, "prof": 1, "elite": 1, "royal": 0}
POOL_GAIN = {"volunteer": 0.5, "militia": 0.5, "prof": 0.25, "elite": 0.1, "royal": 0.05}
POOL_MAX = {"prof": 3, "elite": 2, "royal": 1}

REL_N = {"militia": 20, "prof": 35, "elite": 65, "royal": 80}
CHAIN_START = {"barracks": [1, 2, 3, 4], "castle_barracks": [1, 2, 3, 4], "missiles": [0, 1, 2, 3],
               "equestrian": [0, 1, 2, 3]}          # first level index per tier: militia, prof, elite, royal
CW_GATES = {"militia": ["cw_mil"], "prof": ["region_full", "region_noncap"], "elite": ["region_full", "region_cap"],
            "royal": ["region_full", "region_cap"]}


def half_up(x):
    return int(math.floor(x + 0.5 + 1e-9))


def men(tier, size_mult, cavalry):
    n = MEN[tier] * size_mult
    return half_up(n * CAVALRY if cavalry else n)


def price(level):
    if level <= 0:
        return 150
    return PRICE[min(4.5, level)]


# user 2026-12-08: training decides the tier (where a unit unlocks), social status decides the pool (how many,
# how fast they come back): (start, refill per turn, max) before the building-level step and the size factor
SOCIAL_POOL = {"slave": (2, 0.6, 5), "peasant": (2, 0.5, 4), "citizen": (2, 0.4, 4),
               "sellsword": (1, 0.25, 3), "soldier": (1, 0.25, 3), "noble": (1, 0.1, 2)}
SOCIAL_GROWS = {"slave", "peasant", "citizen"}      # their max grows +1 per building level above the first, as militia did


def pool_for(row, step):
    """the pool of a table row: by its social tag when it carries one (derived rows), else by its tier"""
    so = row.get("social")
    if so not in SOCIAL_POOL:
        return pool(row["tier"], row["size"], step)
    up = min(max(step, 0), 2)
    start, gain, mx = SOCIAL_POOL[so]
    return start, round(gain * row["size"] * (1 + 0.1 * up), 3), mx + (up if so in SOCIAL_GROWS else 0)


def pool(tier, size_mult, step):
    """(start, refill per turn, max) of a recruit line `step` building levels above the unit's first level"""
    up = min(max(step, 0), 2)
    gain = round(POOL_GAIN[tier] * size_mult * (1 + 0.1 * up), 3)
    mx = 4 + up if tier in ("volunteer", "militia") else POOL_MAX[tier]
    return POOL_START[tier], gain, mx
