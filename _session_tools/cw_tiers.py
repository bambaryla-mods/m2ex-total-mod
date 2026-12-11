"""THE Commonwealth tier table (2026-11-22). One source of truth for cw_recruit_rules.py (EDB pools and gates),
cw_power_pass.py (stats) and gen_unit_upgrades.py (upgrade chains).
Spec: docs/features/2026-11-21-cw-power-pass.md, Revision 2 (user-approved unit table).

TIERS: EDU type -> (school, role, tier). tier: militia | prof | elite. role: sword | spear | halberd | bow | xbow | gun |
cav | cav_missile. Units not listed here are not tier-managed (native/renaissance/mixed lines, European, siege, generals).
VOLUNTEERS: EDU types of the bottom tier (no school; gone once the province has a school).
MIXED: mixed native companies that sit on a school's lines; their STATS follow the mixed rule (source level), except
MIXED_TIER_STATS (user: Thunderers + Elven Rifle Company are professional "they only picked up guns").
"""

T = {}


def add(school, tier, *pairs):
    for typ, role in pairs:
        assert typ not in T, typ
        T[typ] = (school, role, tier)


# ---------------- Polonus ----------------
add("polonus", "militia",
    ("Polish Swordsmen of Empire", "sword"),          # Pospolite Ruszenie with Swords
    ("Polish Halberdmen", "halberd"),                  # Pospolite Ruszenie with Halberds
    ("Polish Empire archers", "bow"),                  # Pospolite Ruszenie with Bows
    ("Polish Handgunners", "gun"),                     # Pospolite Ruszenie with Bandolety
    ("Polish Swordsmen of Empire mounted", "cav"),     # Pospolite Ruszenie Mounted
    ("Polish Mounted Crossbows", "cav_missile"))       # Pospolite Ruszenie Mounted Crossbows (batch 2, 2026-12-03)
add("polonus", "prof",
    ("Dismounted Polish Nobles", "sword"),             # Polonus Nobles
    ("Noble Spearmen", "spear"),                       # Ancestor Guard (was Papal Guard with Spears)
    ("Luchniki", "bow"),                               # Noble Archers (was Ruthenian Heavy Archers)
    ("Piechota", "gun"),
    ("Polish Nobles", "cav"))                          # Polonus Mounted Nobles
add("polonus", "elite",
    ("Dismounted Polish Knights", "sword"),            # Polonus Foot Knights
    ("Dismounted Armored Clergy", "sword"),            # Norse Armoured Foot Clergy
    ("Polish Knight Halberdiers", "halberd"),          # NEW
    ("Polish Knight Archers", "bow"),                  # NEW
    ("Polish Knights", "cav"), ("Heavy Hussars", "cav"), ("Late Hussars", "cav"), ("Armored Clergy", "cav"))

# ---------------- Britonus ----------------
add("britonus", "militia",
    ("British Swordsmen of Empire", "sword"),          # Support Infantry
    ("British Halberdmen", "spear"),                   # Support Spearmen
    ("British Empire archers", "bow"),                 # Support Archers
    ("British Handgunners", "gun"),                    # Support Handgunners
    ("British Swordsmen of Empire mounted", "cav"),    # Support Cavalry
    ("Dunedain Arquebusier Company", "gun"),           # mixed
    ("Northmen Bandolets", "gun"))                     # mixed
add("britonus", "prof",
    ("Thunderers", "gun"), ("Elven Rifle Company", "gun"),
    ("Privateer Hussars", "cav"),                      # Uhlans
    ("Cuirassiers", "cav"))                            # Mounted Cuirassiers
add("britonus", "elite",
    ("Greystokes Cuirassers", "sword"),                # Britonus Foot Knights
    ("Noble Pikemen", "spear"),                        # moved from Polonus (they look Scottish)
    ("Scottish Crossbowmen", "xbow"),                  # NEW
    ("Greystokes Rifles", "gun"),                      # Riflemen: best handgunners in the world
    ("Britonus Mounted Knights", "cav"))               # NEW

# ---------------- Romanus ----------------
add("romanus", "militia",
    ("Roman Swordsmen of Empire", "sword"), ("Roman Halberdmen", "spear"), ("Roman Empire archers", "bow"),
    ("Roman Handgunners", "gun"), ("Roman Swordsmen of Empire mounted", "cav"))
add("romanus", "prof",
    ("Roman legion", "sword"),                         # Hastati Maniple
    ("Northmen Legionnaires", "sword"), ("Legio Polonica", "sword"),
    ("Dunedain Legionnaires", "sword"),                # Eneidain Legionnaires
    ("Triarii", "spear"),
    ("Hastati Bowmen", "bow"),                         # NEW
    ("Triarii Handgunners", "gun"),                    # NEW
    ("Romanus Equites", "cav"))
add("romanus", "elite",
    ("Pretorian Guard", "sword"),                      # Praetorian Maniple
    ("Veteran Legions", "sword"),                      # Princeps Maniple
    ("Byzantine Guard Archers", "bow"),                # Archer Maniple
    ("Roman Arquebusiers", "gun"),                     # Arquebus Maniple
    ("Roman Medieval Praetorian Cavalry", "cav_missile"))  # Mounted Maniple

# ---------------- Burgher ----------------
add("burgher", "militia",
    ("Swordsmen of Empire", "sword"),                  # Hold Guard
    ("Halberdmen", "spear"),                           # City Guard
    ("Empire archers", "spear"),                       # Wall Guard (spearmen 2026-12-03)
    ("Burgher Town Watch", "gun"),
    ("Swordsmen of Empire mounted", "cav_missile"))    # Mounted Hold Guard (crossbows)
add("burgher", "prof",
    ("Swordsmen of Empire Hv", "sword"),               # Army Swords
    ("Polonus Professional Infantry", "sword"),
    ("Ostland spearman", "spear"),                     # Army Spears
    ("Polonus Professional Archers", "bow"),
    ("Burgher City Handguns", "gun"),                  # City Handguns (user: professional)
    ("Swordsmen of Empire mounted Hv", "cav"),         # Army Horses (lancers 2026-12-03)
    ("Polonus Professional Heavy Cavalry", "cav"))
add("burgher", "elite",
    ("Knights of origo", "sword"),                     # The Foot Knights of the Order
    ("dismounted Reiksguard", "sword"),                # Dismounted Sejmguard
    ("Order Spearmen", "spear"), ("Order Crossbowmen", "xbow"), ("Order Handgunners", "gun"),   # NEW
    ("Kislev Grifon legio", "cav"),                    # The Knights of the Order
    ("Reiksguard", "cav"))                             # Sejmguard Cavalry

TIERS = T
VOLUNTEERS = {"Outlaw Infantry": "sword", "Crusader Sergeants": "spear", "bord spe": "spear", "LuchnikiC": "bow",
              "Merc Cuirassiers": "cav_missile", "Wolosi": "cav_missile", "carlsson cav": "cav", "carlsson inf": "sword"}
MIXED = {"Dunedain Arquebusier Company", "Northmen Bandolets", "Elven Rifle Company", "Thunderers"}
MIXED_TIER_STATS = {"Thunderers", "Elven Rifle Company"}     # tier stats (prof), not source level
NEW_UNITS = {"Polish Knight Halberdiers", "Polish Knight Archers", "Scottish Crossbowmen", "Britonus Mounted Knights",
             "Hastati Bowmen", "Triarii Handgunners", "Order Spearmen", "Order Crossbowmen", "Order Handgunners"}
SCHOOLS = ("polonus", "britonus", "romanus", "burgher")
TIER_ORDER = ("militia", "prof", "elite")

# recruit pools (initial, per turn, max) per tier - spec Revision 2 "Recruitment rules"
POOLS = {"volunteer": (3, 1, 6), "militia": (2, 0.5, 4), "prof": (1, 0.25, 2), "elite": (1, 0.1, 1)}   # elite starts at 1 (user, option C)
# gates appended to the school line per tier (hidden resources set by script/ss63/schools.nut)
GATES = {"militia": ["cw_mil"], "prof": ["region_full", "region_noncap"], "elite": ["region_full", "region_cap"]}
VOLUNTEER_GATE = "cw_noschool"
NEW_RESOURCES = ["cw_noschool", "cw_mil", "region_cap", "region_noncap"]
