"""Late Game Line (user note 2026-12-03, memory ss63-late-line): 4 cheap gunpowder-era units per European protectorate
nation, recruitable from the Dominion escalation (ESC_DOMINION, turn 240). They replace the 16 Regiment of Foot units.
User: pool 4, +1 per 2 turns, max men, militia stats; Georgia/Armenia/Bulgaria/Serbia less available, better stats.
Claude's calls (user said "go"): Bohemia -> German group, Kipchak -> Ukraine/Sich group, one held nation province
(prot_<id>) is enough (no region_full, no faith), 150 men (600 at Massive = the engine cap), caucasus = prof stats,
pool 2 / 0.25 / 2, names by the weapon the model really holds."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
for _p in (ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
SS = os.path.abspath(os.path.join(ST, ".."))
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_late_line_2026-12-03")
DEST = "unit_models/_Units/ss63_late_line"
P = "ll_"                                     # model prefix
DIC = "Ll_"                                   # EDU dictionary prefix
O = "OiM2_1550"
FACS = ["commonwealth", "slave", "merc"]
SOLDIERS = 150

# nation id (protectorate_data.nut), label, group, musketir_kmz livery (OiM2 texture slot, contact sheet 2026-12-03)
NATIONS = [
    ("aragon", "Aragonese", "spain", "savoia"),          # yellow (Aragon gold)
    ("leon_castile", "Castilian", "spain", "spain"),     # red
    ("portugal", "Portuguese", "spain", "portugal"),     # grey
    ("denmark", "Danish", "nordic", "england"),          # red coats
    ("norway", "Norse", "nordic", "denmark"),            # grey
    ("france", "French", "france", None),
    ("toulouse", "Toulousian", "france", None),
    ("hre", "Imperial", "german", "hre"),                # blue
    ("austria", "Austrian", "german", "france"),         # white (Austrian whitecoats)
    ("bavaria", "Bavarian", "german", "bavaria"),        # Bavarian light blue
    ("bohemia", "Bohemian", "german", "milan"),          # grey
    ("vlach", "Vlach", "vlach", None),
    ("romania", "Romanian", "vlach", None),
    ("hungary", "Hungarian", "vlach", None),
    ("kievan_rus", "Kievan", "ukraine", None),
    ("kipchaks", "Kipchak", "ukraine", None),
    ("georgia", "Georgian", "caucasus", None),
    ("cilicia", "Cilician", "caucasus", None),
    ("bulgaria", "Bulgarian", "caucasus", None),
    ("serbia", "Serbian", "caucasus", None),
    ("karaman", "Karamanid", "turk", "venice"),          # ochre
    ("tatars", "Tatar", "turk", "aztecs"),               # red
    ("pskov", "Pskovian", "russia", None),
    ("vladimir_suzdal", "Vladimir", "russia", None),
]
PROF_GROUPS = {"caucasus"}
POOL = {"militia": "4  0.5  4  0", "prof": "2  0.25  2  0"}

# role -> (model key, weapon). model key "MUSKETIR" = ll_musketir_kmz_<nation livery>.
# weapon: gun | pike | halberd | spear | arquebus | pistol | cav
GROUPS = {
    "spain":    dict(gun=("MUSKETIR", "gun"), pole=("halberdier_1550", "halberd"), arq=("dragoons_new", "arquebus"),
                     cav=("kirasir_new", "cav")),
    "nordic":   dict(gun=("MUSKETIR", "gun"), pole=("halberdier_1550", "halberd"),
                     arq=("finnish_hackapelittas", "pistol"), cav=("kirasir_new", "cav")),
    "france":   dict(gun=("king_musketir_foot", "gun"), pole=("king_musketir_pike", "pike"),
                     arq=("king_musketir", "arquebus"), cav=("king_musketir_cav", "cav")),
    "german":   dict(gun=("MUSKETIR", "gun"), pole=("landsknehts1550_halberd", "halberd"),
                     arq=("late_reiters4", "pistol"), cav=("kirasir_new", "cav")),
    "vlach":    dict(gun=("hayduk_valah", "gun"), pole=("voiniki", "spear"), arq=("dorobant2", "arquebus"),
                     cav=("kirasir_new", "cav")),
    "ukraine":  dict(gun=("kozak_peh", "gun"), pole=("storozhs_foot", "spear"), arq=("kozak_kon", "pistol"),
                     cav=("lancer", "cav")),
    "caucasus": dict(gun=("mtielebi", "gun"), pole=("shubosnebi", "spear"), arq=("rokis_spa", "pistol"),
                     cav=("asnauri", "cav")),
    "turk":     dict(gun=("MUSKETIR", "gun"), pole=("halberdier_1550", "halberd"), arq=("dragoons_new", "arquebus"),
                     cav=("kirasir_new", "cav")),
    "russia":   dict(gun=("pischalnik_new", "gun"), pole=("don_udal_foot", "spear"), arq=("reiterk_new", "arquebus"),
                     cav=("reiterp_new", "cav")),
}
ROLE_NAME = {"gun": "Line Musketeers", "pike": "Line Pikemen", "halberd": "Line Halberdiers", "spear": "Line Spearmen",
             "arquebus": "Mounted Arquebusiers", "pistol": "Mounted Pistoliers", "cav": "Line Cavalry"}

FOOT_GUN = dict(type="None", pskel="MTW2_Fast_Musket", sskel="MTW2_Non_Shield_Fast", pri=["MTW2_Musket_Primary"],
                sec=["MTW2_Sword_Primary"])
FOOT_SPEAR = dict(type="None", pskel="MTW2_Spear", sskel="", pri=["MTW2_Spear_primary", "fs_test_shield"], sec=[])
# plain imports: model key -> (OiM2 model, texture slot, mounts override or None). Never the "saxons" slot (dec03.retex).
IMPORTS = {
    "halberdier_1550": ("halberdier_1550", "france", None),
    "dragoons_new": ("dragoons_new", "bavaria", None),
    "kirasir_new": ("kirasir_new", "normans", None),
    "finnish_hackapelittas": ("finnish_hackapelittas", "byzantium", None),
    "king_musketir": ("king_musketir", "france", None),
    "king_musketir_foot": ("king_musketir", "france", [FOOT_GUN]),      # the rider on foot (riders-on-foot ruling)
    "landsknehts1550_halberd": ("landsknehts1550_halberd", "hre", None),
    "late_reiters4": ("late_reiters4", "hre", None),
    "hayduk_valah": ("hayduk_valah", "walachia", None),
    "voiniki": ("voiniki", "walachia", None),
    "dorobant2": ("dorobant2", "hungary", None),
    "kozak_peh": ("kozak_peh", "sich", None),
    "storozhs_foot": ("storozhs", "sich", [FOOT_SPEAR]),                # user: "needs getting on foot"
    "kozak_kon": ("kozak_kon", "sich", None),
    "lancer": ("lancer", "sich", None),
    "mtielebi": ("mtielebi", "grusia", None),
    "shubosnebi": ("shubosnebi", "grusia", None),
    "rokis_spa": ("rokis_spa", "grusia", None),
    "asnauri": ("asnauri", "grusia", None),
    "pischalnik_new": ("pischalnik_new", "russia", None),
    "don_udal_foot": ("don_udal", "mongols", [FOOT_SPEAR]),             # user: "make them foot"
    "reiterk_new": ("reiterk_new", "russia", None),
    "reiterp_new": ("reiterp_new", "russia", None),
}
for _n in NATIONS:
    if _n[3]:
        IMPORTS[f"musketir_kmz_{_n[3]}"] = ("musketir_kmz", _n[3], None)
# king_musketir weapon variants (user: "needs some new variants with the weapons"): its gun groups swapped for the
# donor's primary weapon, the donor's own mount row. key -> (target key, donor modeldb entry, donor mount row source)
GRAFTS = {
    "king_musketir_pike": ("king_musketir", "d3_pikemen1550"),          # pike of the OiM2 1550 pikemen (dec03 import)
    "king_musketir_cav": ("king_musketir", P + "kirasir_new"),          # the cuirassiers' lance
}
# OiM2 EDU dictionary of each donor model (cards) and its OiM2 horse
CARD_DIC = {"musketir_kmz": "musketir_kmz", "halberdier_1550": "halberdier_1550", "dragoons_new": "dragoons",
            "kirasir_new": "nem_kirasir", "finnish_hackapelittas": "finnish_hackapelittas", "king_musketir": "king_musketir",
            "landsknehts1550_halberd": "landsknehts1550_halberd", "late_reiters4": "late_reiters",
            "hayduk_valah": "hayduk_valah", "voiniki": "voiniki", "dorobant2": "dorobants", "kozak_peh": "cossack_inf",
            "storozhs": "storozha", "kozak_kon": "cossack_cava", "lancer": "starshina", "mtielebi": "mtielebi",
            "shubosnebi": "shubosnebi", "rokis_spa": "rokis_spa", "asnauri": "asnauri", "pischalnik_new": "pischalniki",
            "don_udal": "Udaltsy", "reiterk_new": "rus_reiters", "reiterp_new": "rus_reiters_p"}
FAST = {"dragoons_new", "finnish_hackapelittas", "dorobant2", "kozak_kon", "rokis_spa"}   # OiM2 rides "fast pony"


def model_name(key):
    return P + key.lower()


def donor_of(key):
    """OiM2 donor model and slot of a model key (grafts: their target's)"""
    k = GRAFTS[key][0] if key in GRAFTS else key
    return IMPORTS[k][0], IMPORTS[k][1]


def units():
    """every unit: dict(type, dic, nation, label, group, role, weapon, tier, model, key)"""
    out = []
    for nid, label, group, livery in NATIONS:
        tier = "prof" if group in PROF_GROUPS else "militia"
        for role in ("gun", "pole", "arq", "cav"):
            key, weapon = GROUPS[group][role]
            if key == "MUSKETIR":
                key = f"musketir_kmz_{livery}"
            ty = f"{label} {ROLE_NAME[weapon]}"
            out.append(dict(type=ty, dic=DIC + ty.replace(" ", "_"), nation=nid, label=label, group=group, role=role,
                            weapon=weapon, tier=tier, key=key, model=model_name(key)))
    return out
