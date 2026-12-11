"""Knightly orders (2026-11-29): the 10 orders x 10 slots. docs/superpowers/specs/2026-11-29-knightly-orders-design.md.

A slot's `models` list is its armour levels (first = base). A model spec is one of
  ("ss", entry)                      an SS6.3 modeldb entry used as it is (must have a commonwealth texture row)
  ("clone", entry, coat)             a copy of an SS6.3 entry wearing another body sheet
  ("imp", mod, entry, row, coat)     imported from another mod with medm_import, textured from faction row `row`
  ("conv", recipe, slot[, k])        a weapon swap (W) of the named slot's base model (level k, default 0) of the same
                                     order; the swap of list position i is oc_<order>_<slot> (i = 0) / oc_<order>_<slot>_<i>
`officers` (optional): the EDU officer lines (default: [`officer`]).
coat = None or {"tex": body diffuse, "att": attachment diffuse (optional), "mod": mod that holds them (default SS6.3)}.
Paths are relative to that mod's data folder."""

SLOTS = [  # id, display suffix, role (protectorate_build template role), tier
    ("spear", "Sergeant Spearmen", "spear", "prof"),
    ("sword", "Sergeant Swordsmen", "sword", "prof"),
    ("bow", "Sergeant Bowmen", "bow", "prof"),
    ("lcav", "Sergeant Light Cavalry", "cav", "prof"),
    ("gun", "Sergeant Arquebusiers", "gun", "prof"),
    ("knights", "Knights", "cav", "elite"),
    ("dism", "Dismounted Knights", "sword", "elite"),
    ("xbow", "Knight Crossbowmen", "xbow", "elite"),
    ("twoh", "Knight Two-handers", "sword", "elite"),
    ("halb", "Knight Halberdiers", "halberd", "elite"),
]
SLOT_IDS = [s[0] for s in SLOTS]
NO_SHIELD = {"twoh", "halb", "gun", "bow", "xbow"}

ELM = "unit_models/_units/en_lmail_hmail/textures/"
EPP = "unit_models/_units/en_pplate_plate/textures/"
ATT = "unit_models/AttachmentSets/"
SST = "unit_models/_Units/SS_Templars/textures/"
SANT = ELM + "en_lmail_hmail_santiago1.texture"    # santiago2 (MEDM copy) leaves the CRPFR rows black (coatfit)
# vanilla-layout bodies the order sheets fit (coatfit 2026-11-29): CRPFR Burgher sergeant swordsmen, vanilla mailed knights
SGSW, MKN = "crp_sgsw1_hre", "mailed_knights_ug1"
REBEL_KITE = {"att_row": "slave"}
CR = "CRPFR"
CR_RED = {"mod": CR, "tex": "unit_models/_Units/CM_Standard/textures/CM_Standard_redcross.texture"}   # own att families kept
CR_RED_PP = {"mod": CR, "tex": "unit_models/_Units/EN_Pplate_Plate/textures/mtw2_EN_Pplate_redcross.texture"}


def coat(tex, att=None, **kw):
    return dict({"tex": tex, "att": att} if att else {"tex": tex}, **kw)


def crpfr(entry, row, c=None):
    return ("imp", CR, entry, row, c)


def medm(entry, row, c=None):
    return ("imp", "MEDM_1185", entry, row, c)


TEU, LIV = "teutonic_order", "aztecs"   # CRPFR's Livonia faction slot is `aztecs`

ORDERS = [
    {"id": "templar", "trait": "Hell's demons lose a tenth of their men before a battle against an army with Templars in it.", "name": "Templar", "title": "the Knights Templar", "pool": 10, "officer": "flag_knightfit_templar",
     "slots": {
         # round 2 (user 2026-11-29): sergeants on the Sergeant Swordsmen body, knights = MEDM crusader Templars (juk)
         "spear": [("conv", "spear", "sword")],
         "sword": [medm("Templar_macemen", "merc"), medm("Templar_macemen_ug1", "merc")],
         "bow": [("conv", "bow_macesec", "sword")],
         "lcav": [("conv", "rider_spear", "sword")],
         "gun": [("conv", "musket", "sword")],
         "knights": [medm("knights_templae", "england")],
         "dism": [medm("dismounted_knights_templae", "england")],
         "xbow": [("conv", "xbow", "dism")],
         "twoh": [("conv", "twoh", "dism")],
         "halb": [("conv", "halberd", "dism")],
     }},
    {"id": "hospitaller", "trait": "War scars heal faster (+3 a turn) in a province where a Hospitaller company stands.", "name": "Hospitaller", "title": "the Knights Hospitaller", "pool": 10,
     "officer": "flag_knightfit_hospitallers",
     # round 2 (user 2026-11-29): sergeants on the (old) Knight Two-handers' model, knights on the Sergeant Spearmen's
     # round 3: the spearmen and swordsmen hold the knights' shield, the slung ones hidden ("only have shields on
     # their backs, instead of in hand")
     # batch 2 (user 2026-12-03): the swordsmen, spearmen and light cavalry on Tsardoms' Dismounted Brothers-in-Arms
     # with that model's own shield (the knights' shield transplant is gone); officers = Tsardoms Hospitaller Knights
     # ug0 holding the order's banner + ug1 without its shield (ug2 = the model of a general sworn to the order,
     # script/ss63/general_models.nut); models built by tw_build/batch2_orders.py
     "officers": ["bearer_hosp_hospitallers", "ofc_hospitaller"],
     "bodies": {"sgt": [("imp", "Tsardoms-3.0", "hospitaller_sergeants", "rhodes", None)],
                "sgs": [("imp", "Tsardoms-3.0", "dismounted_brothers", "rhodes", None)],
                "kn": [medm("Hospitaller_spearmen", "merc")]},
     "slots": {
         "spear": [("conv", "spear", "sgs")],
         "sword": [("conv", "sword", "sgs")],
         "bow": [("conv", "bow", "sgt")],
         "lcav": [("conv", "rider_spear", "sgs")],          # round 4: the shield in the left hand too
         "gun": [("conv", "musket", "sgt")],
         "knights": [("conv", "rider_lance", "kn")],
         "dism": [("conv", "sword", "kn")],
         "xbow": [("conv", "xbow", "kn")],
         "twoh": [("conv", "twoh", "kn")],
         "halb": [("conv", "halberd", "kn")],
     }},
    {"id": "teutonic", "trait": "The greatest of the orders: twenty companies before it runs dry.", "name": "Teutonic", "title": "the Teutonic Order", "pool": 20, "officer": "flag_knightfit_teutonic",
     # batch 2 (user 2026-12-03): officers as the Hospitallers' = Tsardoms Teutonic Knights ug0 with the banner + ug1
     "officers": ["bearer_teut_teutonic", "ofc_teutonic"],
     "slots": {
         "spear": [crpfr("order_sergeant", TEU), crpfr("order_sergeant_ug1", TEU)],
         "sword": [crpfr("order_infantry", TEU), crpfr("order_infantry_ug1", TEU), crpfr("order_infantry_ug2", TEU)],
         "bow": [crpfr("order_archers", TEU), crpfr("order_archers_ug1", TEU)],
         "lcav": [crpfr("order_auxilary_cavalry", TEU), crpfr("order_auxilary_cavalry_ug1", TEU)],
         "gun": [crpfr("order_arquebusiers", TEU), crpfr("order_arquebusiers_ug1", TEU), crpfr("order_arquebusiers_ug2", TEU)],
         "knights": [crpfr("teutonic_knights", "hre"), crpfr("teutonic_knights_ug1", "hre"), crpfr("teutonic_knights_ug2", "hre")],
         "dism": [crpfr("dismounted_order_knights", TEU), crpfr("dismounted_order_knights_ug1", TEU)],
         "xbow": [crpfr("order_crossbowmen", TEU)],
         "twoh": [crpfr("order_heavy_swordsmen", TEU), crpfr("order_heavy_swordsmen_ug1", TEU), crpfr("order_heavy_swordsmen_ug2", TEU)],
         "halb": [crpfr("order_halberdiers", TEU), crpfr("order_halberdiers_ug1", TEU), crpfr("order_halberdiers_ug2", TEU)],
     }},
    {"id": "livonian", "trait": "An army with Livonians in it moves a fifth further each turn.", "name": "Livonian", "title": "the Livonian Order", "pool": 10, "officer": "flag_knight_sword_brethren",
     "bodies": {"gsh": [crpfr("order_arquebusiers", LIV)]},
     "shields": {"gsh": (("livonian", "dism"), "shield0", False)},
     "slots": {
         # round 2 (user 2026-11-29): sergeants on the Sergeant Arquebusiers' body; round 4: the spearmen hold the
         # dismounted knights' shield ("livonian sergeant spearmen need a shield in hand")
         "spear": [("conv", "spear", "gsh")],
         "sword": [("conv", "sword", "gun")],
         "bow": [("conv", "bow", "gun")],
         "lcav": [("conv", "rider_spear", "gun")],
         "gun": [crpfr("order_arquebusiers", LIV), crpfr("order_arquebusiers_ug1", LIV), crpfr("order_arquebusiers_ug2", LIV)],
         "knights": [medm("Livonian_Knights", "hre"), medm("Livonian_Knights_ug1", "hre")],
         "dism": [medm("Dismounted_Livonian_Knights", "hre"), medm("Dismounted_Livonian_Knights_ug1", "hre")],
         "xbow": [medm("Portaspada_Crossbowmen", "hre"), medm("Portaspada_Crossbowmen_ug1", "hre")],
         "twoh": [crpfr("order_heavy_swordsmen", LIV), crpfr("order_heavy_swordsmen_ug1", LIV), crpfr("order_heavy_swordsmen_ug2", LIV)],
         "halb": [crpfr("order_halberdiers", LIV), crpfr("order_halberdiers_ug1", LIV), crpfr("order_halberdiers_ug2", LIV)],
     }},
    {"id": "santiago", "trait": "Every faith but the Polish one fades (2 points a turn) in a province where a Santiago company stands.", "name": "Santiago", "title": "the Order of Santiago", "pool": 10, "officer": "flag_knight_santiago",
     "slots": {
         "spear": [("ss", "prot_sergeant_santiago_spain")],
         # round 2 (user 2026-11-29): sergeants on the Sergeant Spearmen's body
         "sword": [("conv", "sword", "spear")],
         "bow": [("conv", "bow", "spear")],
         "lcav": [("conv", "rider_spear", "spear")],
         "gun": [("conv", "musket", "spear")],
         "knights": [("ss", "prot_knights_of_santiago_spain"), ("ss", "prot_knights_of_santiago_ug1_spain"),
                     ("ss", "prot_knights_of_santiago_ug2_spain")],
         "dism": [("ss", "prot_dismounted_knights_of_santiago_spain"), ("ss", "prot_dismounted_knights_of_santiago_ug1_spain"),
                  ("ss", "prot_dismounted_knights_of_santiago_ug2_spain")],
         # round 2: foot knights on the Dismounted Knights' body ('mounted can stay as is'); batch 2 (user 2026-12-03:
         # "knights - the three knight models"): one swap per Dismounted Knights level
         "xbow": [("conv", "xbow", "dism", k) for k in range(3)],
         "twoh": [("conv", "twoh", "dism", k) for k in range(3)],
         "halb": [("conv", "halberd", "dism", k) for k in range(3)],
     }},
    {"id": "montesa", "trait": "Public order rises by a fifth in a province where a Montesa company stands.", "name": "Montesa", "title": "the Order of Montesa", "pool": 10, "officer": None,
     "slots": {
         # round 2 (user 2026-11-29): sergeants on the Sergeant Swordsmen's body, knights on the Dismounted Knights'
         "spear": [("conv", "spear", "sword")],
         "sword": [("clone", SGSW, coat(ELM + "en_lmail_hmail_montesa.texture", ATT + "final heater_montesa_diff.texture"))],
         "bow": [("conv", "bow", "sword")],
         "lcav": [("conv", "rider_spear", "sword")],
         "gun": [("conv", "musket", "sword")],
         "knights": [("conv", "rider_lance", "dism")],
         "dism": [medm("dismounted_montesa", "spain")],
         "xbow": [("conv", "xbow", "dism")],
         "twoh": [("conv", "twoh", "dism")],
         "halb": [("conv", "halberd", "dism")],
     }},
    {"id": "lazarus", "trait": "After a battle the army survives, 15% of its other units' losses come back.", "name": "Lazarite", "title": "the Order of Saint Lazarus", "pool": 10, "officer": None,
     "bodies": {"lk": [("ss", "Knights_of_StLazarus")]},
     "slots": {
         "spear": [("clone", "noble_spearmen_ug1", coat(SST + "SS_pplate_lazarus.texture"))],
         "sword": [("clone", "dismounted_knights_templar", coat(SST + "SS_standard_lazarus.texture"))],
         "bow": [("conv", "bow", "sword")],
         "lcav": [("conv", "rider_spear", "lk")],          # round 3: a spear, not the knights' lance
         "gun": [("conv", "musket", "sword")],
         "knights": [("ss", "Knights_of_StLazarus"), ("ss", "Knights_of_StLazarus_ug1"), ("ss", "Knights_of_StLazarus_ug2")],
         "dism": [("clone", "dismounted_knights_templar_ug1", coat(SST + "SS_pplate_lazarus.texture"))],
         "xbow": [("conv", "xbow", "sword")],
         "twoh": [medm("Dismounted_Knights_of_St_Lazarus", "knights_templar"), medm("Dismounted_Knights_of_St_Lazarus_ug1", "knights_templar"),
                  medm("Dismounted_Knights_of_St_Lazarus_ug2", "knights_templar")],
         "halb": [medm("templar_guard", "jerusalem", coat(SST + "SS_pplate_lazarus.texture"))],
     }},
    {"id": "redcross", "trait": "Beastmen lose a tenth of their men before a battle against an army with the Red Cross in it.", "name": "Red Cross", "title": "the Order of the Red Cross", "pool": 10, "officer": None,
     # round 3 (user 2026-11-29: "the sergeants should be swapped with knight models (aside from two handers)"):
     # sergeants on the mounted knights' model (kn), knights on the Sergeant Spearmen's body with the knights' shield
     # (sp, own shield hidden); the two-handers stay
     "bodies": {"kn": [crpfr("order_of_redcross", "milan")], "sp": [crpfr("order_spearmen", "slave", CR_RED_PP)]},
     "shields": {"sp": (("redcross", "kn"), "shield0", True)},
     "slots": {
         "spear": [("conv", "spear", "kn")],
         "sword": [("conv", "sword", "kn")],
         "bow": [("conv", "bow", "kn")],
         "lcav": [("conv", "rider_spear", "kn")],
         "gun": [("conv", "musket", "kn")],
         "knights": [("conv", "rider_lance", "sp")],
         "dism": [("conv", "sword", "sp")],
         "xbow": [("conv", "xbow", "sp")],
         "twoh": [crpfr("order_heavy_footmen", "slave", CR_RED_PP)],
         "halb": [("conv", "halberd", "sp")],
     }},
    {"id": "dawnguard", "trait": "The walking dead lose a tenth of their men before a battle against an army with the Dawnguard in it.", "name": "Dawnguard", "title": "the Dawnguard", "pool": 10, "officer": None,
     # round 2 (user 2026-11-29): they all look like knights -> knight tier, no sergeant swordsmen (= the dismounted
     # knights), a spear for the light cavalry, the Polish lancers' lance (Tsardoms) for the knights
     "tier": "elite", "drop": ["sword"], "plain": True,
     "bodies": {"kn": [("ss", "tw_dawn_knight")], "pl": [("imp", "Tsardoms-3.0", "mounted_sergeants", "hungary", None)]},
     "slots": {
         "spear": [("conv", "spear", "dism")],
         "sword": [("ss", "tw_dawnguard")],
         "bow": [("conv", "bow", "dism")],
         "lcav": [("conv", "rider_spear", "kn")],
         "gun": [("conv", "musket", "dism")],
         "knights": [("conv", "lance_pl", "kn")],
         "dism": [("ss", "tw_dawnguard")],
         "xbow": [("ss", "tw_dawnguard_cb")],
         "twoh": [("conv", "twoh", "dism")],
         "halb": [("conv", "halberd", "dism")],
     }},
    {"id": "hunters", "trait": "The beastmen faith fades (3 points a turn) in a province where a Hunters' company stands.", "name": "Hunters' Order", "title": "the Hunters' Order", "pool": 10, "officer": None,
     # round 2 (user 2026-11-29): knight tier, no sergeant swordsmen; the spearmen get shorter spears and shields
     "tier": "elite", "drop": ["sword"], "plain": True,
     # round 3: the halberdiers on the plain pikemen ("should not have the shields"), the spearmen on a shielded copy
     "bodies": {"pk": [("ss", "tw_renegade_pikemen")], "spk": [("ss", "tw_renegade_pikemen")]},
     "shields": {"spk": (("hunters", "knights"), "shield", False)},
     "slots": {
         "spear": [("conv", "spear", "spk")],
         "sword": [("ss", "tw_renegade_infantry")],
         "bow": [("ss", "tw_renegade_archers")],
         "lcav": [("ss", "tw_renegade_cavalry_skirmisher")],
         "gun": [("conv", "musket", "sword")],
         "knights": [("ss", "tw_renegade_cavalry")],
         "dism": [("ss", "tw_renegade_infantry")],
         "xbow": [("conv", "xbow", "sword")],
         "twoh": [("conv", "twoh", "sword")],
         "halb": [("conv", "halberd", "pk")],
     }},
]
# not orders (no pool, no window, no characteristic): unit sets built the same way (round 2, user 2026-11-29:
# "oathkeepers need the same kinda full set" - the dying-wish reward picks from the whole set)
SETS = [
    {"id": "oathkeepers", "name": "Oathkeeper", "title": "the Oathkeepers", "officer": None, "set": True,
     "tier": "elite", "drop": ["sword"], "plain": True,
     "bodies": {"kn": [("ss", "tw_oath_knight")]},
     "slots": {
         "spear": [("conv", "spear", "dism")],
         "sword": [("ss", "tw_knights_of_the_rim")],
         "bow": [("conv", "bow", "dism")],
         "lcav": [("conv", "rider_spear", "kn")],
         "gun": [("conv", "musket", "dism")],
         "knights": [("ss", "tw_oath_knight")],
         "dism": [("ss", "tw_knights_of_the_rim")],
         "xbow": [("ss", "tw_oath_xbow")],
         "twoh": [("conv", "twoh", "dism")],
         "halb": [("conv", "halberd", "dism")],
     }},
]
ALL = ORDERS + SETS
BY_ID = {o["id"]: o for o in ALL}
PLAIN = {"spear": "Spearmen", "sword": "Swordsmen", "bow": "Bowmen", "lcav": "Light Cavalry", "gun": "Arquebusiers",
         "knights": "Knights", "dism": "Dismounted Knights", "xbow": "Crossbowmen", "twoh": "Two-handers", "halb": "Halberdiers"}


def tier(o, slot_id):
    """an all-knight set (Dawnguard, Hunters, Oathkeepers) is elite in every slot"""
    return o.get("tier") or next(s[3] for s in SLOTS if s[0] == slot_id)


def pool_slots(o):
    """the slots its companies come from (a dropped slot keeps its EDU type for saves, but is never handed out)"""
    return [s for s in SLOT_IDS if s not in o.get("drop", [])]


def wish_units():
    """the dying-wish reward: the whole Oathkeeper set"""
    o = BY_ID["oathkeepers"]
    return [unit_type(o["id"], s) for s in pool_slots(o)]
# TESTWUP units keep their own working EDU block as the template (weapons, projectile, formation match the model);
# stats and size still come from the CW role/tier (units.py)
TEMPLATE_OVERRIDE = {("hunters", "spear"): "tw_hunters_order_pikemen", ("hunters", "lcav"): "tw_hunters_order_mounted_skirmishers",
                     ("hunters", "bow"): "tw_hunters_order_archers", ("dawnguard", "xbow"): "tw_dawnguard_regiment_crossbowmen"}


def unit_type(order_id, slot_id):
    return f"ord_{order_id}_{slot_id}"


def display(order, slot_id):
    suffix = PLAIN[slot_id] if order.get("plain") else next(s[1] for s in SLOTS if s[0] == slot_id)
    return f"{order['name']} {suffix}"
