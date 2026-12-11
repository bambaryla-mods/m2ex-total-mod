"""Today's numbers, frozen at the first write (2026-12-09), so reruns never read the generator's own output as today.

baseline.json = {"edu": {type: owned fields as tier_rebalance.edu.read_fields gives them},
                 "raw": {type: {line key: the line as it was spelt}} (so --undo gives the bytes back),
                 "mercs": {"<pool>|<unit>|<exp>|<k>": [unit, cost, the unit's price in the unit file when frozen]}}.
A unit or merc line not yet in it is frozen the first time it is seen; what is in it never changes (to move a
frozen number, change the tags or tables, not the baseline). A merc line keeps its ratio to the unit's price as it
stood when the line was frozen, so a line added after a write is not measured against the old price.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "baseline.json")


def load(path=PATH):
    if not os.path.exists(path):
        return {"edu": {}, "mercs": {}, "raw": {}}
    with open(path, encoding="utf-8") as f:
        base = json.load(f)
    base.setdefault("edu", {})
    base.setdefault("mercs", {})
    base.setdefault("raw", {})
    return base


def save(base, path=PATH):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(base, f, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(tmp, path)


def freeze(base, edu_fields, merc_costs, raw=None):
    """add the units and merc lines `base` does not have yet; returns the added unit types"""
    added = []
    for t, fields in edu_fields.items():
        if t not in base["edu"]:
            base["edu"][t] = dict(fields)
            if raw and t in raw:
                base.setdefault("raw", {})[t] = dict(raw[t])
            added.append(t)
    for key, (unit, cost) in merc_costs.items():
        if key not in base["mercs"]:
            base["mercs"][key] = [unit, cost, (edu_fields.get(unit) or {}).get("cost", 0)]
    return added


def overlay(units, base):
    """put the frozen numbers into facts.parse units (what classify and the sheet's "now" read)"""
    for u in units:
        b = base["edu"].get(u["type"])
        if not b:
            continue
        u.update(men=b["men"], hp=b["hp"] or 1, arm=b["arm"], dfn=b["dfn"], shd=b["shd"], mor=b["mor"],
                 disc=b["disc"].lower(), speed=1.0 if b["speed"] is None else b["speed"])
        u["pri"] = dict(u["pri"], atk=b["pri_atk"], chg=b["pri_chg"])
        u["sec"] = dict(u["sec"], atk=b["sec_atk"], chg=b["sec_chg"])
        u["baseline"] = b
