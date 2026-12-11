"""One unit's targets: stats from the level table (anchored on the Commonwealth professional of its role), its own
lean, men, hit points and price. Spec: "How it works / Stats" and "Prices"."""
import json
import os

from . import rules as R

HERE = os.path.dirname(os.path.abspath(__file__))
CAL_PATH = os.path.join(HERE, "calibration.json")
ROLES = ("sword", "spear", "halberd", "bow", "xbow", "gun", "cav", "cav_missile")
MISSILE_ROLES = {"bow", "xbow", "gun", "cav_missile"}
# a weapon is named by what it is, not by its line in the unit file:
# m_* the main melee weapon, r_atk the ranged weapon, s_* the second melee weapon (lance + sword: the sword)
CANON = ("m_atk", "m_chg", "r_atk", "s_atk", "s_chg")
DEF = ("arm", "dfn", "shd")
CAP = 63


def load_cal(path=CAL_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def _split(total, weights, fallback):
    """`total` (int) shared out by `weights`; the parts sum to it exactly. All-zero weights use `fallback`."""
    w = list(weights) if sum(weights) > 0 else list(fallback)
    if sum(w) <= 0:
        w = [0, 1, 0]                                   # nothing to copy a shape from: all defence skill
    raw = [total * x / sum(w) for x in w]
    parts = [int(x) for x in raw]
    for i in sorted(range(len(w)), key=lambda i: raw[i] - parts[i], reverse=True)[:total - sum(parts)]:
        parts[i] += 1
    return parts


def pri_ranged(row):
    """is the unit's first weapon line a missile (bow, gun, javelin)? Rows built by hand default to their role."""
    return row.get("pri_ranged", row["role"] in MISSILE_ROLES)


def layout(orig, ranged):
    """which weapon line ("pri" / "sec" / None) holds the main melee weapon m, the ranged one r, the second melee s"""
    sec = "sec" if orig["sec_atk"] > 0 else None
    if ranged:
        return {"m": sec, "r": "pri", "s": None}
    if orig["pri_atk"] <= 0 and sec:                    # "stat_pri no": the only weapon is the second line
        return {"m": "sec", "r": None, "s": None}
    return {"m": "pri", "r": None, "s": sec}


def canon(orig, ranged):
    """a unit's stats by what they are: the CANON weapons it has, armour, defence skill, the shield if it carries
    one, `def` (the three together) and morale"""
    lay = layout(orig, ranged)
    out = {"arm": orig["arm"], "dfn": orig["dfn"], "def": sum(orig[k] for k in DEF), "mor": orig["mor"]}
    if orig["shd"] > 0:
        out["shd"] = orig["shd"]
    if lay["m"]:
        out["m_atk"], out["m_chg"] = orig[lay["m"] + "_atk"], orig[lay["m"] + "_chg"]
    if lay["r"]:
        out["r_atk"] = orig["pri_atk"]
    if lay["s"]:
        out["s_atk"], out["s_chg"] = orig["sec_atk"], orig["sec_chg"]
    return out


def _raw(anchor, role, level, cal):
    """unrounded targets: the weapons the role has an anchor for, `def` (the defence total of a unit with a shield),
    `bare` (of one without: the armour + skill share of it) and morale.
    A second melee weapon the role has no anchor for follows the main one."""
    a, st, d = anchor[role], cal["step"], level - 2
    body, full = a["arm"] + a["dfn"], a["arm"] + a["dfn"] + a.get("shd", 0)
    total = max(0, full + d * st["def"])
    t = {"m_atk": _clamp(a["m_atk"] + d * st["atk"], 1, CAP),
         "m_chg": _clamp(a["m_chg"] + d * st["chg"], 0, CAP),
         "s_atk": _clamp(a.get("s_atk", a["m_atk"]) + d * st["atk"], 1, CAP),
         "s_chg": _clamp(a.get("s_chg", a["m_chg"]) + d * st["chg"], 0, CAP),
         "def": total, "bare": total * body / full if full > 0 else total,
         "mor": _clamp(a["mor"] + d * st["mor"], 1, CAP)}
    if "r_atk" in a:
        t["r_atk"] = _clamp(a["r_atk"] + d * st["missile"], 1, CAP)
    return t


def target(anchor, role, level, cal):
    a, t = anchor[role], _raw(anchor, role, level, cal)
    out = {k: R.half_up(v) for k, v in t.items() if k not in ("def", "bare")}
    parts = _split(R.half_up(t["def"]), [a.get(k, 0) for k in DEF], [0, 1, 0])
    out.update({k: min(CAP, v) for k, v in zip(DEF, parts)})
    return out


def _shape(orig, a, cap):
    """defence shares (armour, skill, shield): the role's, each moved toward the unit's own by `cap` at most.
    A unit with no shield has no shield share."""
    base = [a["arm"], a["dfn"], a.get("shd", 0) if orig["shd"] > 0 else 0]
    if sum(base) <= 0:
        base = [0, 1, 0]
    base = [x / sum(base) for x in base]
    own = [orig[k] for k in DEF]
    if sum(own) <= 0:
        return base
    return [max(0.0, b + _clamp(o / sum(own) - b, -cap, cap)) for b, o in zip(base, own)]


def plan_unit(orig, row, anchor, peer, cal):
    """the owned values to write for one unit ({} = leave it alone)"""
    if row.get("skip") or row.get("monster"):
        return {}
    out = {"men": R.men(row["tier"], row["size"], row["cavalry"])}
    if row["tier"] == "royal" and cal.get("royal_hp", 1) > 1:
        out["hp"] = cal["royal_hp"]
    elif row.get("hp_drop"):
        out["hp"] = 1
    role = row["role"]
    a, t = anchor[role], _raw(anchor, role, row["level"], cal)
    lay = layout(orig, pri_ranged(row))

    # a unit with no shield gets no shield share: its defence target is the armour + skill part
    # lean: up to lean_cap of the smaller side moves between the main melee attack and defence; their total stays
    m = lay["m"]
    t_def = t["def"] if orig["shd"] > 0 else t["bare"]
    def_total = R.half_up(t_def)
    if m:
        o_atk, o_def = orig[m + "_atk"], sum(orig[k] for k in DEF)
        shift = 0.0
        if o_atk + o_def > 0 and peer.get("m_atk", 0) > 0:
            ratio = (o_atk / max(1, o_def)) / max(0.01, peer["m_atk"] / max(1, peer.get("def", 0)))
            shift = _clamp((ratio - 1) * 0.5, -cal["lean_cap"], cal["lean_cap"]) * min(t["m_atk"], t_def)
        total = R.half_up(t["m_atk"] + t_def)
        atk = min(int(_clamp(R.half_up(t["m_atk"] + shift), 1, CAP)), total)
        def_total = total - atk
        out[m + "_atk"], out[m + "_chg"] = atk, R.half_up(t["m_chg"])
    parts = _split(max(0, def_total), _shape(orig, a, cal["lean_cap"]), [0, 1, 0])
    out.update({k: min(CAP, v) for k, v in zip(DEF, parts)})
    if lay["r"] and "r_atk" in t:                       # its charge field means nothing on a missile line: not ours
        out["pri_atk"] = R.half_up(t["r_atk"])
    if lay["s"]:
        out["sec_atk"], out["sec_chg"] = R.half_up(t["s_atk"]), R.half_up(t["s_chg"])
    if not orig.get("lock_morale"):
        out["mor"] = R.half_up(t["mor"])

    cost = R.price(row["level"])
    out["cost"] = cost
    if orig["cost"] > 0:
        out["upkeep"] = R.half_up(cost * _clamp(orig["upkeep"] / orig["cost"], 0.1, 1.0))
        out["custom"] = R.half_up(orig["custom"] * cost / orig["cost"])
    else:
        out["upkeep"] = R.half_up(cost * 0.25)
        out["custom"] = cost
    return out
