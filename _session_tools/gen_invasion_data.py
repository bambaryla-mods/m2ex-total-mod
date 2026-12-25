"""Border invasions (2026-12-06): each hostile faction's invasion roster, by tier and kind.
Spec: docs/superpowers/specs/2026-12-06-border-invasions-design.md; plan Task 1.

Roster = every unit a recruit_pool line names the faction for, in any building.
Tier = by stats (ep_common.score: attack + charge + armour + defence + morale): the nearest of the faction roster's
quantiles 0.2 / 0.5 / 0.85 (militia / prof / elite) for the unit's kind, the targets batch 3 SET the ME stats to; a kind
with fewer than 3 units uses the whole roster's quantiles. (EDB building levels were tried first and proved noisy.)
Kind: cav = EDU category cavalry; missile = class missile or a missile weapon on stat_pri; else inf.
Gun (g = true): the gunpowder_unit attribute or a missile_gunpowder weapon. The picker holds these back until the
gunpowder stage (invasion_data.GUN_STAGE; user 2026-12-06 "gunpowder units should wait").
Stage (e = counter, d = its turn): the escalation stage that unlocks the unit for the faction, i.e. the earliest
ESC_* counter among its live recruit lines; none when any line is ungated. The picker holds a unit back until its stage
has fired (user 2026-12-06: "too big of a challenge before I have access to elite units").
Dropped: anything not infantry/cavalry, artillery (spec: too slow for hunters), general units, mercs, units the faction
does not own in the EDU.

usage: python -I gen_invasion_data.py            review table
       python -I gen_invasion_data.py --apply    writes script/ss63/invasion_rosters.nut"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # ep_common (python -I drops the script's own folder)
ROOT = os.path.join(HERE, "..")
EDB = os.path.join(ROOT, "data", "export_descr_buildings.txt")
EDU = os.path.join(ROOT, "data", "export_descr_unit.txt")
EVENTS = os.path.join(ROOT, "data", "world", "maps", "campaign", "imperial_campaign", "descr_events.txt")
OUT = os.path.join(ROOT, "script", "ss63", "invasion_rosters.nut")

HOSTILE = ["yrch", "uruks", "goblins", "ondonti", "tanarukk", "scros", "adunaim", "noldor", "imperium", "rhun",
           "duergar", "laconum"]
# every other nation: one host of its own when the player provokes it with no army near (provoke.nut, 2026-12-25)
SM = os.path.join(ROOT, "data", "descr_sm_factions.txt")
DEAD = ["undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]   # never provoked
OTHERS = [f for f in re.findall(r"(?m)^faction\s+(\w+)", open(SM, encoding="latin-1").read())
          if f not in HOSTILE + ["commonwealth", "papal_states", "slave"] + DEAD]
QUANT = {"militia": 0.2, "prof": 0.5, "elite": 0.85}
TIERS = ("militia", "prof", "elite")


def edu_units():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", open(EDU, encoding="latin-1").read()):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m:
            continue
        def field(k):
            mm = re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b)
            return mm.group(1).strip() if mm else ""
        lst = lambda s: [x.strip() for x in s.split(",") if x.strip()]
        pri = lst(field("stat_pri"))
        sec = lst(field("stat_sec"))
        out[m.group(1)] = {
            "category": field("category"),
            "cls": field("class"),
            "attributes": lst(field("attributes")),
            "ownership": lst(field("ownership")),
            "missile": len(pri) > 2 and pri[2] != "no",
            "gun": "missile_gunpowder" in pri + sec,
        }
    return out


def stage_dates():
    """escalation counter -> the turn its historic event fires (descr_events.txt)"""
    out = {}
    for m in re.finditer(r"event\s+historic\s+(ESC_\w+)\s*\r?\ndate\s+(\d+)", open(EVENTS, encoding="latin-1").read()):
        out[m.group(1)] = int(m.group(2))
    return out


def roster_units():
    """faction -> { unit type -> set of the ESC_* stages its LIVE recruit_pool lines need (None = an ungated line) }, any
    building. A line whose max pool is below 1 (e.g. `0 0.000001 0.1`) never yields a unit and does not count (final
    review #2, 2026-12-06)."""
    out = {f: {} for f in HOSTILE + OTHERS}
    pat = r'recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)[^\n]*?factions\s*\{([^}]*)\}([^\n]*)'
    for m in re.finditer(pat, open(EDB, encoding="latin-1").read()):
        if float(m.group(4)) < 1:
            continue
        esc = re.findall(r"(?<!not )event_counter\s+(ESC_\w+)", m.group(6))
        for f in m.group(5).replace(",", " ").split():
            if f in out:
                out[f].setdefault(m.group(1), set()).add(esc[0] if esc else None)
    return out


def unit_stage(stages, dates):
    """the stage that unlocks a unit: None when any of its lines is ungated, else the earliest-dated one"""
    if None in stages:
        return None, None
    e = min(stages, key=lambda x: (dates.get(x, 10 ** 6), x))
    return e, dates.get(e)


def quantile(xs, q):
    xs = sorted(xs)
    pos = q * (len(xs) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def kind_of(e):
    if e["category"] == "cavalry":
        return "cav"
    return "missile" if (e["cls"] == "missile" or e["missile"]) else "inf"


def is_gun(e):
    return "gunpowder_unit" in e["attributes"] or e["gun"]


def nearest_tier(s, scores):
    targets = {t: quantile(scores, q) for t, q in QUANT.items()}
    return min(targets, key=lambda t: (abs(s - targets[t]), QUANT[t]))   # a tie = coinciding targets: the lower tier


def build():
    import ep_common
    edu = edu_units()
    stats = ep_common.edu_stats(EDU)
    dates = stage_dates()
    out = {}
    for f, names in roster_units().items():
        units = []
        for u, stages in names.items():
            e = edu.get(u)
            if (e is None or u not in stats or f not in e["ownership"] or e["category"] not in ("infantry", "cavalry")
                    or "general_unit" in e["attributes"] or "artillery" in e["attributes"] or "Mercs" in u):
                continue
            esc, day = unit_stage(stages, dates)
            units.append({"n": u, "k": kind_of(e), "s": ep_common.score(stats[u]), "g": is_gun(e), "e": esc, "d": day})
        d = {t: [] for t in TIERS}
        every = [x["s"] for x in units]
        for x in units:
            same = [y["s"] for y in units if y["k"] == x["k"]]
            d[nearest_tier(x["s"], same if len(same) >= 3 else every)].append(x)
        for t in TIERS:
            d[t].sort(key=lambda x: x["n"])
        out[f] = d
    return out


def render_unit(u):
    s = f'{{ n = "{u["n"]}", k = "{u["k"]}"'
    if u["g"]:
        s += ", g = true"
    if u["e"]:
        s += f', e = "{u["e"]}", d = {u["d"]}'
    return s + " }"


def render(d):
    lines = ["// GENERATED by _session_tools/gen_invasion_data.py from the EDB recruit lines and EDU stats. Do not edit by hand.",
             "// faction -> tier -> [{ n = unit type, k = inf|missile|cav, g = true on gunpowder units,",
             "//                       e = the ESC_* stage that unlocks it, d = that stage's turn (none when ungated) }] (border invasions, 2026-12-06)",
             "return {"]
    for f in HOSTILE + OTHERS:
        if f == OTHERS[0]:
            lines.append("    // not invaders: for provoke.nut only")
        lines.append(f"    {f} = {{")
        for t in TIERS:
            items = ", ".join(render_unit(u) for u in d[f][t])
            lines.append(f"        {t} = [{items}]")
        lines.append("    }")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    d = build()
    if "--apply" in sys.argv:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(d))
        print("wrote", OUT)
        return
    for f in HOSTILE + OTHERS:
        print(f"== {f}")
        for t in TIERS:
            print(f"  {t:8} " + ", ".join(f"{u['n']} ({u['k']}{', gun' if u['g'] else ''}{', ' + u['e'] if u['e'] else ''})"
                                         for u in d[f][t]))


if __name__ == "__main__":
    main()
