"""Shared rules for the Europa rebuild + Native Protectorates (2026-11-23).
Spec: docs/features/2026-11-23-europa-protectorates-design.md; plan Task 1.

Stats are dicts {atk, chg, arm, dfn, mor} = stat_pri attack/charge, stat_pri_armour armour/defence (shield excluded),
stat_mental morale. score() = their sum, the same measure as cw_tiers (militia ~56, prof ~87, elite ~108)."""
import os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cw_tiers import TIERS, SCHOOLS

EDU = os.path.join(HERE, "..", "data", "export_descr_unit.txt")
KEYS = ("atk", "chg", "arm", "dfn", "mor")
# escalation ladder (user-confirmed 2026-11-23): window index 1..5
ESC = ["ESC_ANGMAR", "ESC_MORDOR", "ESC_LEVIES", "ESC_GOBLINS", "ESC_DOMINION"]
# copy of gen_unit_upgrades.ROLE_FALLBACK (that script runs on import, so it can't be imported)
ROLE_FALLBACK = {'halberd': ['spear', 'sword'], 'spear': ['halberd', 'sword'], 'sword': ['halberd'],
                 'xbow': ['bow'], 'bow': ['xbow'], 'cav_missile': ['cav'], 'cav': ['cav_missile'], 'gun': []}
EU_TARGET = {"militia": 40, "prof": 56, "elite": 87}
MERC_FACTOR = 0.9


def window_open(on, off, fired):
    """on/off: 1-based ESC indexes, None = from the start / never closes. fired: set of counters that reached 1."""
    if on is not None and ESC[on - 1] not in fired:
        return False
    return off is None or ESC[off - 1] not in fired


def score(s):
    return sum(s[k] for k in KEYS)


def merc_cut(s):
    return {k: max(1, round(s[k] * MERC_FACTOR)) for k in KEYS}


def scale_to(s, target):
    f = target / max(1, score(s))
    out = {k: max(1, round(s[k] * f)) for k in KEYS}
    diff = target - score(out)
    big = max(KEYS, key=lambda k: out[k])        # absorb rounding on the largest stat
    out[big] = max(1, out[big] + diff)
    return out


def slug(name):
    a = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", a.lower()).strip("_")


_edu_cache = {}


def edu_stats(edu_path=EDU):
    """EDU type -> stats dict, for every type with the three stat lines."""
    if edu_path in _edu_cache:
        return _edu_cache[edu_path]
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", open(edu_path, encoding="latin-1").read()):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m:
            continue
        f = lambda k: [x.strip() for x in (re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b) or [None, ""])[1].split(",")]
        pri, arm, men = f("stat_pri"), f("stat_pri_armour"), f("stat_mental")
        try:
            out[m.group(1)] = {"atk": int(pri[0]), "chg": int(pri[1]), "arm": int(arm[0]), "dfn": int(arm[1]), "mor": int(men[0])}
        except (ValueError, IndexError):
            continue
    _edu_cache[edu_path] = out
    return out


def cw_average(role, tier, edu_path=EDU):
    """Mean over the four CW schools (each school weighted equally) of their units of this role and tier, from the
    live EDU. Falls back through ROLE_FALLBACK when no school has the role at that tier."""
    st = edu_stats(edu_path)
    for r in [role] + ROLE_FALLBACK.get(role, []):
        per_school = []
        for school in SCHOOLS:
            us = [st[t] for t, (s, rr, ti) in TIERS.items() if s == school and rr == r and ti == tier and t in st]
            if us:
                per_school.append({k: sum(u[k] for u in us) / len(us) for k in KEYS})
        if per_school:
            return {k: round(sum(p[k] for p in per_school) / len(per_school)) for k in KEYS}
    raise KeyError((role, tier))
