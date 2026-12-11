"""What a write would change, as one JSON document (`python -m stat_generator [--tables DIR] --preview-json`,
2026-12-09, for the unit viewer's stat tables tab: docs/superpowers/specs/2026-12-09-stat-tables-tab-design.md).

Built from the same functions --write uses (write.changes + write.restores, merged the same way), compared with the
unit file and merc file as they are now. Writes no file.
"""
import collections

from stat_generator import mercs as MC, model, spot, write as W
from tier_rebalance import edu as E

MERC_EXAMPLES = 20


def reach(rows, tb):
    """({table: {row key: units the row applies to}}, {table: units using any of its rows}) (model.uses), errored
    units included; a unit using several rows of one table (armour per level) counts once in the second"""
    out, per = collections.defaultdict(collections.Counter), collections.Counter()
    for r in rows:
        if r.get("facts") is None or r.get("tags") is None:
            continue
        used = model.uses(r["facts"], r["tags"], tb)
        for table, key in used:
            out[table][key] += 1
        per.update({table for table, _k in used})
    return {t: dict(c) for t, c in out.items()}, dict(per)


def make(rows, base, rule, tb, edu_data, merc_data, written):
    now, mnow = E.read_fields(edu_data), MC.read_costs(merc_data)
    ch, mch, notes = W.changes(rows, base, rule, now)
    mch = {k: v for k, v in mch.items() if k in mnow}
    back, mback, bnotes = W.restores(written, ch, mch, base, now, mnow)
    target = W._merge(ch, back)
    by = {r["type"]: r for r in rows}
    units = []
    for t, fields in sorted(target.items()):
        cur = now.get(t, {})
        diff = {k: [cur.get(k), v] for k, v in sorted(fields.items()) if cur.get(k) != v}
        if diff:
            r = by.get(t, {})
            units.append({"type": t, "name": r.get("name", t), "home": r.get("home", ""), "changes": diff})
    moved = [[k, mnow[k][1], v] for k, v in sorted(dict(mback, **mch).items()) if mnow[k][1] != v]
    rows_reach, table_units = reach(rows, tb)
    return {"units": units, "unit_count": len(units),
            "mercs": {"count": len(moved), "examples": moved[:MERC_EXAMPLES]},
            "checks": spot.ladder_checks(rows), "notes": notes + bnotes,
            "errors": [{"type": r["type"], "name": r.get("name", r["type"]), "error": r["error"]}
                       for r in rows if r.get("error")],
            "reach": rows_reach, "table_units": table_units, "drift": W.drift(now, mnow, written)}
