"""Who goes where: every unit's tier, home (rung + size class), level and role. Spec: "The rules".

    python -m tier_rebalance.table        writes table.json + review.md next to this file

Tiers: the user's pick in the unit viewer > the Keep store's tier where it differs from the viewer's (regional units:
their tier lives in castle_keep_lines.json) > the viewer's derived tier > rules.FALLBACK_TIER. Units marked for deletion
in the viewer are skipped. Nothing here writes to the viewer's files.
"""
import json
import os
import re
import sys
from collections import Counter

from . import edu as E
from . import rules as R

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
MOD = os.path.dirname(TOOLS)
TOOLKIT = os.path.join(os.path.dirname(MOD), "Medieval2-GUI-Toolkit")
EDB_PATH = os.path.join(MOD, "data", "export_descr_buildings.txt")
TEXT_PATH = os.path.join(MOD, "data", "text", "export_units.txt")
KEEP_PATH = os.path.join(TOOLS, "castle_keep_lines.json")
for p in (TOOLS, TOOLKIT):
    if p not in sys.path:
        sys.path.insert(0, p)

_POOL = re.compile(r'(?m)^\s*recruit_pool\s+"([^"]+)"[^\r\n]*?requires\s+([^\r\n]*)')
PEOPLE_GROUP = {"dunedain": "eneidain", "dwarves": "dwarves", "elves": "elves", "northmen": "northmen"}
PEOPLE_GATE = {"lore_elven": "elves", "REFUGEE_ELF": "elves", "lore_dwarven": "dwarves", "lore_dunedain": "eneidain",
               "REFUGEE_ENEIDAIN": "eneidain", "lore_northmen": "northmen", "REFUGEE_ORC": "uruks"}
REBEL_WORDS = [(("orc", "uruk", "snaga", "mordor", "goblin", "troll"), "uruks"), (("elf", "elven", "avari"), "elves"),
               (("dwar", "norgebor", "vault warden"), "dwarves"), (("rhudaur",), "rhudaur"),
               (("gondor", "amroth", "swan knight", "arnor"), "eneidain")]
GUN_WORDS = ("bullet", "musket", "arquebus", "pistol", "rifle")
SHOT_WORDS = ("bolt", "arrow", "stone", "bullet", "musket", "arquebus", "rifle")
POLE_WORDS = ("halberd", "bill", "voulge", "poleaxe", "two-hand", "greatsword", "great axe", "maul")
MONSTER_MOUNTS = ("chariot", "elephant", "mumak")
NOT_FACTIONS = {"slave", "commonwealth", "papal_states"}


def load_picks():
    p = os.path.join(TOOLKIT, "config", "tiers.json")
    if not os.path.isfile(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return {t["type"].lower(): t["tier"] for t in json.load(f).get("tiers", []) if t.get("source") == "SS6.3"}


def load_marks():
    p = os.path.join(TOOLKIT, "config", "to_delete.json")
    if not os.path.isfile(p):
        return set()
    with open(p, encoding="utf-8") as f:
        return {m["type"] for m in json.load(f).get("to_delete", []) if m.get("source") == "SS6.3"}


def load_keep_tiers(path=KEEP_PATH):
    """unit type -> the tier its Keep lines carry in castle_keep_lines.json (where the regional units' tiers live)"""
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        recs = json.load(f)
    seen = {}
    for r in recs:
        if isinstance(r, dict) and r.get("unit") and r.get("tier"):
            seen.setdefault(r["unit"], Counter())[r["tier"]] += 1
    return {u: c.most_common(1)[0][0] for u, c in seen.items()}


def load_gates(edb_path=EDB_PATH):
    """unit type -> hidden resources and event counters on its Commonwealth recruit lines"""
    with open(edb_path, encoding="latin-1") as f:
        edb = f.read()
    out = {}
    for unit, req in _POOL.findall(edb):
        fm = re.search(r"factions\s*\{([^}]*)\}", req)
        if not fm or "commonwealth" not in [x.strip() for x in fm.group(1).split(",")]:
            continue
        out.setdefault(unit, set()).update(re.findall(r"(?<!not )hidden_resource\s+(\w+)", req))
        out[unit].update(re.findall(r"(?<!not )event_counter\s+(\w+)", req))
    return out


def load_names(units, text_path=TEXT_PATH):
    with open(text_path, encoding="utf-16") as f:
        text = dict(re.findall(r"(?m)^\{([^}]+)\}([^\r\n]*)", f.read()))
    return {u["type"]: text.get(u["dictionary"], "") or u["type"] for u in units}


def _is_monster(u):
    mount = u["mount"].lower()
    return (u["category"] == "monster" or (u["hp"] > 1 and u["men"] <= 20)
            or any(w in mount for w in MONSTER_MOUNTS))


def _role(u, name):
    from cw_tiers import TIERS, VOLUNTEERS
    if u["type"] in TIERS:
        return TIERS[u["type"]][1]
    if u["type"] in VOLUNTEERS:
        return VOLUNTEERS[u["type"]]
    missile = u["pri"].get("missile", "").lower()
    # a shooter by class, or by a first weapon that is shot, not thrown (some crossbowmen are class skirmish);
    # javelins, throwing axes, bombs and a melee unit's pistols leave the unit a melee unit
    shooter = u["cls"] == "missile" or (any(w in missile for w in SHOT_WORDS) and "pistol" not in missile)
    if u["category"].startswith("cavalry"):
        return "cav_missile" if shooter else "cav"
    if shooter:
        if any(w in missile for w in GUN_WORDS):
            return "gun"
        return "xbow" if "bolt" in missile else "bow"
    low = name.lower()
    if any(w in low for w in POLE_WORDS):
        return "halberd"
    if u["cls"] == "spearmen" or u["pri"]["wtype"] == "spear" or "spear" in u["pri"]["tech"]:
        return "spear"
    return "sword"


def _tier(u, meta, picks, keep_tiers=()):
    """`meta` = this unit's own ss63meta entry; `keep_tiers` = load_keep_tiers()"""
    t = u["type"]
    if t.startswith("ord_"):
        _ord, order, slot = t.split("_", 2)
        if order in R.ROYAL_ORDERS:
            return "royal", "orders"
        if slot in R.ORDER_SLOT_TIER:
            return R.ORDER_SLOT_TIER[slot], "orders"
    if picks.get(t.lower()):
        return picks[t.lower()], "pick"
    if t in keep_tiers and keep_tiers[t] != meta.get("tier"):
        return keep_tiers[t], "keep"       # the viewer reads the stale tier table of unit_upgrade_data.nut first
    if meta.get("tier"):
        return meta["tier"], "derived"
    if t in R.FALLBACK_TIER:
        return R.FALLBACK_TIER[t], "fallback"
    return "", ""


def _home(u, m, gates, name):
    """(home id, size override or None, rule text, calls)"""
    t = u["type"]
    if t.startswith("ord_"):
        return "commonwealth", None, "knightly order", []
    owners = [f for f in u["own"] if f not in NOT_FACTIONS]
    if owners:
        return owners[0], None, "owned by " + owners[0], (["first owner of several"] if len(
            {R.RUNG.get(f) for f in owners}) > 1 else [])
    if "commonwealth" in u["own"]:
        if t not in R.NOT_REFUGEE:
            for g, people in PEOPLE_GATE.items():
                if g in gates:
                    return people, None, "recruit gate " + g, ["refugee / people unit"]
            for g in m.get("groups", []):
                if g in PEOPLE_GROUP:
                    return PEOPLE_GROUP[g], None, "people group " + g, ["refugee / people unit"]
        if m.get("regions"):
            n = m["regions"][0]
            return R.nation_home(n), None, "nation " + n, []
        if t.startswith("European "):
            return "europa", None, "Commonwealth mercenary", ["mercenaries at Europa level"]
        return "commonwealth", None, "Commonwealth", []
    low = (t + " " + name).lower()
    for words, people in REBEL_WORDS:
        if any(w in low for w in words):
            return people, 1.0 if people == "uruks" else None, "rebel-only, by name", ["rebel-only unit"]
    return "northmen", None, "rebel-only, default", ["rebel-only unit"]


def build(units, meta, picks, marks, gates, names, keep_tiers=()):
    marked = {m.lower() for m in marks}
    rows = {}
    for u in units:
        t = u["type"]
        name = names.get(t, t)
        row = {"name": name, "skip": ""}
        rows[t] = row
        if t.lower() in marked:
            row["skip"] = "marked"
        elif t in R.NEVER:
            row["skip"] = "never"
        elif u["category"] in ("siege", "ship"):
            row["skip"] = u["category"]
        elif "general_unit" in u["attributes"]:
            row["skip"] = "general"
        if row["skip"]:
            continue
        m = meta.get(t.lower(), {})
        tier, src = _tier(u, m, picks, keep_tiers)
        if not tier:
            row["skip"] = "no_tier"
            continue
        home, size, why, calls = _home(u, m, gates.get(t, set()), name)
        if src == "fallback":
            calls = calls + ["tier from the fallback table"]
        if src == "keep":
            calls = calls + ["tier from the Keep store"]
        rung = R.RUNG[home]
        row.update(tier=tier, tier_src=src, home=home, home_src=why, rung=rung,
                   size=size if size is not None else R.SIZE[home], level=R.TIER_NUM[tier] + rung,
                   role=_role(u, name), cavalry=u["category"].startswith("cavalry"), monster=_is_monster(u),
                   pri_ranged=u["pri"].get("missile", "") not in ("", "no"),
                   hp=u["hp"], hp_drop=home == "tanarukk" or t in R.HP_DROP_TYPES, call=calls)
    return rows


def build_live():
    from unitlib import ss63meta
    units = E.units(E.read())
    return build(units, ss63meta.load(MOD)["units"], load_picks(), load_marks(), load_gates(), load_names(units),
                 load_keep_tiers())


TIER_LABEL = {"volunteer": "Volunteer", "militia": "Militia", "prof": "Professional", "elite": "Elite", "royal": "Royal"}


def _md(title, note, items):
    out = ["## " + title, "", note, "", "| Unit | Tier | Follows | Why |", "|---|---|---|---|"]
    out += ["| %s | %s | %s | %s |" % (r["name"], TIER_LABEL[r["tier"]], r["home"], r["home_src"]) for r in items]
    return out + [""] if items else []


def review_text(rows, chains=()):
    """`chains`: (from type, to type) upgrade pairs whose target's tier is not above the source's"""
    live = [r for r in rows.values() if not r["skip"]]
    by = lambda f: sorted((r for r in live if f(r)), key=lambda r: (r["home"], r["name"]))
    out = ["# Tier rebalance: units to check", "",
           "Generated by `python -m tier_rebalance.table`. Units marked for deletion in the viewer are left out.", ""]
    out += _md("Hit points: drop to 1?", "Ordinary units with more than 1 hit point outside the Tanarukk. They keep "
               "their hit points until you say otherwise.",
               by(lambda r: r["hp"] > 1 and not r["monster"] and not r["hp_drop"]))
    out += _md("Tier from the fallback table", "No pick and no derived tier; the tier is the design's guess.",
               by(lambda r: r["tier_src"] == "fallback"))
    out += _md("Tier from the Keep line, not the viewer", "The viewer shows another tier for these (it reads an old "
               "table first). They keep the tier their Keep line had; pick a tier in the viewer to overrule.",
               by(lambda r: r["tier_src"] == "keep"))
    out += _md("Refugee and people units", "Commonwealth units that follow another people's rung and size.",
               by(lambda r: "refugee / people unit" in r["call"]))
    out += _md("Rebel-only units", "Placed by their name.", by(lambda r: "rebel-only unit" in r["call"]))
    out += _md("Shared between factions on different rungs", "They follow the first faction that owns them.",
               by(lambda r: "first owner of several" in r["call"]))
    none = sorted(r["name"] for r in rows.values() if r["skip"] == "no_tier")
    if none:
        out += ["## No tier anywhere", ""] + ["- " + n for n in none] + [""]
    if chains:
        out += ["## Upgrade chains out of tier order", "", "The upgrade window turns the first unit into the second, "
                "but the second is not a higher tier. Nothing was changed; say which to fix.", "",
                "| From | Tier | To | Tier |", "|---|---|---|---|"]
        out += ["| %s | %s | %s | %s |" % (rows[a]["name"], TIER_LABEL[rows[a]["tier"]], rows[b]["name"],
                                          TIER_LABEL[rows[b]["tier"]]) for a, b in chains] + [""]
    return "\n".join(out)


def write(rows, out_dir=HERE, chains=()):
    with open(os.path.join(out_dir, "table.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False, sort_keys=True)
    with open(os.path.join(out_dir, "review.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(review_text(rows, chains))


if __name__ == "__main__":
    rows = build_live()
    write(rows)
    print("skip:", dict(Counter(r["skip"] or "-" for r in rows.values())))
    print("tier from:", dict(Counter(r["tier_src"] for r in rows.values() if not r["skip"])))
    print("homes:", dict(Counter(r["home"] for r in rows.values() if not r["skip"]).most_common()))
    print("roles:", dict(Counter(r["role"] for r in rows.values() if not r["skip"])))
    print("monsters:", sum(1 for r in rows.values() if not r["skip"] and r["monster"]))
