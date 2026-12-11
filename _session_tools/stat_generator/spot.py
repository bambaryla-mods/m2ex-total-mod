"""Spot checks across similar units (user 2026-12-09) -> out/spot_checks.md.

`values` are the numbers to check: read back from the written unit file after --write (so a number in the wrong
field shows), or the generated numbers in a dry run. Every group lists its outliers first; a flagged entry is bold.
"""
import json, os, re, statistics

from stat_generator import report as R

HERE = os.path.dirname(os.path.abspath(__file__))
VIBES = os.path.join(HERE, "tables", "vibe_sets.json")
CHAINS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "script", "ss63", "unit_upgrade_data.nut")
EXPLAINS = ("species ", "nation ", "homeland ", "speciality ", "override ", "school ")
ROLE = ("social", "kind", "level", "armour", "helmet")
METRICS = (("attack", "pri_atk"), ("armour", "arm"), ("skill", "dfn"), ("morale", "mor"))


def load_vibes(path=VIBES):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_chains(path=CHAINS):
    """{unit type: the type it upgrades to} from the `next` table of unit_upgrade_data.nut"""
    if not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"next\s*=\s*\{(.*?)\n\s*\}", text, re.S)
    return dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', m.group(1))) if m else {}


def _cost(r):
    return (r.get("price") or {}).get("cost", r["stats"].get("cost", 0))


def _strength(r):
    s = r["stats"]
    return R.power(s, r["facts"])


def _explained(r, key):
    return sum(v for l, v in r["stats"]["why"].get(key, []) if l.startswith(EXPLAINS))


def _main_weapon(f):
    return f.get("pri") or f.get("pri_missile") or f.get("sec") or ""


def _cells(r):
    s = r["stats"]
    return "%s (%s) | %d | %d | %d | %d | %d | %d | %s" % (
        r["name"], r["home"], s["men"], R.melee_atk(s, r["facts"]), s["arm"], s["dfn"], s["mor"], _strength(r),
        _cost(r) or "-")


HEAD = "| unit (home) | men | attack | armour | skill | morale | power | price |\n|---|---|---|---|---|---|---|---|\n"


def _written_wrong(expected, values):
    """every field the write owns (write.changes: numbers, words, speed, prices, armour levels) against the file"""
    out = []
    for t, fields in sorted(expected.items()):
        v = values.get(t)
        if v is None:
            out.append("- %s: not in the unit file" % t)
            continue
        for k, want in sorted(fields.items()):
            if v.get(k) != want:
                out.append("- %s: %s written %r, generated %r" % (t, k, v.get(k), want))
    return out


def _price_order(rows, limit):
    """role groups (as _role_groups, 2+ units) where a unit with clearly more power x men costs clearly less"""
    groups = {}
    for r in rows:
        if not r.get("price"):
            continue
        t, f = r["tags"], r["facts"]
        key = tuple(t.get(k, "") for k in ROLE) + (_main_weapon(f), f.get("mount", "none"))
        groups.setdefault(key, []).append(r)
    found = []
    for key, rs in groups.items():
        bad = []
        for a in rs:
            for b in rs:
                sa, sb = _strength(a) * a["stats"]["men"], _strength(b) * b["stats"]["men"]
                if sa > 1.1 * sb and _cost(a) < 0.9 * _cost(b):
                    bad.append((a, b, sa, sb))
        if bad:
            found.append((len(bad), key, bad))
    found.sort(key=lambda g: (-g[0], g[1]))
    if not found:
        return "None: within every role group the price follows power x men.\n"
    out = []
    for n, key, bad in found[:limit]:
        out.append("\n**%s** (%d pairs)\n\n" % (" / ".join(str(k) for k in key), n)
                   + "".join("- %s (power x men %d, price %d) below %s (%d, %d)\n"
                             % (a["name"], sa, _cost(a), b["name"], sb, _cost(b)) for a, b, sa, sb in bad[:5]))
    return "".join(out)


def _role_groups(rows):
    groups = {}
    for r in rows:
        t, f = r["tags"], r["facts"]
        key = tuple(t.get(k, "") for k in ROLE) + (_main_weapon(f), f.get("mount", "none"))
        groups.setdefault(key, []).append(r)
    out = []
    for key, rs in groups.items():
        if len(rs) < 3 or len({r["home"] for r in rs}) < 2:
            continue
        worst, marked = 0, []
        for r in rs:
            off = 0
            for _label, k in METRICS:
                med = statistics.median(x["stats"][k] for x in rs)
                off = max(off, abs(r["stats"][k] - med - _explained(r, k)))
            marked.append((off, r))
            worst = max(worst, off)
        marked.sort(key=lambda p: (-p[0], p[1]["name"]))
        out.append((worst, key, marked))
    out.sort(key=lambda g: (-g[0], g[1]))
    return out


def _row_line(r, flag):
    cells = _cells(r)
    if flag:
        name = "%s (%s)" % (r["name"], r["home"])
        cells = cells.replace(name, "**%s** (%s)" % (r["name"], r["home"]), 1)
    return "| " + cells + " |\n"


def report(rows, values, tb, vibes=None, chains=None, limit=60, expected=None):
    """`expected` = write.changes() for the rows (after --write; `values` = the unit file read back); None in a dry run"""
    rows = [r for r in rows if r.get("stats")]
    vibes = load_vibes() if vibes is None else vibes
    chains = load_chains() if chains is None else chains
    by_type = {r["type"]: r for r in rows}
    by_name, dupes = {}, set()
    for r in rows:
        if r["name"] in by_name:
            dupes.add(r["name"])
        by_name.setdefault(r["name"], r)
    out = ["# Spot checks\n\nBold = needs a look. Power = melee attack + armour + skill + shield (one man).\n"]
    if dupes:
        out.append("\nNames shared by several units (vibes and mounted pairs below use the first): %s.\n"
                   % ", ".join(sorted(dupes)))

    if expected is None:
        out.append("\n## Written wrong\n\nDry run: nothing written to check.\n")
    else:
        wrong = _written_wrong(expected, values or {})
        out.append("\n## Written wrong\n\n" + ("\n".join(wrong) if wrong else "None: every owned field of %d units "
                                                 "is in the file as generated." % len(expected)) + "\n")

    out.append("\n## Prices within a role\n\nSame role as below (2+ units): a unit with more than 1.1x the power x "
               "men of another but less than 0.9x its price.\n" + _price_order(rows, limit))

    out.append("\n## Same role across factions\n\nSame social / training kind / level / armour / helmet / main weapon "
               "/ mount, 3+ units from 2+ home factions. Flagged: a number off the group median by more than its "
               "species / nation / homeland / speciality / override lines explain (+1 slack).\n")
    for worst, key, marked in _role_groups(rows)[:limit]:
        out.append("\n**%s** (worst unexplained gap %g)\n\n" % (" / ".join(str(k) for k in key), worst) + HEAD
                   + "".join(_row_line(r, off > 1) for off, r in marked))

    out.append("\n## Same body\n\nUnits on the same model with the same armour / helmet tags and shield: armour and "
               "shield should match.\n")
    bodies = {}
    for r in rows:
        m = (r.get("runs") or [{}])[0].get("model", "").lower()
        if m:
            bodies.setdefault((m, r["tags"].get("armour"), r["tags"].get("helmet"), r["facts"].get("shield")), []).append(r)
    odd = [(k, rs) for k, rs in sorted(bodies.items()) if len(rs) > 1
           and (len({r["stats"]["arm"] - _explained(r, "arm") for r in rs}) > 1 or len({r["stats"]["shd"] for r in rs}) > 1)]
    out.append("".join("\n**%s**\n\n" % k[0] + HEAD + "".join(_row_line(r, True) for r in rs) for k, rs in odd)
               or "\nNone off.\n")

    out.append("\n## Mounted and dismounted\n\nCharge up, skill down 1-4, men about x0.65.\n\n"
               "| pair | charge | skill | men ratio |\n|---|---|---|---|\n")
    for r in sorted(rows, key=lambda r: r["name"]):
        if r["name"].lower().startswith("dismounted "):
            m = by_name.get(r["name"][len("Dismounted "):])
            if not m or m["facts"].get("mount", "none") == "none":
                continue
            a, b = m["stats"], r["stats"]
            dc, ds, ratio = a["pri_chg"] - b["pri_chg"], a["dfn"] - b["dfn"], a["men"] / float(max(1, b["men"]))
            bad = dc <= 0 or not -4 <= ds <= -1 or not 0.5 <= ratio <= 0.8
            name = "%s / %s" % (m["name"], r["name"])
            out.append("| %s | %+d | %+d | %.2f |\n" % ("**%s**" % name if bad else name, dc, ds, ratio))

    out.append("\n## Upgrade chains\n\nThe unit a unit upgrades to (unit_upgrade_data.nut) should not be weaker "
               "(power x men).\n\n")
    lines = []
    for a, b in sorted(chains.items()):
        ra, rb = by_type.get(a), by_type.get(b)
        if not ra or not rb:
            continue
        sa, sb = _strength(ra) * ra["stats"]["men"], _strength(rb) * rb["stats"]["men"]
        label = "%s -> %s" % (a, b)
        lines.append((sb >= sa, "- %s: %d -> %d\n" % (label if sb >= sa else "**%s**" % label, sa, sb)))
    out.append("".join(l for _ok, l in sorted(lines, key=lambda p: p[0])) or "No chain between generated units.\n")

    out.append("\n## Ladders\n\n" + _ladders(rows))

    out.append("\n## General vibes\n\nUnits that play a similar part in different peoples, side by side.\n")
    for name, vset in vibes.items():
        found = [by_name[n] for n in vset.get("units", []) if n in by_name]
        missing = [n for n in vset.get("units", []) if n not in by_name]
        out.append("\n**%s**: %s\n\n" % (name, vset.get("judgement") or "(not judged yet)") + HEAD
                   + "".join(_row_line(r, False) for r in found)
                   + ("\nNot found (renamed, deleted or left out): %s\n" % ", ".join(missing) if missing else ""))
    return "".join(out)


def _median_of(rows):
    if not rows:
        return None
    return (statistics.median(_strength(r) for r in rows), statistics.median(r["stats"]["men"] for r in rows),
            len(rows))


def ladder_checks(rows):
    """[{"name", "holds", "detail"}] of the three ladder checks (the stat tables tab shows them)"""
    return _ladder_data([r for r in rows if r.get("stats")])[1]


def _ladders(rows):
    return _ladder_data(rows)[0]


def _ladder_data(rows):
    checks, rungs = [], []

    def pick(test):
        return [r for r in rows if test(r) and r["facts"].get("mount", "none") == "none"]

    nat = lambda names: (lambda r: r["tags"].get("nation") in names)
    steps = [("Snaga", pick(nat({"Snaga"}))),
             ("normal orcs (Goblins, Gundabad Orcs, Scros)", pick(nat({"Goblins", "Gundabad Orcs", "Scros"}))),
             ("Uruks group (Uruks, Pale, Snow, Rath, Black Uruks)",
              pick(nat({"Uruks", "Pale Orcs", "Snow Orcs", "Rath", "Black Uruks"}))),
             ("Tanarukk", pick(nat({"Tanarukk"})))]
    lines = ["| step | median power | median men | power x men | units |\n|---|---|---|---|---|\n"]
    prev, ok = None, True
    for label, rs in steps:
        m = _median_of(rs)
        if not m:
            continue
        unit = m[0] * m[1]          # Tanarukk = hell level partly through men (override.csv), like Yrch vs Uruks
        if prev is not None and unit <= prev:
            ok = False
        prev = unit
        lines.append("| %s | %g | %g | %g | %d |\n" % (label, m[0], m[1], unit, m[2]))
        rungs.append("%s %g" % (label.split(" (")[0], unit))
    out = ("Orc ladder (power x men should rise step by step): %s\n\n" % ("holds" if ok else "**MISS**")
           + "".join(lines))
    checks.append({"name": "Orc ladder", "holds": ok, "detail": " < ".join(rungs) + " (power x men)"})
    y, u = _median_of(pick(nat({"Yrch"}))), _median_of(pick(nat({"Uruks", "Pale Orcs", "Snow Orcs", "Rath",
                                                                    "Black Uruks"})))
    if y and u:
        holds = y[0] * y[1] > u[0] * u[1]
        detail = "Yrch %g x %g vs Uruks %g x %g" % (y[0], y[1], u[0], u[1])
        out += ("\nYrch above the Uruks group (power x men): %s: %s\n" % (detail, "holds" if holds else "**MISS**"))
        checks.append({"name": "Yrch above Uruks", "holds": holds, "detail": detail})
    cw = _median_of(pick(lambda r: r["tags"].get("species") == "commonwealth" and r["tags"].get("kind") == "militia"))
    nm = _median_of(pick(lambda r: r["tags"].get("species") == "northmen"))
    if cw and nm:
        holds = cw[0] * cw[1] >= nm[0] * nm[1]
        detail = "%g x %g vs %g x %g" % (cw[0], cw[1], nm[0], nm[1])
        out += ("\nCommonwealth militia vs Northmen (power x men): %s: %s\n" % (detail, "holds" if holds else "**MISS**"))
        checks.append({"name": "Commonwealth militia vs Northmen", "holds": holds, "detail": detail})
    return out, checks
