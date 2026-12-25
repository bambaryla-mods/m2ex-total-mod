"""A first guess at every SS6.3 unit's tags, for the unit viewer to show ticked (2026-12-07).

The user fills the tags in the viewer (config/tags.json there); this writes config/tag_prefill.json next to it,
so a right guess needs no click. Changes no game file.

    python tag_prefill.py            what would be written, with the nation guesses by source
    python tag_prefill.py --apply    write <viewer>/config/tag_prefill.json

Tags (the user's lists of 2026-12-07): armour, helmet (really judged from the model: here only a guess from the
armour number's rank inside the unit's faction, on a western or an eastern ladder), social, training kind and
training level (from the tier mark and words in the name), homeland (table by nation and faction), species and
nation (faction, Commonwealth school, regional nation, and the people named in the unit's
name, then its short description, then its long one).

Since 2026-12-08 the units the user filled teach the rest (the user: "extrapolate"):
  - a unit with at least one pick keeps the guesses it was filled against, for good (`freeze`): its unclicked rows
    count as accepted, so they must not move when the rules do;
  - armour and helmet, per armour-level model: a model the user tagged on another unit, else what Claude saw on a
    render of the model (tag_visual.json, keyed by model entry); "unsure" ones are listed for the viewer to flag;
  - homeland: what the user gave most units of the nation, or of the faction (`learn_homeland`);
  - social class and training level: per-species defaults read off the user's picks (see `social`,
    `training_level`); trolls and their like are the nation "Big Beast".
"""
import datetime, json, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tier_rebalance import edu as E, table as T

TOOLKIT = T.TOOLKIT
OUT = os.path.join(TOOLKIT, "config", "tag_prefill.json")
PICKS = os.path.join(TOOLKIT, "config", "tags.json")
VISUAL = os.path.join(HERE, "tag_visual.json")
GROUPS = ("armour", "helmet", "social", "kind", "level", "homeland", "species", "nation")

# ---------------------------------------------------------------------------------------------- species, nation
SPECIES_OF_HOME = {
    "commonwealth": "commonwealth", "numeriil": "commonwealth", "sudmerigo": "commonwealth",
    "europa": "europeans", "imperium": "europeans",
    "gondor": "eneidain", "amroth": "eneidain", "arnor": "eneidain", "adunaim": "eneidain", "eneidain": "eneidain",
    "northmen": "northmen", "rohan": "northmen", "dale": "northmen", "eriador": "northmen", "dunland": "northmen",
    "anduin": "northmen", "dominion": "northmen", "thorns": "northmen",
    "rhudaur": "eneidain",        # user 2026-12-07: northmen by blood, eneidain for the statistics
    "rhun": "easterlings", "harad": "easterlings", "variags": "easterlings",
    "noldor": "elves", "galadhrim": "elves", "lindon": "elves", "silvan": "elves", "eldar": "elves", "elves": "elves",
    "norgebor": "dwarves", "alpenluin": "dwarves", "laconum": "dwarves", "duergar": "dwarves", "svart": "dwarves",
    "dwarves": "dwarves",
    "uruks": "orcs", "goblins": "orcs", "yrch": "orcs", "scros": "orcs", "tanarukk": "orcs", "ondonti": "orcs",
    "undead": "undead", "forest": "beastmen", "hell": "daemons",
}
NATION_OF_HOME = {
    "commonwealth": "Commonwealth", "numeriil": "Numeriil", "sudmerigo": "Sudmerigo", "europa": "Europa", "imperium": "Imperium",
    "gondor": "Gondor", "amroth": "Dol Amroth", "arnor": "Arnor", "adunaim": "Adunaim", "eneidain": "Eneidain",
    "northmen": "Northmen", "rohan": "Rohan", "dale": "Dale", "eriador": "Eriador", "dunland": "Dunland",
    "anduin": "Anduin Vale", "rhudaur": "Rhudaur", "dominion": "Angmar", "thorns": "Thornland",
    "rhun": "Rhun", "harad": "Harad", "variags": "Variags",
    "noldor": "Noldor", "galadhrim": "Galadhrim", "lindon": "Lindon", "silvan": "Silvan", "eldar": "Eldar",
    "elves": "Elves",
    "norgebor": "Norgebor", "alpenluin": "Altishar", "laconum": "Lacon-Um", "duergar": "Duergar",
    "svart": "Svartalfar", "dwarves": "Dwarves",
    "uruks": "Uruks", "goblins": "Goblins", "yrch": "Yrch", "scros": "Scros", "tanarukk": "Tanarukk",
    "ondonti": "Gundabad Orcs",
    "undead": "Undead", "forest": "Beastmen", "hell": "Hell",
}
SCHOOL_NATION = {"polonus": "Polish", "romanus": "Roman", "burgher": "Burgher", "british": "British"}
# Middle-earth subregions: the nation's own name (other subregions use the viewer's label, "Aragonese")
REGION_NATION = {"amroth": "Dol Amroth", "anduin": "Anduin Vale", "arthedain": "Arnor", "cardolan": "Cardolan",
                 "dale": "Dale", "enedwaith": "Enedwaith", "eriador": "Eriador", "lorien": "Galadhrim",
                 "gondor": "Gondor", "imladris": "Eldar", "erebor": "Norgebor", "khazad_dum": "Lacon-Um",
                 "lamedon": "Lamedon", "lebennin": "Lebennin", "rohan": "Rohan", "dorwinion": "Thornland",
                 "woodland": "Silvan", "ondonti_rem": "Ondonti Remnant"}
# regional nations that are another species than the faction that fields them
REGION_SPECIES = {"ondonti_rem": "northmen"}      # user 2026-12-07: the remnant is men, the Ondonti faction is orcs
# descriptions are read for a people only here: elsewhere they name other peoples in passing ("mixed company of
# Gondor Levy Swordsmen, Lebennin Swordsmen", "south west of old Cardolan")
TEXT_SPECIES = ("orcs",)

# peoples named in text. (nation, species, words, where): words are matched on whole words of the text with accents
# dropped and hyphens read as spaces. "sub" = a people inside a faction: it beats the faction's own name and is
# also looked for in the descriptions; "top" = a faction-level name, looked for in names only.
_P = [
    # user 2026-12-08: the Scros' big ones, "as in * of Rath", and the three Iron units; "Rath Warg Warriors are
    # snaga"; "yes crag ravagers are snaga". Kind "name": read from a unit's name only (every Scros description
    # speaks "of Rath").
    ("Rath", "orcs", r"of rath|iron (?:axes|berserkers|javelin throwers)", "name"),
    ("Snaga", "orcs", r"rath warg warriors|crag ravagers", "name"),
    ("Snow Orcs", "orcs", r"snow (?:orc|uruk)s?", "sub"),
    ("Pale Orcs", "orcs", r"pale (?:orc|uruk)s?", "sub"),
    ("Black Uruks", "orcs", r"black uruks?", "sub"),
    ("Orc-Men", "orcs", r"orc m[ae]n", "sub"),
    ("Mountain Orcs", "orcs", r"mountain orcs?", "sub"),
    ("Snaga", "orcs", r"snagas?", "sub"),
    ("Tanarukk", "orcs", r"tanarukks?", "sub"),
    ("Gundabad Orcs", "orcs", r"gundabad", "sub"),
    ("Moria Orcs", "orcs", r"moria", "sub"),
    ("Mordor Orcs", "orcs", r"mordor", "sub"),
    ("Yrch", "orcs", r"yrch|uruk hai", "sub"),
    ("Lossarnach", "eneidain", r"lossarnach", "sub"),
    ("Pelargir", "eneidain", r"pelargir", "sub"),
    ("Ithilien", "eneidain", r"ithilien", "sub"),
    ("Pinnath Gelin", "eneidain", r"pinnath gelin", "sub"),
    ("Anfalas", "eneidain", r"anfalas", "sub"),
    ("Blackroot Vale", "eneidain", r"blackroot", "sub"),
    ("Lamedon", "eneidain", r"lamedon", "sub"),
    ("Lebennin", "eneidain", r"lebennin", "sub"),
    ("Beornings", "northmen", r"beornings?", "sub"),
    ("Woodmen", "northmen", r"woodm[ae]n", "sub"),
    ("Éothéod", "northmen", r"eotheod", "sub"),
    ("Cardolan", "northmen", r"cardolan", "sub"),
    ("Bree", "northmen", r"bree(?:land)?", "sub"),
    ("Balchoth", "easterlings", r"balchoth", "sub"),
    ("Moriquendi", "elves", r"moriquendi|avari", "top"),
    ("Polish", "commonwealth", r"polonus", "top"),
    ("Roman", "commonwealth", r"romanus", "top"),
    ("British", "commonwealth", r"britonus", "top"),
    ("Burgher", "commonwealth", r"burgensis|burghers?", "top"),
    ("Dol Amroth", "eneidain", r"dol amroth|amrothian|swan knights?", "top"),
    ("Gondor", "eneidain", r"gondor(?:ian)?", "top"),
    ("Arnor", "eneidain", r"arnor(?:ian)?", "top"),
    ("Adunaim", "eneidain", r"adunaim", "top"),
    ("Rohan", "northmen", r"rohan|rohirrim|rohirric|eorlings?|eored", "top"),
    ("Dale", "northmen", r"dale|dalish|dalesmen", "top"),
    ("Eriador", "northmen", r"eriador(?:ian)?", "top"),
    ("Dunland", "northmen", r"dunland|dunlendings?|dunhird", "top"),
    ("Enedwaith", "northmen", r"enedwaith", "top"),
    ("Anduin Vale", "northmen", r"anduin", "top"),
    ("Rhudaur", "eneidain", r"rhudaur", "top"),
    ("Angmar", "northmen", r"angmar(?:im)?", "top"),
    ("Harad", "easterlings", r"harad(?:rim)?|southrons?", "top"),
    ("Umbar", "easterlings", r"umbar|corsairs?", "top"),
    ("Variags", "easterlings", r"khand|variags?", "top"),
    ("Rhun", "easterlings", r"rhun|easterlings?", "top"),
    ("Noldor", "elves", r"noldor", "top"),
    ("Galadhrim", "elves", r"galadhrim|lorien", "top"),
    ("Lindon", "elves", r"lindon", "top"),
    ("Eldar", "elves", r"eldar(?:inwe)?", "top"),
    ("Silvan", "elves", r"sindar|nandor|silvan", "top"),
    ("Norgebor", "dwarves", r"norgebor|erebor", "top"),
    ("Altishar", "dwarves", r"altishar", "top"),
    ("Lacon-Um", "dwarves", r"lacon um", "top"),
    ("Duergar", "dwarves", r"duergar|dourhands?", "top"),
    ("Svartalfar", "dwarves", r"svartalf(?:ar)?", "top"),
    ("Goblins", "orcs", r"goblins?", "top"),
    ("Uruks", "orcs", r"uruks?", "top"),
    ("Draugr", "undead", r"draugr", "top"),
    ("Tomb", "undead", r"tomb", "top"),
    ("Wreck", "undead", r"wreck", "top"),
]
PEOPLES = [(n, s, re.compile(r"(?<![a-z])(?:%s)(?![a-z])" % w), kind) for n, s, w, kind in _P]
# the Uruks faction's units that are plain "Orc ...": Mordor's rank and file
_MORDOR_ORC = re.compile(r"(?<![a-z])orcs?(?![a-z])")


def norm(text):
    """lower case, accents dropped, hyphens/underscores/line marks read as spaces"""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower().replace("\\n", " ")
    return re.sub(r"[-_\s]+", " ", text).strip()


def _in_name(text, home="", species=""):
    """the people a name carries: (nation, species) or None. ``species`` set = only peoples of that species."""
    text = norm(text)
    hits = [(m.start(), i, n, s, kind) for i, (n, s, rx, kind) in enumerate(PEOPLES)
            for m in [rx.search(text)] if m and (not species or s == species)]
    subs = [h for h in hits if h[4] in ("sub", "name")]
    if subs:
        return min(subs, key=lambda h: h[1])[2:4]              # the first on the list
    if hits:
        return min(hits)[2:4]                                  # the one named first in the text
    if home == "uruks" and _MORDOR_ORC.search(text) and species in ("", "orcs"):
        return "Mordor Orcs", "orcs"
    return None


def _in_text(text, species):
    """the people of this species a description names most (the first on the list on a tie), or None"""
    text = norm(text)
    best = None
    for i, (n, s, rx, kind) in enumerate(PEOPLES):
        if kind == "sub" and s == species:
            k = len(rx.findall(text))
            if k and (best is None or k > best[0]):
                best = (k, n)
    return best and best[1]


# the user's picks of 2026-12-08: trolls, minotaurs and daedroths are one nation whatever faction fields them (the
# species stays the faction's); Harad's troll-men another
_MONSTER = r"trolls?|minotaurs?|daedroths?|ogres?|giants?"
_TROLL_MEN = r"troll m[ae]n"


def monster(name):
    """a troll or its like (not the men named after them: troll-men, troll-slayers)"""
    return _has(_MONSTER, name) and not _has(_TROLL_MEN + r"|(?:%s) (?:slayers?|hunters?|killers?)" % _MONSTER, name)


def people(name, short="", long="", type_="", home="", region="", school="", regional=False, labels=None):
    """(species, nation, where the nation came from)"""
    species = SPECIES_OF_HOME.get(home, "northmen")
    if type_.startswith("ord_"):
        return "commonwealth", "Knightly Orders", "knightly order"
    if monster(name):
        return species, "Big Beast", "monster"
    if _has(_TROLL_MEN, name):
        return species, "Big Dudes", "monster"
    if school in SCHOOL_NATION and home == "commonwealth":
        return "commonwealth", SCHOOL_NATION[school], "Commonwealth school"
    if regional and region:
        return (REGION_SPECIES.get(region, species),
                REGION_NATION.get(region) or (labels or {}).get(region) or region, "regional nation")
    hit = _in_name(name, home)
    if hit:
        return hit[1], hit[0], "name"
    if region in REGION_NATION:
        return species, REGION_NATION[region], "home region"
    for text, where in ((short, "short description"), (long, "long description")):
        nation = species in TEXT_SPECIES and _in_text(text, species)
        if nation:
            return species, nation, where
    hit = _in_name(type_, home, species)
    if hit:
        return species, hit[0], "type name"
    return species, NATION_OF_HOME.get(home, "Northmen"), "faction"


# ------------------------------------------------------------------------------------------------------ armour
# (armour, upper edge of the share of the faction's units with a lower armour number)
LADDER_WEST = (("none", 0.10), ("leather", 0.30), ("chainmail", 0.60), ("halfplate", 0.80), ("plate", 0.94),
               ("advplate", 9))
LADDER_EAST = (("none", 0.10), ("leather", 0.30), ("chainmail", 0.50), ("scaled", 0.70), ("lamellar", 0.90),
               ("plate", 9))
EAST_NATIONS = {"Tatar", "Kipchak", "Khwarazmian", "Volga Bulgar", "Karamanid", "Byzantine", "Georgian", "Cilician",
                "Almohadi", "Kievan", "Vladimir", "Pskovian"}
MIN_GROUP = 8


def armour_shares(arm, group):
    """{unit: share of its group (its faction) with a lower armour number, 0..1}; a group of fewer than MIN_GROUP
    units is ranked against all units instead. Equal armour = equal share."""
    pools = {}
    for t, g in group.items():
        pools.setdefault(g, []).append(arm[t])
    everyone = list(arm.values())
    out = {}
    for t, g in group.items():
        pool = pools[g] if len(pools[g]) >= MIN_GROUP else everyone
        out[t] = sum(1 for a in pool if a < arm[t]) / (len(pool) - 1) if len(pool) > 1 else 0.5
    return out


def eastern(species, nation):
    """scale and lamellar instead of half plate and plate"""
    return species == "easterlings" or nation in EAST_NATIONS


def armour(share, arm, eastern=False):
    if arm <= 0:
        return "none"
    return next(a for a, edge in (LADDER_EAST if eastern else LADDER_WEST) if share < edge)


HELMET_OF = {"none": "none", "leather": "cap", "chainmail": "half", "scaled": "half", "lamellar": "half",
             "halfplate": "full", "plate": "full", "advplate": "advanced"}


def helmet(armour_):
    return HELMET_OF[armour_]


# --------------------------------------------------------------------------------------------- social, training
def _has(words, name):
    return re.search(r"(?<![a-z])(?:%s)(?![a-z])" % words, norm(name)) is not None


_SLAVE = r"thralls?|slaves?"
_SELLSWORD = r"mercenar(?:y|ies)|sellswords?|mercs\d?"
_PEASANT = (r"peasants?|lev(?:y|ies)|farmhands?|herdsmen|herders|labourers|lumbermen|woodcutters|fishermen|"
            r"beekeepers|woodsmen|rabble")
_NOBLE = r"knights?|nobles?|royal|lords?|earls?|household|paladins?"
_UNTRAINED = r"peasants?|lev(?:y|ies)|thralls?|slaves?|rabble|herd|mob"
_GUARD = r"[a-z]*guards?|guardians?|household"
_VETERAN = r"veterans?"
_RECRUIT = r"recruits?|volunteers?"


# whose militia are peasants and not citizens (the user's picks of 2026-12-08: Dale, Dunland, Anduin, Harad; of
# the Europeans only Europa's own, the Imperium's stayed citizens)
PEASANT_MILITIA_SPECIES = ("northmen", "easterlings")
PEASANT_MILITIA_HOMES = ("europa",)


# orcs (user 2026-12-08): Snaga are always slaves, the ordinary orc is a professional, the big ones the goblins and
# their like call Uruks are the nobles, and so are the Ondonti's Pale Orcs
ORC_SLAVES = ("Snaga",)
ORC_NOBLES = ("Pale Orcs", "Rath")
ORC_BIG_ONES = "Uruks"              # nobles wherever they are a caste, not in the Uruks' own faction
MILITIA_BY_ARMOUR = {"none": "peasant", "leather": "citizen"}


# user 2026-12-08: "for protectorates let's make it so LIGHT are peasant militia, medium are soldier professional
# and heavy are noble professional": (social class, training kind) by the weight in a regional nation unit's name
PROTECTORATE_WEIGHT = {"light": ("peasant", "militia"), "medium": ("soldier", "professional"),
                       "heavy": ("noble", "professional")}


def protectorate_weight(name):
    """(social class, training kind) of a protectorate unit named Light / Medium / Heavy, else None"""
    return next((pair for word, pair in PROTECTORATE_WEIGHT.items() if _has(word, name)), None)


def militia_by_armour(worn):
    """a first guess at the class of a regional militia unit, for the user's manual pass"""
    return MILITIA_BY_ARMOUR.get(worn, "soldier")


def social(tier, name, species="", cavalry=False, type_="", home="", nation=""):
    both = name + " " + type_
    if _has(_SLAVE, name) or species == "undead" or monster(name):   # brainless golems; trolls are beasts
        return "slave"
    if species == "orcs":
        if nation in ORC_SLAVES:
            return "slave"
        big = nation in ORC_NOBLES or (nation == ORC_BIG_ONES and home != "uruks")
        return "noble" if big or tier == "royal" else "soldier"
    if _has(_SELLSWORD, both):
        return "sellsword"
    if tier == "royal":
        return "noble"
    if tier == "elite":
        return "noble" if cavalry or _has(_NOBLE, name) else "soldier"
    if _has(_PEASANT, name):
        return "peasant"
    if tier == "prof":
        return "soldier"
    return "peasant" if species in PEASANT_MILITIA_SPECIES or home in PEASANT_MILITIA_HOMES else "citizen"


def training_kind(tier, name, species=""):
    """none / militia / professional / oldguard: what sort of body the unit is"""
    if species == "undead":         # user 2026-12-08: "all undead are slave with militia training of various levels"
        return "militia"
    if tier == "royal":
        return "oldguard"
    if tier == "elite":
        return "oldguard" if _has(_GUARD, name) else "professional"
    if tier == "prof":
        return "professional"
    return "none" if _has(_UNTRAINED, name) and not _has(_VETERAN, name) else "militia"


# whose militia count as trained (the user's picks of 2026-12-08: Adunaim, Arnor, Dol Amroth and the dwarves)
TRAINED_MILITIA_SPECIES = ("eneidain", "dwarves")


def training_level(tier, name, species=""):
    """none / recruit / professional / veteran / elite: how seasoned it is"""
    if tier == "royal":
        return "elite"
    if tier == "elite" or _has(_VETERAN, name):
        return "veteran"
    if tier == "prof":
        return "recruit" if _has(_RECRUIT, name) else "professional"
    if _has(_UNTRAINED, name) and species != "undead":
        return "none"
    return "professional" if species in TRAINED_MILITIA_SPECIES else "recruit"


# ---------------------------------------------------------------------------------------------------- homeland
NATION_HOMELAND = {
    "Polish": "grasslands", "British": "coast", "Roman": "hills", "Burgher": "riverside",
    "Dol Amroth": "coast", "Lebennin": "riverside", "Pelargir": "coast", "Lossarnach": "rural", "Lamedon": "hills",
    "Ithilien": "forest", "Pinnath Gelin": "hills", "Anfalas": "coast", "Blackroot Vale": "mountains",
    "Beornings": "forest", "Woodmen": "forest", "Éothéod": "grasslands", "Cardolan": "hills", "Bree": "rural",
    "Enedwaith": "hills", "Umbar": "coast", "Balchoth": "steppes", "Moriquendi": "forest",
    "Tomb": "desert", "Draugr": "coast", "Wreck": "coast",
    # regional nations (the viewer's labels)
    "Norse": "coast", "Danish": "coast", "Scottish": "hills", "Tatar": "steppes", "Kipchak": "steppes",
    "Khwarazmian": "steppes", "Volga Bulgar": "steppes", "Almohadi": "desert", "Outremer": "desert",
    "Karamanid": "hills", "Cilician": "mountains", "Georgian": "mountains", "Venetian": "coast", "Genoese": "coast",
    "Portuguese": "coast", "Sicilian": "coast", "Neapolitan": "coast", "Byzantine": "coast", "Croatian": "coast",
    "Albanian": "mountains", "Bosnian": "mountains", "Vlach": "mountains", "Austrian": "mountains",
    "Serbian": "hills", "Bulgarian": "hills", "Romanian": "hills", "Bavarian": "hills", "Bohemian": "hills",
    "Castilian": "hills", "Aragonese": "hills", "Florentine": "hills", "Papal": "hills",
    "Hungarian": "grasslands", "Kievan": "grasslands", "Lithuanian": "forest", "Pskovian": "forest",
    "Vladimir": "forest", "Cascadian": "forest", "Milanese": "riverside",
}
HOME_HOMELAND = {
    "commonwealth": "rural", "numeriil": "riverside", "sudmerigo": "coast", "europa": "rural", "imperium": "rural",
    "gondor": "grasslands", "amroth": "coast", "arnor": "hills", "adunaim": "coast", "eneidain": "grasslands",
    "northmen": "rural", "rohan": "grasslands", "dale": "riverside", "eriador": "rural", "dunland": "hills",
    "anduin": "riverside", "rhudaur": "hills", "dominion": "mountains", "thorns": "riverside",
    "rhun": "steppes", "harad": "desert", "variags": "steppes",
    "noldor": "hills", "galadhrim": "forest", "lindon": "coast", "silvan": "forest", "eldar": "mountains",
    "elves": "forest",
    "norgebor": "mountains", "alpenluin": "mountains", "laconum": "mountains", "duergar": "mountains",
    "svart": "mountains", "dwarves": "mountains",
    # the orc factions by where they start on OUR map (user 2026-12-08: "you leaned too much into Tolkien lore
    # instead of ours"): goblins = south India, ondonti = the Kazakh steppe, scros = mountains (all three the user's
    # word); uruks = north-east America and yrch = the Mississippi mounds are read off descr_strat; tanarukk have no
    # start settlement, still a guess
    "uruks": "forest", "goblins": "grasslands", "yrch": "riverside", "scros": "mountains", "tanarukk": "hills",
    "ondonti": "steppes",
    "undead": "rural", "forest": "forest", "hell": "grasslands",
}


# the user's own word on where a faction starts (2026-12-08): beats what the filled units teach, and reaches the
# filled units of these factions as well
RULED_HOME_HOMELAND = {"goblins": "grasslands", "scros": "mountains", "ondonti": "steppes"}
LEARN_MIN, LEARN_SHARE = 3, 0.6


def _most(values):
    """the value most of them have (LEARN_SHARE of at least LEARN_MIN), or None"""
    count = {}
    for v in values:
        count[v] = count.get(v, 0) + 1
    best = max(count, key=count.get) if count else None
    return best if best and len(values) >= LEARN_MIN and count[best] >= LEARN_SHARE * len(values) else None


def learn_homeland(filled):
    """{"nation": {nation: homeland}, "home": {faction: homeland}} from the units the user filled:
    [(home faction, nation, homeland)]"""
    by = {"nation": {}, "home": {}}
    for home, nation, land in filled:
        by["nation"].setdefault(nation, []).append(land)
        by["home"].setdefault(home, []).append(land)
    return {k: {x: m for x, v in d.items() for m in [_most(v)] if m} for k, d in by.items()}


def homeland(nation, home, learned=None, by_faction=False):
    """what the user gave most units of the nation; the table's nation; what the user gave most of the faction;
    the table's faction. ``by_faction`` (orc peoples, trolls and their like, which are castes and not countries):
    only the faction counts."""
    learned = learned or {"nation": {}, "home": {}}
    if by_faction:
        return RULED_HOME_HOMELAND.get(home) or learned["home"].get(home) or HOME_HOMELAND.get(home, "rural")
    return (learned["nation"].get(nation) or NATION_HOMELAND.get(nation) or learned["home"].get(home)
            or HOME_HOMELAND.get(home, "rural"))


# ----------------------------------------------------------------------------- armour and helmet from the models
def learn_models(filled):
    """{model entry (lower): (armour, helmet)} from the units the user filled: [(runs, the unit's tags for every
    level, the groups the user clicked)]. A model on several units: the tags the user clicked beat unclicked
    guesses, then the most common, then the first."""
    seen = {}
    for runs, tags, clicked in filled:
        for run in runs:
            ka = "armour" if not run["idx"] else "armour@%d" % run["idx"]
            kh = "helmet" if not run["idx"] else "helmet@%d" % run["idx"]
            if tags.get(ka) and tags.get(kh):
                seen.setdefault(run["model"].lower(), []).append(
                    ((ka in clicked) + (kh in clicked), (tags[ka], tags[kh])))
    out = {}
    for model, votes in seen.items():
        top = max(v[0] for v in votes)
        best = [pair for clicks, pair in votes if clicks == top]
        out[model] = max(best, key=best.count)
    return out


ARMOURS = ("none", "leather", "chainmail", "scaled", "lamellar", "halfplate", "plate", "advplate")
HELMETS = ("none", "cap", "half", "full", "advanced")


def looks(runs, tagged, seen):
    """({group: value} for the unit's armour-level models somebody looked at, [groups Claude is unsure of]).
    ``tagged`` = learn_models(), ``seen`` = tag_visual.json's models: {entry: {armour, helmet, unsure}}.
    Claude's reading of an upgrade, when it is no better than the level before: the armour goes one step up the
    ladder from that level (224 of the 258 upgrades the user filled went up), the helmet stays at that level;
    either way the rows are unsure."""
    out, unsure = {}, []
    floor = {"armour": None, "helmet": None}
    for run in runs:
        model = run["model"].lower()
        keys = {g: g if not run["idx"] else "%s@%d" % (g, run["idx"]) for g in ("armour", "helmet")}
        if model in tagged:
            out[keys["armour"]], out[keys["helmet"]] = tagged[model]
        elif model in seen:
            doubt = bool(seen[model].get("unsure"))
            for g, order, step in (("armour", ARMOURS, 1), ("helmet", HELMETS, 0)):
                value = seen[model][g]
                if floor[g] in order and order.index(value) < order.index(floor[g]) + step:
                    least = order[min(order.index(floor[g]) + step, len(order) - 1)]
                    doubt = doubt or value != least or step > 0
                    value = least
                out[keys[g]] = value
            if doubt:
                unsure += [keys["armour"], keys["helmet"]]
        for g in floor:
            floor[g] = out.get(keys[g], floor[g])
    return out, unsure


def freeze(new, old, picked):
    """a unit the user filled (``picked``: lower-case types) keeps the guesses it was filled against"""
    return {t: (old[t] if t in picked and t in old else tags) for t, tags in new.items()}


def ruled(frozen, new, where, homes=None, picked=None):
    """the user's rulings that reach the units they filled as well (a pick on the row still wins in the viewer).
    2026-12-08 "All trolls are big beasts": the nation of every troll and its like (``where`` = "monster"); the
    homeland of the orcs of a faction in RULED_HOME_HOMELAND (``homes`` = {type lower: home faction}); "Snaga
    should be always slaves": a unit that is Snaga by the rules or by the user's own nation pick (``picked`` =
    {type lower: {group: value}}) is a slave, unless the user picked it as another people."""
    out = dict(frozen)
    for key, tags in new.items():
        pick = (picked or {}).get(key, {}).get("nation")
        if key not in out or (pick or tags.get("nation")) not in ORC_SLAVES:
            continue
        out[key] = dict(out[key], social="slave")
        if tags.get("nation") in ORC_SLAVES:
            out[key]["nation"] = tags["nation"]
    for key, home in (homes or {}).items():
        if home in RULED_HOME_HOMELAND and key in out and key in new and new[key]["species"] == "orcs":
            out[key] = dict(out[key], homeland=new[key]["homeland"])
    for t, src in where.items():
        key = t.lower()
        if src == "monster" and key in out and key in new and new[key]["nation"] == "Big Beast":
            out[key] = dict(out[key], nation=new[key]["nation"])
    return out


# ------------------------------------------------------------------------------------------------------- build
def load_text(path=T.TEXT_PATH):
    with open(path, encoding="utf-16") as f:
        return {k.lower(): v for k, v in re.findall(r"(?m)^\{([^}]+)\}([^\r\n]*)", f.read())}


def build(units, rows, meta, text, labels, marks=(), picks=None, gates=None, keep=(), runs=None, tagged=None,
          seen=None, learned=None):
    """({type lower: {group: value}}, {type: where its nation came from}, {type lower: [groups Claude is unsure
    of]}). ``runs`` = {type lower: its armour-level models}, ``tagged`` = learn_models(), ``seen`` = the models
    Claude looked at, ``learned`` = learn_homeland(): without them the guesses are the plain rules."""
    marked = {m.lower() for m in marks}
    facts, arm, group = {}, {}, {}
    for u in units:
        t = u["type"]
        row = rows.get(t, {})
        if t.lower() in marked or row.get("skip") in ("marked", "never") or u["category"] == "ship":
            continue
        m = meta.get(t.lower(), {})
        name = row.get("name") or t
        home, why = row.get("home"), row.get("home_src", "")
        if not home:                                          # generals, siege, ships: not in the tier table
            home, _size, why, _calls = T._home(u, m, (gates or {}).get(t, set()), name)
        tier = row.get("tier") or T._tier(u, m, picks or {}, keep)[0] or (
            "elite" if "general_unit" in u["attributes"] else "prof")
        key = u["dictionary"].lower()
        facts[t] = dict(name=name, home=home, tier=tier, cavalry=u["category"].startswith("cavalry"),
                        short=text.get(key + "_descr_short", ""), long=text.get(key + "_descr", ""),
                        region=(m.get("regions") or [""])[0], regional=why.startswith("nation "),
                        school=next((g for g in m.get("groups", []) if g in SCHOOL_NATION), ""))
        arm[t], group[t] = u["arm"], home
    shares = armour_shares(arm, group)
    out, where, unsure = {}, {}, {}
    for t, f in facts.items():
        species, nation, src = people(f["name"], f["short"], f["long"], t, f["home"], f["region"], f["school"],
                                      f["regional"], labels)
        where[t] = src
        worn = armour(shares[t], arm[t], eastern(species, nation))
        tags = {
            "armour": worn, "helmet": helmet(worn),
            "social": social(f["tier"], f["name"], species, f["cavalry"], t, f["home"], nation),
            "kind": training_kind(f["tier"], f["name"], species),
            "level": training_level(f["tier"], f["name"], species),
            "homeland": homeland(nation, f["home"], learned, by_faction=species == "orcs" or src == "monster"),
            "species": species, "nation": nation}
        if runs is not None:
            worn, doubt = looks(runs.get(t.lower(), []), tagged or {}, seen or {})
            if "armour" not in worn and f["home"]:           # nobody looked at its model: the number's rank is all
                doubt = ["armour", "helmet"] + doubt         # there is (siege crews and the like are left alone)
            tags.update(worn)
            if doubt:
                unsure[t.lower()] = doubt
        weight = protectorate_weight(f["name"]) if f["regional"] else None
        if weight:
            tags["social"], tags["kind"] = weight
        elif f["home"] == "europa" and f["regional"] and tags["social"] == "peasant" and not _has(_PEASANT, f["name"]):
            tags["social"] = militia_by_armour(tags["armour"])          # user 2026-12-08: "they need a manual pass"
            unsure.setdefault(t.lower(), []).append("social")
        out[t.lower()] = tags
    return out, where, unsure


def _live():
    sys.path.insert(0, TOOLKIT)
    from unitlib import ss63meta
    meta = ss63meta.load(T.MOD)
    units = E.units(E.read())
    labels = {s["id"]: s["label"] for s in meta["subregions"]}
    picks, marks, gates, keep = T.load_picks(), T.load_marks(), T.load_gates(), T.load_keep_tiers()
    rows = T.build(units, meta["units"], picks, marks, gates, T.load_names(units), keep)
    facts = (units, rows, meta["units"], load_text(), labels, marks, picks, gates, keep)
    old, clicks, runs = _read(OUT, {}), _clicks(), _runs()
    old_units = old.get("units") or {}
    home = {u["type"].lower(): rows.get(u["type"], {}).get("home") for u in units}
    sys.path.insert(0, TOOLKIT)
    from unitlib import tags as viewer_tags
    # the units the user filled, as the viewer showed them: `shown` = the guesses of every row (the upgrade levels
    # too, which the viewer works out from the picks), `filled` = the picks over them
    shown = {t: dict(old_units[t], **viewer_tags.level_guesses(runs.get(t, []), mine, old_units[t]))
             for t, mine in clicks.items() if t in old_units}
    filled = {t: dict(shown[t], **mine) for t, mine in clicks.items() if t in shown}
    learned = learn_homeland([(home.get(t), tags["nation"], tags["homeland"]) for t, tags in filled.items()])
    tagged = learn_models([(runs.get(t, []), tags, set(clicks[t])) for t, tags in filled.items()])
    seen = _read(VISUAL, {}).get("models") or {}
    new, where, unsure = build(*facts, runs=runs, tagged=tagged, seen=seen, learned=learned)
    out = ruled(freeze(new, shown, set(clicks)), new, where, home, clicks)
    out, unsure = horde_ruled(out, unsure)
    return out, where, {t: g for t, g in unsure.items() if t not in clicks}


def horde_ruled(units, unsure):
    """the horde split's role tags (_session_tools/horde_split/tags.json, 2026-12-11) beat the guesses; the user's
    picks still win in the viewer"""
    from horde_split.tags import ruled as hs_ruled
    from tanarukk_orcs.tags import ruled as tan_ruled          # the Warcraft orcs, 2026-12-13
    from tuskarr_longtusks import ruled as tusk_ruled
    from doomforge_dwarves import ruled as doom_ruled
    from pit_lords import ruled as pit_ruled
    from plated_skeletons import ruled as skel_ruled
    from orc_skeletons import ruled as orcsk_ruled
    from undead_batch2 import ruled as ud2_ruled
    from barrow_batch import ruled as barrow_ruled
    from dwarf_refugees import ruled as dwf_ruled
    from mire_colossus import ruled as mire_ruled
    from new_realms.units import ruled as realm_ruled
    out = realm_ruled(mire_ruled(dwf_ruled(barrow_ruled(ud2_ruled(orcsk_ruled(skel_ruled(pit_ruled(doom_ruled(tusk_ruled(tan_ruled(hs_ruled(units))))))))))))
    ruled_keys = {t for t in out if out[t] is not units.get(t)}
    return out, {t: g for t, g in unsure.items() if t not in ruled_keys}


def _read(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _clicks():
    """{type lower: {group: value}}: the user's picks in the viewer"""
    out = {}
    for t in _read(PICKS, {}).get("tags") or []:
        if str(t.get("source", "")).lower() == "ss6.3":
            out.setdefault(str(t["type"]).lower(), {})[t["group"]] = t["value"]
    return out


def _runs():
    """{type lower: [{idx, level, model}]}: every unit's armour-level models, as the viewer lists them"""
    from pathlib import Path
    sys.path.insert(0, TOOLKIT)
    from unitlib import index, server, tags as viewer_tags
    src = server.State(Path(T.MOD).parent.parent).source("SS6.3")
    rows = {r["type"].lower(): r for r in index.load(src)["rows"]}
    return {u.type.lower(): viewer_tags.level_runs(server._groups(src, u, rows.get(u.type.lower(), {}))["levels"])
            for u in src.mod.edu.units}


def document(units, unsure=None):
    """the file the viewer reads. An upgrade level nobody looked at is not in it: the viewer guesses that from the
    level before it (its unitlib/tags.py). "unsure" = {unit: the rows whose guess wants a look}."""
    return {"source": "SS6.3", "generated": datetime.datetime.now().isoformat(timespec="seconds"),
            "unsure": {t: unsure[t] for t in sorted(unsure or {})}, "units": units}


def build_live():
    units, _where, unsure = _live()
    return document(units, unsure)


def main(argv):
    units, where, unsure = _live()
    count = {}
    for t, tags in units.items():
        for g in GROUPS:
            if g != "nation":
                count.setdefault(g, {}).setdefault(tags[g], 0)
                count[g][tags[g]] += 1
    print("%d units" % len(units))
    for g in GROUPS:
        if g != "nation":
            print("  %-9s %s" % (g, ", ".join("%s %d" % kv for kv in sorted(count[g].items(), key=lambda kv: -kv[1]))))
    src = {}
    for t, w in where.items():
        src[w] = src.get(w, 0) + 1
    print("  nation from: " + ", ".join("%s %d" % kv for kv in sorted(src.items(), key=lambda kv: -kv[1])))
    nations = {}
    for tags in units.values():
        k = (tags["species"], tags["nation"])
        nations[k] = nations.get(k, 0) + 1
    for sp in sorted({k[0] for k in nations}):
        print("  %-12s %s" % (sp, ", ".join("%s %d" % (n, c) for (s, n), c in sorted(nations.items()) if s == sp)))
    print("  unsure rows on %d units" % len(unsure))
    if "--apply" in argv:
        data = document(units, unsure)
        tmp = OUT + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, OUT)
        print("written", OUT)
    else:
        print("nothing written (--apply writes %s)" % OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
