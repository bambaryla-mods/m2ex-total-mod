"""TESTWUP Phase 3 group table (2026-11-27; spec docs/superpowers/specs/2026-11-27-testwup-phase3-design.md).
UNITS: type -> (group, role, tier). Roles are cw_tiers roles (sword, spear, bow, xbow, cav, cav_missile) for the
Commonwealth units and me_stats roles (melee, spear, bow) for the Draugr. Tiers are the user's."""

GROUPS = {
    "cascadia": {"kind": "regional", "nation": "Cascadian", "regions": ["Sitka", "Vancouver", "Celilo"], "res": "prot_cascadia"},
    "republic": {"kind": "regional", "nation": "Republican", "regions": ["Louisville", "Detroit", "Chicago", "New_Orleans"],
                 "res": "prot_republic"},
    "yrchstomp": {"kind": "regional", "nation": "Yrch Stomper", "regions": ["Pueblo_Bonito", "Wanuskewin", "Omaha"],
                  "res": "prot_yrchstomp"},
    "ondonti_rem": {"kind": "regional", "nation": "Ondonti", "regions": ["Kurgan", "Ulytau", "Kimak", "Hildorien"],
                    "res": "prot_ondonti_rem"},
    "dawnguard": {"kind": "reward", "nation": None, "regions": [], "res": None},
    "hunters": {"kind": "reward", "nation": None, "regions": [], "res": None},
    "oathkeepers": {"kind": "reward", "nation": None, "regions": [], "res": None},
    "sejm_levy": {"kind": "reward", "nation": None, "regions": [], "res": None},
    "draugr": {"kind": "undead", "nation": None, "regions": [], "res": None},
}

UNITS = {
    "tw_cascadian_legion_swordsmen": ("cascadia", "sword", "prof"),
    "tw_cascadian_legion_archers": ("cascadia", "bow", "prof"),
    "tw_cascadian_legion_phalanx": ("cascadia", "spear", "prof"),
    "tw_cascadian_legion_cavalry": ("cascadia", "cav", "prof"),
    "tw_cascadian_legion_elite_infantry": ("cascadia", "sword", "elite"),
    "tw_cascadian_legion_swordmasters": ("cascadia", "sword", "elite"),
    "tw_cascadian_legion_elite_archers": ("cascadia", "bow", "elite"),
    "tw_cascadian_legion_elite_cavalry": ("cascadia", "cav", "elite"),
    "tw_cascadian_legion_knights": ("cascadia", "cav", "elite"),
    "tw_republican_guard": ("republic", "sword", "prof"),
    "tw_republican_guard_pikemen": ("republic", "spear", "prof"),
    "tw_republican_guard_archers": ("republic", "bow", "prof"),
    "tw_republican_guard_lancers": ("republic", "cav", "prof"),
    "tw_yrch_stompers": ("yrchstomp", "sword", "elite"),
    "tw_yrch_stomper_plate_warriors": ("yrchstomp", "sword", "elite"),
    "tw_yrch_stomper_plate_cavalry": ("yrchstomp", "cav", "elite"),
    "tw_ondonti_remnant_infantry": ("ondonti_rem", "sword", "prof"),
    "tw_ondonti_remnant_crushers": ("ondonti_rem", "sword", "prof"),
    "tw_ondonti_remnant_guards": ("ondonti_rem", "spear", "prof"),
    "tw_ondonti_remnant_crossbowmen": ("ondonti_rem", "xbow", "prof"),
    "tw_ondonti_knights": ("ondonti_rem", "cav", "prof"),
    "tw_dawnguard_regiment": ("dawnguard", "sword", "elite"),
    "tw_dawnguard_regiment_crossbowmen": ("dawnguard", "xbow", "elite"),
    "tw_dawnguard_regiment_knights": ("dawnguard", "cav", "elite"),
    "tw_hunters_order_infantry": ("hunters", "sword", "prof"),
    "tw_hunters_order_pikemen": ("hunters", "spear", "prof"),
    "tw_hunters_order_archers": ("hunters", "bow", "prof"),
    "tw_hunters_order_cavalry": ("hunters", "cav", "prof"),
    "tw_hunters_order_mounted_skirmishers": ("hunters", "cav_missile", "prof"),
    "tw_oathkeepers": ("oathkeepers", "sword", "elite"),
    "tw_oathkeeper_crossbowmen": ("oathkeepers", "xbow", "elite"),
    "tw_oathkeeper_knights": ("oathkeepers", "cav", "elite"),
    "tw_sejm_levy_infantry": ("sejm_levy", "sword", "prof"),
    "tw_sejm_levy_archers": ("sejm_levy", "bow", "prof"),
    "tw_sejm_levy_veterans": ("sejm_levy", "sword", "prof"),
    "tw_sejm_levy_patrolmen": ("sejm_levy", "cav", "prof"),
    "tw_draugr": ("draugr", "melee", "prof"),
    "tw_draugr_archers": ("draugr", "bow", "prof"),
    "tw_draugr_spearmen": ("draugr", "spear", "prof"),
}

# Draugr: the undead unit whose recruit lines (Task 2) and cost they copy (spec: Tomb Guard; a prof undead melee unit for
# the spearmen, there is no prof undead spear unit; Tomb Skeleton Archers for the archers)
DRAUGR_TEMPLATE = {"tw_draugr": "Tomb Guard", "tw_draugr_spearmen": "Undead Grave Guard Halberdiers",
                   "tw_draugr_archers": "Tomb Skeleton Archers"}

# whose EDB lines each Draugr copies (outside the castle_keep chain, which castle_keep.py regenerates). Grave Guard
# Halberdiers has only two near-zero pool lines, so the spearmen recruit like the Draugr (Task 2 ruling).
DRAUGR_LINES = {"tw_draugr": "Tomb Guard", "tw_draugr_spearmen": "Tomb Guard", "tw_draugr_archers": "Tomb Skeleton Archers"}


def of(group):
    return [t for t, (g, _r, _t) in UNITS.items() if g == group]
