"""ME plan 1, Task 1.3: stats on OUR scale for imported DaC units (DaC's numbers are about half of ours and never used).
A unit's tier comes from its stat composite (ep_common.score: atk + chg + arm + dfn + mor) ranked within its DaC faction,
never from cost (standing user rule). Its stats are the median of the target faction's existing recruitable units of the
same role and tier (falling back through similar roles, then the faction's group, then every Middle-earth faction).
New factions then get the user's strength targets (STRENGTH)."""
import os, sys, json, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from ep_common import edu_stats, score as _score, scale_to

KEYS = ("atk", "chg", "arm", "dfn", "mor")
GROUPS = {
    "men": ["gondor", "amroth", "arnor", "eriador", "rohan", "dale", "adunaim", "harad", "rhun", "thorns", "dominion"],
    "elves": ["eldar", "galadhrim", "silvan"],
    "dwarves": ["norgebor", "laconum", "alpenluin", "svart"],
    "orcs": ["yrch", "goblins", "uruks", "tanarukk"],
    "northmen": ["eriador", "rohan", "dale", "thorns"],          # lore.md: the Northmen factions
}
NEW_GROUP = {"lindon": "elves", "noldor": "elves", "scros": "orcs", "duergar": "dwarves", "dunland": "northmen",
             "variags": "northmen", "anduin": "northmen", "rhudaur": "men", "ondonti": "orcs"}
ROLE_FALLBACK = {"pike": ["spear", "polearm"], "polearm": ["spear", "pike"], "spear": ["polearm", "melee"],
                 "melee": ["spear"], "crossbow": ["bow", "skirmisher"], "bow": ["crossbow", "skirmisher"], "skirmisher": ["bow", "melee"],
                 "cav light": ["cav heavy", "cav special", "cav missile"], "cav heavy": ["cav light", "cav special"], "cav missile": ["cav light", "cav heavy"],
                 "cav special": ["cav heavy", "cav light"], "monster": ["melee"], "gun": ["crossbow", "bow"]}
STRENGTH = {  # user targets (design Part B), applied after the base median
    "lindon": {"base": ("group", "elves"), "score": 1.0, "men": 1.25, "cost": 1.0},
    "noldor": {"base": ("group", "elves"), "score": 1.0, "men": 1.25, "cost": 1.0},
    "duergar": {"base": ("strongest", "dwarves"), "score": 1.15, "men": 1.0, "cost": 1.15},
    "scros": {"base": ("faction", "yrch"), "score": 1.0, "men": 1.0, "cost": 1.0, "skill_over_armour": True},
    "dunland": {"base": ("group", "northmen"), "score": 1.0, "men": 1.0, "cost": 1.0},
    "variags": {"base": ("group", "northmen"), "score": 1.0, "men": 1.0, "cost": 1.0},
    "anduin": {"base": ("group", "northmen"), "score": 1.0, "men": 1.0, "cost": 1.0},
    "rhudaur": {"base": ("faction", "gondor"), "score": 1.0, "men": 1.0, "cost": 1.0},
    "ondonti": {"base": ("snapshot", None), "score": 1.0, "men": 1.0, "cost": 1.0},
}
SNAPSHOT = os.path.join(HERE, "ondonti_snapshot.json")
TIERS = ("militia", "prof", "elite")
_c = {}


def score(s):
    return _score(s)


def tier_of(stats, peers):
    """'militia' | 'prof' | 'elite': the third of `peers` (by score) that `stats` falls in."""
    ranked = sorted(score(p) for p in peers)
    pos = sum(1 for x in ranked if x < score(stats))
    return TIERS[min(2, pos * 3 // max(1, len(ranked)))]


def _pre_takeover_edu():
    """The live EDU with dac_takeover.py's 11 blocks put back as they were (the peers plan 1 measured), written to a cache
    file; None when the takeover is not applied."""
    man = os.path.join(HERE, "dac_takeover.json")
    prot = os.path.join(HERE, "me_protectorates_manifest.json")      # plan 4b: ', commonwealth' on shared units
    if not os.path.exists(man) and not os.path.exists(prot):
        return None
    edu = open(os.path.join(HERE, "..", "..", "data", "export_descr_unit.txt"), encoding="latin-1", newline="").read()
    if os.path.exists(prot):
        import me_protectorates
        edu = me_protectorates._own_edit(edu, json.load(open(prot, encoding="utf-8"))["owned_added"], False)
    for u in (json.load(open(man, encoding="utf-8"))["units"] if os.path.exists(man) else []):
        edu = edu.replace(u["new"], u["old"], 1)
    out = os.path.join(HERE, "_cache_pre_takeover_edu.txt")
    open(out, "w", encoding="latin-1", newline="").write(edu)
    return out


def ss_units():
    """{EDU type: {own, role, stats, men, cost}} of SS6.3's own (non-me_, no '<type> me' look clones) recruitable faction
    units, each with its tier."""
    if "u" not in _c:
        from me_roster_tables import units, SS
        from me_roster_proposal import role
        pre = _pre_takeover_edu()
        if pre:                                          # plan-1 stats were computed before dac_takeover.py
            st = edu_stats(pre)
            U = units(SS, texts=(open(pre, encoding="latin-1").read(),
                                 open(os.path.join(SS, "data", "text", "export_units.txt"), encoding="utf-16").read()))
        else:
            st = edu_stats()
            U = units(SS)
        out = {}
        for u in U:
            if u["type"].startswith(("me_", "gun_")) or u["type"].endswith(" me") or u["recruit"] == 0 or len(u["own"]) > 4 or u["type"] not in st:
                continue
            out[u["type"]] = {"own": u["own"], "role": role(u), "stats": st[u["type"]],
                              "men": int(u["men"]) if str(u["men"]).isdigit() else 0, "cost": u["cost"]}
        by_fac = {}
        for t, u in out.items():
            for f in u["own"]:
                by_fac.setdefault(f, []).append(u)
        for f, us in by_fac.items():
            peers = [u["stats"] for u in us]
            for u in us:
                u.setdefault("tier", {})[f] = tier_of(u["stats"], peers)
        _c["u"] = out
    return _c["u"]


def _median(us):
    d = {k: round(statistics.median(u["stats"][k] for u in us)) for k in KEYS}
    d["men"] = round(statistics.median(u["men"] for u in us))
    d["cost"] = round(statistics.median(u["cost"] for u in us))
    return d


def _pick(factions, role, tier):
    return [u for u in ss_units().values() for f in factions if f in u["own"] and u["role"] == role and u["tier"].get(f) == tier]


def target_stats(faction, role, tier, group, fallback=True):
    """Median stats (+ men, cost) of `faction`'s units of this role and tier; with fallback: similar roles, then the
    group, then every Middle-earth faction. None when nothing matches."""
    roles = [role] + (ROLE_FALLBACK.get(role, []) if fallback else [])
    use_group = bool(group) and (fallback or not faction)
    pools = ([[faction]] if faction else []) + ([GROUPS[group]] if use_group else [])
    if fallback:
        pools.append(sorted({f for g in GROUPS.values() for f in g}))
    for pool in pools:
        for r in roles:
            us = _pick(pool, r, tier)
            if us:
                return _median(us)
    return None


def _snapshot(role, tier):
    snap = json.load(open(SNAPSHOT, encoding="utf-8"))
    for r in [role] + ROLE_FALLBACK.get(role, []):
        if f"{r}|{tier}" in snap:
            return dict(snap[f"{r}|{tier}"])
    return target_stats(None, role, tier, "orcs")


def stats_for(faction, role, dac_stats, dac_peers, dac_men=None):
    """Our stats (atk chg arm dfn mor men cost) for a DaC unit joining `faction`."""
    tier = tier_of(dac_stats, dac_peers)
    rule = STRENGTH.get(faction)
    if rule is None:
        grp = next((g for g, fs in GROUPS.items() if faction in fs and g != "northmen"), "men")
        return target_stats(faction, role, tier, grp)
    kind, arg = rule["base"]
    if kind == "group":
        base = target_stats(None, role, tier, arg)
    elif kind == "faction":
        base = target_stats(arg, role, tier, NEW_GROUP[faction])
    elif kind == "strongest":
        cands = [m for m in (target_stats(f, role, tier, None, fallback=False) for f in GROUPS[arg]) if m]
        base = dict(max(cands, key=score)) if cands else dict(target_stats(None, role, tier, arg))
        # per-man stats from the strongest faction; head count from DaC's own unit (else the group) and cost from the
        # group's median priced per man: the strongest is often a hero unit (Lacon-Um's 15-man elite melee, a 7-man
        # elite crossbow) and the Dourhands came out 'freakishly small' (look-check 2026-11-24). Creatures ('monster')
        # keep the old numbers; unit_block gives them DaC's head count.
        if role != "monster":
            g = target_stats(None, role, tier, arg)
            men = dac_men or g["men"]
            base["cost"], base["men"] = round(g["cost"] * men / max(1, g["men"])), men
    else:
        base = _snapshot(role, tier)
    five = {k: base[k] for k in KEYS}
    if rule.get("skill_over_armour"):
        target = score(five)
        five = {"atk": five["atk"] * 1.1, "chg": five["chg"], "arm": five["arm"] * 0.8, "dfn": five["dfn"] * 1.1, "mor": five["mor"]}
        five = scale_to({k: round(v) for k, v in five.items()}, target)
    if rule["score"] != 1.0:
        five = scale_to(five, round(score(five) * rule["score"]))
    out = dict(five)
    out["men"] = round(base["men"] * rule["men"])
    out["cost"] = round(base["cost"] * rule["cost"])
    return out
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
