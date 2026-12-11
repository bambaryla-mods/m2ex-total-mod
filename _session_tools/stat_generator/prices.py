"""Prices on vanilla's scale (user 2026-12-09): a rule fitted on vanilla's own units, applied to generated numbers.

Per class (foot / cavalry x melee / missile): cost / (men x hit points) = b0 + b x power, power = main attack + half
the second number (melee of a missile unit, else charge) + defence (armour + skill + shield) + morale. One combined
number fitted best (2026-12-09: anchors within 10%, rank correlation 0.88; separate features gave attack a negative
weight); b is kept >= 0, so more of anything never costs less. The cost
is rounded to 10 and clamped to vanilla's cheapest / dearest unit; upkeep, weapon and armour upgrades follow
vanilla's median ratios to the cost; the custom-battle price is the cost (as in vanilla).
"""
import numpy as np

from stat_generator import facts as F
from tier_rebalance import edu as E

CLASSES = ((False, False), (False, True), (True, False), (True, True))     # (cavalry, missile)


def numbers(u):
    """the generator's keys from a facts.parse unit"""
    return {"men": u["men"], "hp": u["hp"], "pri_atk": u["pri"]["atk"], "pri_chg": u["pri"]["chg"],
            "sec_atk": u["sec"]["atk"], "sec_chg": u["sec"]["chg"], "arm": u["arm"], "dfn": u["dfn"], "shd": u["shd"],
            "mor": u["mor"]}


def _x(n, missile):
    if missile:
        atk, second = n["pri_atk"], n.get("sec_atk", 0)
    elif n["pri_atk"] or not n.get("sec_atk"):
        atk, second = n["pri_atk"], n.get("pri_chg", 0)
    else:                               # main slot empty (beasts fighting with the second slot): that slot counts
        atk, second = n["sec_atk"], n.get("sec_chg", 0)
    return [atk + second / 2.0 + n["arm"] + n["dfn"] + n["shd"] + n["mor"]]


def _size(n):
    return max(1, n["men"]) * max(1, n.get("hp", 1))


def _vanilla(data, tb):
    """[(numbers, cavalry, missile, cost fields)] of vanilla's fighting units with a price"""
    costs = E.read_fields(data)
    out = []
    for u in F.parse(data):
        if u["category"] not in ("infantry", "cavalry") or u["men"] <= 0:
            continue
        c = costs.get(u["type"], {})
        if c.get("cost", 0) <= 0:
            continue
        f = F.classify(u, tb, u["type"])
        out.append((numbers(u), f["cavalry"], bool(f["pri_missile"]), dict(c, type=u["type"], beast="crew" in f)))
    return out


def _nonneg_fit(X, y):
    keep = list(range(X.shape[1]))
    while True:
        A = np.column_stack([np.ones(len(y))] + [X[:, j] for j in keep])
        coef, *_ = np.linalg.lstsq(A, y, rcond=None)
        neg = [keep[i] for i, b in enumerate(coef[1:]) if b < 0]
        if not neg:
            full = np.zeros(X.shape[1])
            for i, j in enumerate(keep):
                full[j] = coef[1 + i]
            return coef[0], full
        keep = [j for j in keep if j not in neg]


class Rule:
    def __init__(self, fits, ratios, bottom, top):
        self.fits, self.ratios, self.bottom, self.top = fits, ratios, bottom, top

    def price(self, n, cavalry, missile):
        b0, b = self.fits[(bool(cavalry), bool(missile))]
        raw = _size(n) * float(b0 + np.dot(b, _x(n, missile)))
        cost = int(round(min(self.top, max(self.bottom, raw)) / 10.0)) * 10
        out = {"cost": cost, "custom": cost}
        for k in ("upkeep", "wpn_upg", "arm_upg"):
            out[k] = int(round(cost * self.ratios[k]))
        return out


def fit(vanilla_data, tb):
    rows = _vanilla(vanilla_data, tb)
    men = [r for r in rows if not r[3]["beast"]]       # elephants cost ~7x a rider per man: they broke the horse fits
    fits = {}
    for cls in CLASSES:
        sub = [r for r in men if (r[1], r[2]) == cls] or men
        X = np.array([_x(n, cls[1]) for n, _c, _m, _f in sub], dtype=float)
        y = np.array([f["cost"] / _size(n) for n, _c, _m, f in sub])
        fits[cls] = _nonneg_fit(X, y)
    ratios = {k: float(np.median([f[k] / f["cost"] for _n, _c, _m, f in rows])) for k in ("upkeep", "wpn_upg", "arm_upg")}
    costs = [f["cost"] for _n, _c, _m, f in rows]
    return Rule(fits, ratios, min(costs), max(costs))


def _ranks(a):
    """average ranks (ties share the mean of their places), as Spearman's rho wants"""
    a = np.asarray(a, dtype=float)
    order = np.argsort(a, kind="stable")
    r = np.empty(len(a))
    r[order] = np.arange(len(a), dtype=float)
    for v in np.unique(a):
        tie = a == v
        if tie.sum() > 1:
            r[tie] = r[tie].mean()
    return r


def spearman_on(vanilla_data, tb, rule):
    """rank correlation of the rule's price with vanilla's real price over vanilla's fighting units"""
    rows = _vanilla(vanilla_data, tb)
    got = np.array([rule.price(n, c, m)["cost"] for n, c, m, _f in rows], dtype=float)
    real = np.array([f["cost"] for _n, _c, _m, f in rows], dtype=float)
    return float(np.corrcoef(_ranks(got), _ranks(real))[0, 1])
