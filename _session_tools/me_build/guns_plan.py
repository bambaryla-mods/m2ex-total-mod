"""ME plan 2 (gun units), the planner: every decision about the 56 gun units, read-only over the live files.
plan() -> {"units": [...56], "recrew": [...], "models": [...]} ; python guns_plan.py prints the table.

Rules (spec Part C + plan 2):
- arquebusiers = the DaC source's first look (armour_ug_models[0], already imported by plan 1 as me_<slug>) with the
  Arquebusiers' gun (build_gunmen GUNS['musket'], Ostland handgun on MTW2_Musket, the gun of Gondor Arquebusiers);
  riflemen = the source look with the Greystokes rifle (GUNS['rifle'], bayonet secondary, MTW2_Fast_Musket/MTW2_Pike);
- cannon crews = the people's cheapest (by stat score, never cost) one-handed foot unit with a DaC look, shields
  hidden, on the crew skeleton of the unit it serves; Moria and Blue-Crag use DaC's own goblin siege crews;
- an existing gun unit of the same kind in the people's faction is RE-MODELLED (type, stats, recruit lines kept; model,
  display name, card change); bandolet units become arquebusiers; other existing gunpowder artillery keeps its unit and
  takes the people's new crew;
- new units: EDU type = dictionary = gun_<people>_arq|rifle|cannon; models gun_<people>_arq|rifle and crews
  gun_<people>_crew[_<skeleton tag>] (EDU types never start with me_: unit_templates.py --fix-edb rebuilds every me_
  recruit line from unit_templates.json and would drop ours);
  owned by the faction only (the Commonwealth's protectorate wiring is plan 4b)."""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import guns_people as gp
from ep_common import slug, score
from modeldb import parse

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
EDU, EDB = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "export_descr_buildings.txt")
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
rd = lambda p: open(p, encoding="latin-1", newline="").read()

# existing gun units of the 22 peoples' factions that the new unit of that kind REPLACES (re-modelled in place)
REPLACE = {
    ("gondor", "arq"): "Gondor Arquebusiers", ("arthedain", "arq"): "Arnor Arquebusiers",
    ("amroth", "arq"): "Dol Amroth Arquebusiers", ("rohan", "arq"): "Rohan Bandolet Infantry",
    ("dale", "arq"): "Dale Bandolet Infantry", ("eriador", "arq"): "Eriador Bandolet Infantry",
    ("mordor", "arq"): "Uruk Arquebusiers", ("moria", "arq"): "Goblin Bandolet Infantry",
    ("lorien", "arq"): "Lorien Bandolet Infantry",
    ("imladris", "rifle"): "Eldar Riflemen", ("dorwinion", "rifle"): "Thorn Riflemen", ("isengard", "rifle"): "Yrch Riflemen",
    ("mordor", "crew"): "Mordor Cannon", ("isengard", "crew"): "Isengard Cannon",
}
# other gunpowder artillery of those factions: unit stays, its crew becomes the people's gunners
RECREW = {
    "Eldar Serpentine": "imladris", "Woodland Serpentine": "woodland", "Lorien Serpentine": "lorien",
    "Lorien Rocket Launcher": "lorien", "Goblin Rocket Launcher": "moria", "Isengard Mortar": "isengard",
    "NE Culverin": "isengard", "Rocket Launcher": "isengard", "Gondor Mortar": "gondor", "Arnorian Mortar": "arthedain",
    "Dol Amroth Mortar": "amroth", "Rohirrim Ribault": "rohan", "Dale Ribault": "dale", "Eriador Ribault": "eriador",
    "Thorn Rocket Launcher": "dorwinion", "Thorn Serpentine": "dorwinion",
}
# Erynnor Riflemen (silvan) stays: the Woodland Realm gets no riflemen (spec Part C, Claude's call kept)
KEEP = {"Erynnor Riflemen"}
# fief keywords inside multi-people factions (spec Part D's split, Claude's call)
KEYWORDS = {"lebennin": r"lebennin|pelargir|lossarnach", "lamedon": r"lamedon|anfalas|pinnath|blackroot|ringl|ethring",
            "cardolan": r"cardolan|tharbad"}
CORE_EXCLUDES = {"gondor": ("lebennin", "lamedon"), "eriador": ("cardolan",)}
DAC_CREWS = {"moria": "moria_catapult_crew"}   # Blue-Crag: goblin meshes mis-animate on the crew skeleton (user round 2) -> CREW_MODEL
CREW_MOUNT_FROM = "arnor_cannon_crew_ost"          # MTW2_Crew_Basilisk + sword: every faction gun crew uses it
CANNON_TEMPLATE = "Mordor Cannon"
GUN_TEMPLATE = {"archery_range": "Gondor Arquebusiers", "marksmans_range": "Uruk Arquebusiers"}
RIFLE_TEMPLATE = "Thorn Riflemen"
ARQ_TEMPLATE = "Gondor Arquebusiers"
TINT = {"moria": "dark", "gundabad": "dark", "bluecrag": "dark", "isengard": "dark",
        "imladris": "gold", "lorien": "gold", "woodland": "gold", "noldor": "gold", "lindon": "gold"}
# user answers 2026-11-25: display-name overrides; Lebennin's and Lamedon & Anfalas' gun units recruit only in their own
# fief, gated by a STATIC hidden resource on the fief realm's provinces (plan 4b's prot_<key> is set by script only
# where the Commonwealth established a protectorate, so it cannot gate Gondor's own lines)
NAMES = {"Goblin Arquebusiers": "Moria Arquebusiers"}
# user's gun look-check 2026-11-25: (people, kind) -> (look model, the unit that wears it, its dictionary for the info
# picture). Dol Amroth's arquebusiers had Gondor's Anorien Wardens look; Lebennin's riflemen looked like Gondor's
SOURCE_MODEL = {("amroth", "arq"): ("gondor_dol_amroth_archers", "Amrothian Archers", "Amrothian_Archers"),
                ("lebennin", "rifle"): ("me_gondor_lebennin_guardsmen", "Lebennin Marines", "me_lebennin_marines")}
# crew picks the user rejected: Imladris had Dunedain spearmen (Lindon Longspears' look) -> elf swordsmen
CREW_MODEL = {"imladris": ("me_quendi_sword", "Elf Nobel"),
              "bluecrag": ("me_swords_rath", "me_swords_of_rath")}     # an orc of Rath (human skeleton), not a goblin
# artillery with no officer: Scros' only officer model is a mace orc, odd among a gun crew (user look-check round 2)
NO_CREW_OFFICERS = set()     # (bluecrag was here; user: the officer was not the problem)
FIEF = {"lebennin": "fief_lebennin", "lamedon": "fief_lamedon"}
FIEF_REALM = {"lebennin": "Lebennin", "lamedon": "Lamedon & Anfalas"}      # realm_data names


def fief_provinces():
    """{fief resource: [province ids]} from the live realm_data.nut."""
    t = open(os.path.join(SS, "script", "ss63", "realm_data.nut"), encoding="utf-8").read()
    realms = {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in
              re.finditer(r'name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\]', t)}
    return {FIEF[k]: realms[name] for k, name in FIEF_REALM.items()}


HIDE_RX = re.compile(r"quiver|pfeile|arrow|bolts|kalchan", re.I)
DONOR_RX = re.compile(r"head|golova|face|eyes|hair|helmet|helm", re.I)
TRINKET_RX = re.compile(r"brosch|broach|broche|kashelek|sumka|sidebag|pouch|purse|\bbag", re.I)
TEMPLATE_FACTION = {"lindon": "eldar", "noldor": "galadhrim", "scros": "yrch", "anduin": "dale"}   # build_new_units'
NEW_MEN = {"lindon": 1.25, "noldor": 1.25}        # me_stats.STRENGTH men x (bigger elf units at a similar price)
KIND_WORD = {"arq": "Arquebusiers", "rifle": "Riflemen", "crew": "Cannon"}
_c = {}


def _get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def _lst(b, k):
    return [x.strip() for x in _get(b, k).split(",") if x.strip()]


def blocks():
    """EDU type -> its block (up to the first blank line: comment runs after a block are not part of it)."""
    if "b" not in _c:
        out = {}
        for b in re.split(r"\r?\n(?=type\s)", rd(EDU)):
            m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
            if m:
                out.setdefault(m.group(1).strip(), re.split(r"\r?\n[ \t]*\r?\n", b, 1)[0])
        _c["b"] = out
    return _c["b"]


def models():
    if "m" not in _c:
        out = {}
        for e in parse(rd(DB))[2]:
            out.setdefault(e["name"].lower(), e)
        _c["m"] = out
    return _c["m"]


def recruited():
    if "r" not in _c:
        _c["r"] = set(re.findall(r'recruit_pool\s+"([^"]+)"', rd(EDB)))
    return _c["r"]


def texts():
    if "t" not in _c:
        _c["t"] = {m.group(1).lower(): m.group(2) for m in
                   re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read())}
    return _c["t"]


def display(t):
    return texts().get(_get(blocks()[t], "dictionary").lower(), t).strip()


def gun_level(fac):
    """The faction's top castle missile level: marksmans_range when its requires list names the faction, else
    archery_range (which every culture of the 22 peoples can build)."""
    m = re.search(r"(?m)^\s*marksmans_range castle\s+requires factions \{([^}]*)\}", rd(EDB))
    return "marksmans_range" if fac in [x.strip() for x in m.group(1).split(",")] else "archery_range"


def in_people(name, key, fac):
    n = name.lower()
    if key in KEYWORDS:
        return bool(re.search(KEYWORDS[key], n))
    return not any(re.search(KEYWORDS[k], n) for k in CORE_EXCLUDES.get(fac, ()))


def look_model(b):
    ug = _lst(b, "armour_ug_models")
    return ug[0] if ug else _lst(b, "soldier")[0]


KIND_RANK = {"one-handed": 0, "spear": 1}


def crew_candidates(p):
    """[(score, type, look model)] of the people's recruitable foot melee units, best crew first. 'Cheap' = the
    militia band: stat score (never cost) within 1.5x the people's lowest; inside it one-handed before spear, a DaC
    (me_) look before an SS6.3 one, then lowest score. No one-handed/spear unit in the band: the cheapest
    one-handed/spear unit; none at all: the cheapest unit."""
    from build_models import weapon_kind
    out = []
    for t, b in blocks().items():
        own = _lst(b, "ownership")
        if p["faction"] not in own or _get(b, "category") != "infantry" or _get(b, "class") == "missile":
            continue
        if _get(b, "mount") or t not in recruited() or re.search(r"general|bodyguard|spawn", t + " " + _get(b, "attributes"), re.I):
            continue
        if not in_people(display(t) + " " + t, p["key"], p["faction"]):
            continue
        lm = look_model(b)
        e = models().get(lm.lower())
        if not e or not e["mounts"]:
            continue
        kind = weapon_kind(e["mounts"][0]["pskel"])
        pri, arm, men = _lst(b, "stat_pri"), _lst(b, "stat_pri_armour"), _lst(b, "stat_mental")
        n = lambda x: int(re.match(r"\d+", x).group(0))       # tolerate glued junk ('3 no' in one block)
        s = score({"atk": n(pri[0]), "chg": n(pri[1]), "arm": n(arm[0]), "dfn": n(arm[1]), "mor": n(men[0])})
        out.append((s, t, lm, kind))
    if not out:
        return []
    low = min(x[0] for x in out)
    rank = lambda x: (KIND_RANK.get(x[3], 9), not x[2].lower().startswith("me_"), x[0], x[1])
    band = sorted((x for x in out if x[0] <= 1.5 * low and x[3] in KIND_RANK), key=rank)
    rest = sorted((x for x in out if x not in band and x[3] in KIND_RANK), key=lambda x: (x[0], rank(x)))
    other = sorted((x for x in out if x[3] not in KIND_RANK), key=lambda x: (x[0], x[1]))
    return [(s, t, lm) for s, t, lm, _ in band + rest + other]


def gun_source(dac_type):
    import dac_import as di
    u = di.dac_unit(dac_type)
    name = "me_" + slug(u["look_models"][0])
    assert name in models(), f"{dac_type}: look {name} not in SS6.3's modeldb (plan 1 imports it)"
    return name, u


def people_by_key():
    return {p["key"]: p for p in gp.people()}


def plan():
    P = people_by_key()
    units, recrew = [], []
    for key, kind in gp.unit_specs():
        p = P[key]
        fac = p["faction"]
        old = REPLACE.get((key, kind))
        model = f"gun_{key}_{kind}"
        u = {"key": key, "kind": kind, "faction": fac, "people": p["people"], "model": model,
             "status": "remodel" if old else "new"}
        if old:
            u.update(type=old, dictionary=_get(blocks()[old], "dictionary"), old_name=display(old))
            u["name"] = re.sub(r"Bandolet Infantry", "Arquebusiers", display(old))
            u["name"] = NAMES.get(u["name"], u["name"])
        else:
            t = f"gun_{key}_{'cannon' if kind == 'crew' else kind}"    # the crew MODEL is gun_<key>_crew
            u.update(type=t, dictionary=t, name=f"{p['stem']} {KIND_WORD[kind]}")
        if kind in ("arq", "rifle"):
            if (key, kind) in SOURCE_MODEL:
                src, src_unit, src_dict = SOURCE_MODEL[(key, kind)]
                u.update(source_dac=src_unit, source_model=src, gun="musket" if kind == "arq" else "rifle",
                         tint=TINT.get(key), source_dictionary=src_dict)
            else:
                src, du = gun_source(p[kind])
                u.update(source_dac=p[kind], source_model=src, gun="musket" if kind == "arq" else "rifle",
                         tint=TINT.get(key), source_dictionary="me_" + slug(du["dictionary"]))
            # the EDU block is copied from the faction's own unit of the kind, else the kind's template
            u["template"] = old or _own_gun_unit(fac, kind) or (RIFLE_TEMPLATE if kind == "rifle" else ARQ_TEMPLATE)
            # recruit lines: next to the faction's own gun unit's lines, else the level template's
            u["recruit_template"] = old or _own_gun_unit(fac) or GUN_TEMPLATE[gun_level(fac)]
        else:
            u["crew"] = f"gun_{key}_crew"
            u["template"] = old or CANNON_TEMPLATE
            u["recruit_template"] = old or _own_artillery(fac) or CANNON_TEMPLATE
        units.append(u)
    for t, key in RECREW.items():
        if t in blocks():
            recrew.append({"type": t, "key": key, "faction": P[key]["faction"], "old_crew": _lst(blocks()[t], "soldier")[0]})
    return {"units": units, "recrew": recrew, "crews": crew_plan(units, recrew)}


def _own_gun_unit(fac, kind=None):
    for (k, kd), t in REPLACE.items():
        if kd in ((kind,) if kind else ("arq", "rifle")) and people_by_key()[k]["faction"] == fac:
            return t
    return None


def _own_artillery(fac):
    for t in list(RECREW) + [v for (k, kind), v in REPLACE.items() if kind == "crew"]:
        b = blocks().get(t)
        if b and _lst(b, "ownership") == [fac] and t in recruited():
            return t
    return None


def crew_plan(units, recrew):
    """One crew entry per people + one per extra crew skeleton an existing unit needs (NE Culverin, Rocket Launcher)."""
    base = models()[CREW_MOUNT_FROM.lower()]["mounts"][0]
    P = people_by_key()
    out = []
    for u in units:
        if u["kind"] != "crew":
            continue
        p = P[u["key"]]
        if u["key"] in DAC_CREWS:
            src = {"origin": "dac", "model": DAC_CREWS[u["key"]], "from_type": None}
        elif u["key"] in CREW_MODEL:
            src = {"origin": "live", "model": CREW_MODEL[u["key"]][0], "from_type": CREW_MODEL[u["key"]][1]}
        else:
            c = crew_candidates(p)
            if not c:
                src = {"origin": "none", "model": None, "from_type": None}
            else:
                src = {"origin": "live", "model": c[0][2], "from_type": c[0][1], "score": c[0][0],
                       "alternatives": [x[1] for x in c[1:4]]}
        out.append(dict(src, name=u["crew"], key=u["key"], faction=u["faction"], mount=base))
    by_key = {c["key"]: c for c in out}
    for r in recrew:
        old = models()[r["old_crew"].lower()]["mounts"][0]
        if (old["pskel"], tuple(old["pri"])) != (base["pskel"], tuple(base["pri"])):
            tag = slug(old["pskel"].replace("MTW2_Crew_", ""))
            name = f"gun_{r['key']}_crew_{tag}"
            if name not in {c["name"] for c in out}:
                out.append(dict(by_key[r["key"]], name=name, mount=old))
            r["new_crew"] = name
        else:
            r["new_crew"] = f"gun_{r['key']}_crew"
    return out


def derived_gun_units():
    """Every gunpowder unit (gun or artillery) owned ONLY by one of the 22 peoples' factions - what REPLACE/RECREW/KEEP
    must cover (a test compares the two)."""
    facs = {p["faction"] for p in gp.people()}
    out = set()
    for t, b in blocks().items():
        own = [f for f in _lst(b, "ownership") if f not in ("slave", "commonwealth")]   # 4b: CW protectorates share them
        if not own or not set(own) <= facs or t.startswith("gun_"):
            continue
        txt = _get(b, "stat_pri") + _get(b, "stat_sec") + _get(b, "attributes")
        if re.search(r"gunpowder|musket_bullet", txt) and (_get(b, "engine") or "gunmen" in _get(b, "attributes")
                                                          or "musket_bullet" in txt):
            out.add(t)
    return out


if __name__ == "__main__":
    X = plan()
    for u in X["units"]:
        print(f"{u['status']:8s} {u['faction']:8s} {u['kind']:5s} {u['type']:28s} -> {u['name']:26s} model={u['model']:22s}"
              f" src={u.get('source_model', u.get('crew'))} tpl={u['template']} rec={u['recruit_template']}")
    print()
    for c in X["crews"]:
        print(f"crew {c['name']:28s} {c['origin']:5s} {c['model']} from {c.get('from_type')} score={c.get('score')} "
              f"alt={c.get('alternatives')} skel={c['mount']['pskel']}")
    print()
    for r in X["recrew"]:
        print(f"recrew {r['type']:24s} {r['old_crew']:30s} -> {r['new_crew']}")
    d = derived_gun_units()
    cov = set(REPLACE.values()) | set(RECREW) | KEEP
    print("\nderived not covered:", sorted(d - cov), "\ncovered not derived:", sorted(cov - d))
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
