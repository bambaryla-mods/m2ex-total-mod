"""Regional batch rules (2026-11-28). The user's verdicts: _session_tools/tsardoms/look_verdicts.md (they win over this file).

NATIONS: every nation the batch touches.
- kind "new": a new regional nation.
- kind "swap": an existing one whose units get new models.
- kind "regiment": an existing one that only gains the 1648 Regiment of Foot pair.
- kind "realm": an existing one whose realm list changes only.
`realms` are realm NAMES after the restructure (regional_batch.realms)."""

NATIONS = [
    # new nations: id, label (demonym), realms, MEDM faction for pool filler, 1648 faction for the Regiment of Foot pair
    dict(id="bohemia", label="Bohemian", kind="new", realms=["Bohemia"], medm_pool_slot="hre", regiment_faction="mongols"),
    dict(id="austria", label="Austrian", kind="new", realms=["Austria"], medm_pool_slot="hre", regiment_faction="hre"),
    dict(id="bavaria", label="Bavarian", kind="new", realms=["Bavaria"], medm_pool_slot="hre", regiment_faction="portugal"),
    dict(id="romania", label="Romanian", kind="new", realms=["Moldova"], medm_pool_slot="hungary", regiment_faction=None),
    dict(id="vlach", label="Vlach", kind="new", realms=["Transylvania"], medm_pool_slot="hungary",
         regiment_faction="siebenbuergen"),
    dict(id="albania", label="Albanian", kind="new", realms=["Albania"], medm_pool_slot="byzantium", regiment_faction=None),
    dict(id="bosnia", label="Bosnian", kind="new", realms=["Bosnia"], medm_pool_slot="hungary", regiment_faction=None),
    dict(id="croatia", label="Croatian", kind="new", realms=["Dalmatia"], medm_pool_slot="hungary", regiment_faction=None),
    dict(id="genoa", label="Genoese", kind="new", realms=["Liguria"], medm_pool_slot="portugal", regiment_faction=None),
    dict(id="florence", label="Florentine", kind="new", realms=["Tuscany"], medm_pool_slot="portugal", regiment_faction=None),
    dict(id="naples", label="Neapolitan", kind="new", realms=["Southern Italy"], medm_pool_slot="sicily", regiment_faction=None),
    dict(id="papal", label="Papal", kind="new", realms=["Lazio"], medm_pool_slot="papal_states", regiment_faction=None),
    dict(id="karaman", label="Karamanid", kind="new", realms=["Lycaonia"], medm_pool_slot="rum", regiment_faction=None),
    dict(id="tatars", label="Tatar", kind="new", realms=["Crimea"], medm_pool_slot="mongols", regiment_faction=None),
    # existing nations
    dict(id="hungary", label="Hungarian", kind="swap", realms=["Hungary"], medm_pool_slot=None, regiment_faction=None),
    dict(id="serbia", label="Serbian", kind="swap", realms=["Serbia"], medm_pool_slot=None, regiment_faction=None),
    dict(id="bulgaria", label="Bulgarian", kind="swap", realms=["Bulgaria"], medm_pool_slot=None, regiment_faction=None),
    dict(id="aragon", label="Aragonese", kind="swap", realms=["Aragon"], medm_pool_slot=None, regiment_faction="papal_states"),
    dict(id="sicily", label="Sicilian", kind="swap", realms=["Sicily"], medm_pool_slot=None, regiment_faction=None),
    dict(id="milan", label="Milanese", kind="swap", realms=["Milano"], medm_pool_slot=None, regiment_faction=None),
    dict(id="venice", label="Venetian", kind="swap", realms=["Emilia-Romagna"], medm_pool_slot=None, regiment_faction=None),
    dict(id="lithuania", label="Lithuanian", kind="swap", realms=["Lithuania"], medm_pool_slot=None, regiment_faction=None),
    dict(id="hre", label="Imperial", kind="regiment", realms=["Franconia"], medm_pool_slot=None, regiment_faction="bayreuth"),
    dict(id="denmark", label="Danish", kind="regiment", realms=["Denmark"], medm_pool_slot=None, regiment_faction="denmark"),
    dict(id="france", label="French", kind="regiment", realms=["Champagne", "Burgundy"], medm_pool_slot=None,
         regiment_faction="france"),
    dict(id="kipchaks", label="Kipchak", kind="realm", realms=["Wild Fields"], medm_pool_slot=None, regiment_faction=None),
]
BY_ID = {n["id"]: n for n in NATIONS}

# never, anywhere (standing rules)
EXCLUDE_ALL = [r"(?i)hook ?gunner", r"(?i)stradiot", r"(?i)petardier", r"(?i)cossack", r"(?i)sestieri",
               r"(?i)lanzelonghe", r"(?i)berrovieri", r"(?i)spadacini"]
# by source mod: Tsardoms' Polish units ("barely Polish"), Tsardoms Byzantium ("looks pretty shit")
EXCLUDE_UNITS = {"Tsardoms-3.0": [
    "Polish Knights", "Polish Lancers",
    "Englinovarangoi Guard", "Paramonai Foot Guards", "Spathatoi Swordsmen", "Tzakones Marines", "Kastrinoi Guards",
    "Murtatoi Guard Archers", "Siphonatores", "Akontistai Javelinmen", "Tzangratores", "Menaulatoi Pikemen",
    "Skoutatoi Spearmen", "Dynatoi Nobles", "Kavallairoi Lancers", "Oikeioi Bodyguard"]}
# per nation: the verdicts' "generic / lame / other country / not <people>" lists
_GERMAN = ["Dismounted Bavarian Knights", "Landsknecht Halberdiers", "Landsknecht Pikemen", "Landsknecht Arquebusiers",
           "Reisläufer Halberdiers", "Reisläufer Pikemen", "Reisl\xe4ufer Halberdiers", "Reisl\xe4ufer Pikemen"]
_FOREIGN = ["Burgundian Archers", "French Spearmen", "Chevaliers Heavy Lancers", "Flemish Pikemen", "Croatian Cuirassiers",
            "Lithuanian Bajorai Cavalry", "Lithuanian Heavy Spearmen"]
_GENERIC_BOH = ["Soldener Polearm Infantry", "Fussknecht Long Spearmen", "German Armoured Halberdiers",
                "Ritter Noble Cavalry", "Mounted Crossbowmen", "German Handgunners"]
EXCLUDE_BY_NATION = {
    "bohemia": _GERMAN + _FOREIGN + _GENERIC_BOH + ["Kosezi Axemen"],
    "austria": _FOREIGN + ["Banner of Saint George", "Kosezi Axemen"],
    "bavaria": ["Chevaliers Heavy Lancers", "French Spearmen", "Banner of Saint George"],
    "hungary": ["Familiares Swordsmen", "Croatian Men-at-Arms", "Ronconieri Militia", "Hungarian Town Guard",
                "English Longbowmen", "Lanze Spezzate Cavalry", "Italian Lesser Knights", "Plaiesi Border Riders",
                "Serbian Gusars", "Transilvanian Vlach Spearmen"],
    "croatia": ["Familiares Swordsmen", "Croatian Men-at-Arms"],
    "bosnia": ["Vlach Warriors", "Vlach Horsemen", "Vlastella Noble Cavalry"],
    "serbia": ["Vlastella Noble Cavalry", "Catalan Knights", "Albanian Nobles", "German Guard", "Arvanite Heavy Lancers"],
    "albania": ["Bastinik Heavy Swordsmen", "Puskari Arquebusiers", "Vojnici Heavy Spearmen", "Provencal Voulgier Serjeants",
                "Italian Spear Militia", "Peltastai Javelinmen", "Toxotai", "Kontaratoi Spearmen", "Hajduks"],
    "bulgaria": ["Vlach Warriors", "Fustasi Long Spearmen", "Russian Vityaz Cavalry", "Tatar Guard", "Tatar Horse Archers",
                 "Calarasi Horse Archers"],
    "romania": ["Serbian Gusars", "Tatar Horse Archers", "Cossack Marauders"],
    "tatars": ["Kipchak Archers", "Ruthenian Peasants", "Cossack Marauders"],
}
