"""ME plan 2 (gun units): the 22 peoples of spec Part C and their model sources (DaC EDU types).
Pure data; every guns_* tool reads it. Spec: docs/features/2026-11-24-middle-earth-integration-design.md rev. 3, Part C."""

# key, display people, owning faction, arquebusier source, rifle source (None = no riflemen), name stem for units
PEOPLE = [
    ("gondor",   "Gondor",            "gondor",  "Gondor Archers",          "Guards of Osgiliath",   "Gondor"),
    ("lebennin", "Lebennin",          "gondor",  "Territorial Watchmen",    "Fountain Guard",        "Lebennin"),
    ("lamedon",  "Lamedon & Anfalas", "gondor",  "Blackroot Vale Archers",  "Ringlo House Guards",   "Lamedon"),
    ("amroth",   "Dol Amroth",        "amroth",  "Anorien Wardens",         "Ringlo Pikemen",        "Dol Amroth"),
    ("arthedain", "Arthedain",        "arnor",   "Dunedain Rangers",        "Annuminas Gateguards",  "Arthedain"),
    ("cardolan", "Cardolan",          "eriador", "Cardolan Sharpshooters",  None,                    "Cardolan"),
    ("eriador",  "Eriador",           "eriador", "Watchmen Bowguard",       None,                    "Eriador"),
    ("rohan",    "Rohan",             "rohan",   "Helmingas",               None,                    "Rohan"),
    ("dale",     "Dale",              "dale",    "Dalian Longbowmen",       None,                    "Dale"),
    ("dorwinion", "Dorwinion",        "thorns",  "Regent Bowguard",         "Moriquendi Protectors", "Dorwinion"),
    ("imladris", "Imladris",          "eldar",   "Amanyar Archers",         "Amanyar Pikes",         "Imladris"),
    ("lorien",   "Lothlorien",        "galadhrim",  "Lothlorien Marchwardens", "Galadhrim Pikes",       "Lorien"),
    ("woodland", "Woodland Realm",    "silvan",  "Woodland Sentinels",      None,                    "Woodland"),
    ("anduin",   "Anduin Vale",       "anduin",  "Woodman Trackers",        None,                    "Anduin"),
    ("rhun",     "Rhun",              "rhun",    "Loke-Rim Archers",        "Rhalkhun Dragonpikes",  "Rhun"),
    ("mordor",   "Mordor",            "uruks",   "Black Uruk Archers",      None,                    "Mordor"),
    ("isengard", "Isengard",          "yrch",    "Uruk-hai Crossbow",       "Uruk-hai Pikemen",      "Isengard"),
    ("moria",    "Moria",             "goblins", "Black Pit Archers",       None,                    "Moria"),
    ("gundabad", "Gundabad",          "ondonti", "Blackshield Archers",     None,                    "Gundabad"),
    ("bluecrag", "Blue-Crag",         "scros",   "Bows of Rath",            None,                    "Blue Crag"),
    ("noldor",   "Noldor",            "noldor", "Doross Archers",          "Eregion Pikemen",       "Noldor"),
    ("lindon",   "Lindon",            "lindon",  "Sindar Archers",          "Mithlond Nobles",       "Lindon"),
]
KINDS = ("crew", "arq", "rifle")
# peoples whose cannon crew is DaC's own goblin siege crew (spec Part C); everyone else crews with own cheap infantry
OWN_CREW = {"moria", "bluecrag"}
NO_GUNS = ("variags", "norgebor", "laconum", "alpenluin", "svart", "duergar", "harad", "dunland", "tanarukk", "rhudaur")


def people():
    return [dict(zip(("key", "people", "faction", "arq", "rifle", "stem"), p)) for p in PEOPLE]


def unit_specs():
    """[(people key, kind)] for every planned gun unit: 22 crews + 22 arquebusiers + 12 riflemen = 56."""
    out = []
    for p in people():
        out += [(p["key"], "crew"), (p["key"], "arq")] + ([(p["key"], "rifle")] if p["rifle"] else [])
    return out
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
