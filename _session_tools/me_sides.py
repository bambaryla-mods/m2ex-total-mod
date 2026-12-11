"""Who should hold unclaimed land: the rehome terrain rule plus the Middle-earth split (rebel land refill, 2026-12-03).
Single source for refill_plan.py (turn-0 owners) and gen_castle_data.py (castle `zone`), so the two never disagree.

User 2026-12-03: Adunaim start with all of Gondor; in Middle-earth the fitting land WEST of the Anduin is the beastmen's,
EAST of it the undead's (forest or desert alike); land that fits neither stays rebel. The realm -> side tables are
Claude's assignment (docs/superpowers/specs/2026-12-03-rebel-land-refill-design.md).
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rehome_plan import UNDEAD_REALMS, FOREST_MIN, DESERT_MIN, RING_MIN  # noqa: E402

MOD = os.path.dirname(HERE)
REALMS = os.path.join(MOD, "script", "ss63", "realm_data.nut")

GONDOR = {"Lamedon & Anfalas", "Lebennin", "Anorien", "Ithilien"}
WEST = {"Lindon", "The Shire", "Enedwaith", "Andrast", "Cardolan", "Eregion", "Angmar", "Rhudaur", "Gundabad",
        "Imladris", "Khazad-dum", "Westfold", "Isengard", "Kingsland", "Eastfold", "Lothlorien", "Anduin Vale"}
EAST = {"Harondor", "Umbar", "Dale & Erebor", "Rhovanion", "Dorwinion", "Rhun", "Far Rhun", "Iron Hills",
        "Grey Mountains", "Brown Lands"}   # Brown Lands: undead since 2026-11-24, east bank (castle zones only)
# held whole by a faction at turn 0, so the refill never touches them; their castle zones keep the plain rehome rule
# (2026-12-04 ruling: Mirkwood stays forest-zoned, it is the beastmen's own wood; Mordor, Khand and Harad are undead
# by that rule already)
HELD = {"Arthedain", "Dol Amroth", "Dunland", "Ered Luin", "Far Harad", "Khand", "Mordor", "Near Harad",
        "Northern Mirkwood", "Southern Mirkwood"}
KEEP = {"The Abyss"}   # the off-map holding area: stays as it is

_realm_of_sett = None


def realm_of_settlement(sett):
    """Realm region name (realm_data.nut `regions[].name`) of a settlement, or "" when it is in none."""
    global _realm_of_sett
    if _realm_of_sett is None:
        t = open(REALMS, encoding="utf-8").read()
        prov2sett = dict(re.findall(r'"([^"]+_Province)" : \{ settlement = "([^"]+)"', t))
        _realm_of_sett = {}
        for name, provs in re.findall(r'\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]+)\] \}', t):
            for p in re.findall(r'"([^"]+)"', provs):
                _realm_of_sett[prov2sett.get(p, p.replace("_Province", ""))] = name
    return _realm_of_sett.get(sett, "")


def base_zone(v, realm):
    """The rehome rule (rehome_plan.py / gen_castle_data.py before 2026-12-03): undead realms or desert outside the
    old-world north -> "undead", else forest -> "forest", else None."""
    oldworld_north = v["x"] >= 400 and v["y"] >= 450 and realm not in UNDEAD_REALMS
    desertish = v["desert"] >= DESERT_MIN or v["ring_desert"] >= RING_MIN
    if realm in UNDEAD_REALMS or (desertish and not oldworld_north):
        return "undead"
    if v["forest"] >= FOREST_MIN:
        return "forest"
    return None


_me_realms = None


def me_realms():
    """Every Middle-earth realm name (map/me_garrisons.py PEOPLE)."""
    global _me_realms
    if _me_realms is None:
        sys.path.insert(0, os.path.join(HERE, "map"))
        from me_garrisons import PEOPLE
        _me_realms = set(PEOPLE)
    return _me_realms


def zone_for(v):
    """Dark zone of a province (v = a province_terrain.json entry): "undead" | "forest" | None.
    East of the Anduin any fitting land is undead; elsewhere the rehome rule. A Middle-earth realm with no side in the
    tables above raises: a new realm must be placed on purpose."""
    realm = realm_of_settlement(v["settlement"]) or v.get("realm", "")
    if realm in me_realms() and realm not in GONDOR | WEST | EAST | HELD | KEEP:
        raise ValueError(f"Middle-earth realm {realm!r} has no side in me_sides")
    z = base_zone(v, realm)
    if realm in EAST and z is not None:
        return "undead"
    return z
