"""The sheet (one row per unit) and the analysis of a dry run.

The ladder check is a Lanchester-style estimate, not a battle: each side's kill rate per man is 1.1 ** (its attack
minus the other side's frontal defence) divided by the other side's hit points (the community rule of thumb that a
point of attack minus defence is worth about 10%). Square law: a side's strength is men squared times that rate
(every man fights at once). Linear law: men times the rate (the frontage limits how many fight; nearer a long
melee line). A real Medieval II fight sits between the two. Morale, charge, flanks and formations are not in it.
"""
import csv, statistics as st

TIERS = ("volunteer", "militia", "prof", "elite", "royal")
TIER_LABEL = {"volunteer": "volunteer", "militia": "militia", "prof": "professional", "elite": "elite",
              "royal": "royal", "general": "general", "": "(no tier)"}
STATS = ("pri_atk", "pri_chg", "sec_atk", "sec_chg", "arm", "dfn", "shd", "mor", "hp")


def _def(side):
    """frontal defence of a side: its own "def", else armour + skill + shield"""
    return side["def"] if "def" in side else side["arm"] + side["dfn"] + side["shd"]


def _rates(a, b):
    rate_a = 1.1 ** (a["atk"] - _def(b)) / b["hp"]
    rate_b = 1.1 ** (b["atk"] - _def(a)) / a["hp"]
    return rate_a, rate_b


def lanchester(a, b):
    """square law, > 1: side a wins. a, b = {atk, arm, dfn, shd, men, hp}"""
    rate_a, rate_b = _rates(a, b)
    return (a["men"] ** 2 * rate_a) / (b["men"] ** 2 * rate_b)


def linear(a, b):
    """linear law, > 1: side a wins"""
    rate_a, rate_b = _rates(a, b)
    return (a["men"] * rate_a) / (b["men"] * rate_b)


def identical(rows, key):
    """[[type, ...]] of the units that share a key, biggest group first"""
    groups = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r["type"])
    out = [sorted(v) for v in groups.values() if len(v) > 1]
    return sorted(out, key=lambda g: (-len(g), g))


def melee_atk(stats, facts):
    """the attack the unit fights hand to hand with"""
    if facts["pri"]:
        return stats["pri_atk"]
    if facts["sec"]:
        return stats["sec_atk"]
    return stats["pri_atk"]


def power(stats, facts):
    """one number per man for ranking: melee attack + frontal defence (both scales)"""
    return melee_atk(stats, facts) + stats["arm"] + stats["dfn"] + stats["shd"]


def defence(s):
    return s["arm"] + s["dfn"] + s["shd"]


# ------------------------------------------------------------------------------------------------------ sheet
SHEET_COLS = (["type", "name", "home", "tier", "species", "nation", "social", "kind", "level", "homeland",
               "armour_levels", "unsure", "picked_rows", "guessed_rows", "tag_sources", "pri_weapon", "sec_weapon",
               "shield", "mount"]
              + ["now_men", "new_men"] + ["now_" + s for s in STATS] + ["new_" + s for s in STATS]
              + ["now_disc", "new_disc", "now_speed", "new_speed", "now_cost", "new_cost", "now_upkeep", "new_upkeep",
                 "now_training", "new_training"]
              + ["new_armour_per_level", "new_mount_armour", "why_attack", "why_charge", "why_sec_attack", "why_armour", "why_skill",
                 "why_shield", "why_morale", "why_men", "why_training", "error"])


def _why(parts):
    return "; ".join("%s %+d" % (label, v) for label, v in parts)


def sheet_row(r):
    t, f, s, now = r["tags"], r["facts"], r.get("stats"), r["now"]
    levels = []
    for run in r["runs"] or [{"idx": 0}]:
        i = run["idx"]
        a = t.get("armour" if i == 0 else "armour@%d" % i, "")
        h = t.get("helmet" if i == 0 else "helmet@%d" % i, "")
        levels.append("%s/%s" % (a, h))
    src = r["src"]
    row = {"type": r["type"], "name": r["name"], "home": r["home"], "tier": TIER_LABEL.get(r["tier"], r["tier"]),
           "species": t.get("species", ""), "nation": t.get("nation", ""), "social": t.get("social", ""),
           "kind": t.get("kind", ""), "level": t.get("level", ""), "homeland": t.get("homeland", ""),
           "armour_levels": " | ".join(levels),
           "unsure": " ".join(sorted(g for g, w in src.items() if w == "UNSURE")),
           "picked_rows": sum(1 for w in src.values() if w == "pick" or w.startswith("body")),
           "guessed_rows": sum(1 for w in src.values() if w in ("guess", "UNSURE", "step")),
           "tag_sources": "; ".join("%s=%s" % kv for kv in sorted(src.items())),
           "pri_weapon": f["pri"] or f["pri_missile"], "sec_weapon": f["sec"] or f["sec_missile"],
           "shield": f["shield"], "mount": f["mount"], "now_men": now["men"], "new_men": s["men"] if s else "",
           "error": r.get("error", "")}
    written = {"pri_atk": f["pri"] or f["pri_missile"], "pri_chg": f["pri"] or f["pri_missile"],
               "sec_atk": f["sec"] or f["sec_missile"], "sec_chg": f["sec"] or f["sec_missile"]}
    for k in STATS:
        row["now_" + k] = now[k]
        row["new_" + k] = s[k] if s and written.get(k, True) else ""    # a slot the writer leaves alone stays blank
    row["now_disc"], row["now_speed"] = now["disc"], now["speed"]
    row["now_cost"], row["now_upkeep"] = now.get("cost", ""), now.get("upkeep", "")
    row["now_training"] = now.get("training", "")
    if r.get("price"):
        row["new_cost"], row["new_upkeep"] = r["price"]["cost"], r["price"]["upkeep"]
    if s:
        row["new_disc"] = s["disc"] or now["disc"]
        row["new_speed"] = round(now["speed"] * s["speed"], 3)
        row["new_armour_per_level"] = " / ".join(str(a) for _i, a in s["levels"])
        row["new_mount_armour"] = s.get("mount_arm", 0)
        row["why_attack"] = _why(s["why"]["pri_atk"])
        row["why_charge"] = _why(s["why"]["pri_chg"])
        row["why_sec_attack"] = _why(s["why"]["sec_atk"])
        row["why_armour"] = _why(s["why"]["arm"])
        row["why_skill"] = _why(s["why"]["dfn"])
        row["why_shield"] = _why(s["why"]["shd"])
        row["why_morale"] = _why(s["why"]["mor"])
        row["why_men"] = " x ".join("%s %s" % (l, f) for l, f in s["why_men"])
        row["new_training"] = s["training"]
        row["why_training"] = " + ".join("%s %s" % (l, p) for l, p in s["why_training"])
    return row


def write_sheet(rows, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=SHEET_COLS)
        w.writeheader()
        for r in rows:
            w.writerow(sheet_row(r))


# --------------------------------------------------------------------------------------------------- analysis
def _med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def _fmt(x):
    if x is None:
        return "-"
    return ("%.1f" % x).rstrip("0").rstrip(".")


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(out)


def foot_melee(r):
    return r.get("stats") and not r["facts"]["cavalry"] and r["facts"]["pri"] and not r["stats"]["beast"]


def rep(units, which="new", men="now"):
    """median side of a group of units for lanchester(); which = new / now stats; men = now / new (men.json)"""
    if not units:
        return None
    pick = (lambda r: r["stats"]) if which == "new" else (lambda r: r["now"])
    # the median of each unit's own total defence: medians of armour, skill and shield taken apart can add up to
    # a man no unit has
    side = {"atk": _med([pick(r)["pri_atk"] for r in units]), "def": _med([defence(pick(r)) for r in units]),
            "mor": _med([pick(r)["mor"] for r in units])}
    side["hp"] = _med([pick(r)["hp"] or 1 for r in units])
    side["men"] = _med([(r["now"]["men"] if men == "now" else r["stats"]["men"]) for r in units])
    side["n"] = len(units)
    return side


LADDER = (("Hell", ("hell",)), ("Commonwealth", ("commonwealth",)), ("Tanarukk", ("tanarukk",)),
          ("Eneidain", ("gondor", "arnor", "amroth", "adunaim", "eneidain", "rhudaur")),
          ("Elves", ("eldar", "noldor", "silvan", "galadhrim", "lindon", "elves")),
          ("Dwarves", ("norgebor", "laconum", "alpenluin", "svart", "duergar", "dwarves")),
          ("Yrch", ("yrch",)), ("Rhun", ("rhun",)), ("Uruks", ("uruks",)), ("Scros", ("scros",)),
          ("Europa", ("europa", "imperium")),
          ("Northmen", ("eriador", "rohan", "dale", "thorns", "anduin", "dunland", "dominion", "harad", "variags",
                        "northmen")),
          ("Numeriil", ("numeriil",)), ("Sudmerigo", ("sudmerigo",)),
          ("Ondonti", ("ondonti",)), ("Goblins", ("goblins",)), ("Forest", ("forest",)), ("Undead", ("undead",)))
GROUP_OF = {h: g for g, homes in LADDER for h in homes}

# (label, side a (group, tier, units), side b, a should win)
MATCHUPS = (
    ("Commonwealth militia vs Northmen professional", ("Commonwealth", "militia", 1), ("Northmen", "prof", 1), True),
    ("Commonwealth professional vs Tanarukk professional", ("Commonwealth", "prof", 1), ("Tanarukk", "prof", 1), False),
    ("Commonwealth elite vs Tanarukk professional", ("Commonwealth", "elite", 1), ("Tanarukk", "prof", 1), True),
    ("Commonwealth professional vs Hell professional", ("Commonwealth", "prof", 1), ("Hell", "prof", 1), False),
    ("Commonwealth elite vs Hell professional", ("Commonwealth", "elite", 1), ("Hell", "prof", 1), True),
    ("Eneidain professional vs Northmen professional", ("Eneidain", "prof", 1), ("Northmen", "prof", 1), True),
    ("Elves professional vs Eneidain professional", ("Elves", "prof", 1), ("Eneidain", "prof", 1), True),
    ("3 Commonwealth militia vs 1 Commonwealth professional (should be close)", ("Commonwealth", "militia", 3),
     ("Commonwealth", "prof", 1), None),
    ("1 Commonwealth elite vs 2 Commonwealth professionals (should hold)", ("Commonwealth", "elite", 1),
     ("Commonwealth", "prof", 2), True),
    ("1 Commonwealth elite vs 3 Commonwealth professionals (should lose)", ("Commonwealth", "elite", 1),
     ("Commonwealth", "prof", 3), False),
)


def _side(groups, spec, which, men):
    g, tier, count = spec
    s = rep(groups.get((g, tier), []), which, men)
    if s is None:
        return None
    s = dict(s)
    s["men"] *= count
    return s


def _verdict(ratio, want):
    if ratio is None:
        return "no units"
    shown = "%.2f" % ratio if ratio < 100 else ">100"
    if want is None:
        ok = 0.5 <= ratio <= 2
    else:
        ok = (ratio > 1) == want
    return "%s %s" % (shown, "ok" if ok else "**MISS**")


TIER_OF_KIND = {"none": "volunteer", "militia": "militia", "professional": "prof", "oldguard": "elite"}


def tag_tier(tags):
    """the tier the tags give (feedback-tiers-from-tags): training kind; old guard + noble = royal"""
    k = tags.get("kind", "")
    return "royal" if k == "oldguard" and tags.get("social") == "noble" else TIER_OF_KIND.get(k, k or "-")


def ladder_groups(rows):
    """{(faction group, tier from the tags): foot melee rows}"""
    groups = {}
    for r in rows:
        if r.get("stats") and foot_melee(r):
            groups.setdefault((GROUP_OF.get(r["home"], r["home"]), tag_tier(r["tags"])), []).append(r)
    return groups


def _tags_of(r, keys=("social", "kind", "level", "armour", "helmet")):
    return {k: r["tags"].get(k, "") for k in keys}


def analysis(rows, anchors, left_out, tb, decisions):
    ok = [r for r in rows if r.get("stats")]
    out = ["# Stat generator: dry run analysis", "",
           "Generated by `python -m stat_generator` from the tags as they stood at run time. Nothing in the game "
           "was changed. The sheet with every unit is `out/sheet.csv` (opens in Excel).", ""]
    out += ["%d units generated. Left out: %s." % (len(ok), ", ".join("%s %d" % kv for kv in sorted(left_out.items()))), ""]
    errs = [r for r in rows if r.get("error")]
    if errs:
        out += ["**%d units could not be generated** (a tag value no table has):" % len(errs), ""]
        out += ["- %s (%s): %s" % (r["name"], r["type"], r["error"]) for r in errs[:40]] + [""]

    # anchors
    out += ["## 1. Anchors", "", "The three plain men against the vanilla units they are sized on.", ""]
    out += [_table(["plain man", "tags", "generated atk / chg / armour / skill / shield / morale", "vanilla", "lands"],
                   [[a["name"], a["tags"], a["got"], "%s (%s)" % (a["want"], a["target"]),
                     "yes" if a["got"] == a["want"] else "**no**"]
                    for a in anchors]), ""]

    # species x tier
    out += ["## 2. Attack, defence and morale per species and tier", "",
            "Medians of foot melee units (no cavalry, archers or beasts), tier from the tags. Defence = armour + skill + shield. "
            "Each cell: attack / defence / morale; today's numbers in brackets.", ""]
    species = sorted({r["tags"].get("species", "") for r in ok})
    head = ["species"] + [TIER_LABEL[t] for t in TIERS]
    body = []
    for sp in species:
        line = [sp]
        for tier in TIERS:
            us = [r for r in ok if foot_melee(r) and r["tags"].get("species") == sp and tag_tier(r["tags"]) == tier]
            if not us:
                line.append("-")
                continue
            new = (_med([r["stats"]["pri_atk"] for r in us]), _med([defence(r["stats"]) for r in us]),
                   _med([r["stats"]["mor"] for r in us]))
            now = (_med([r["now"]["pri_atk"] for r in us]), _med([defence(r["now"]) for r in us]),
                   _med([r["now"]["mor"] for r in us]))
            line.append("%s / %s / %s (%s / %s / %s) n%d" % (tuple(_fmt(x) for x in new + now) + (len(us),)))
        body.append(line)
    out += [_table(head, body), ""]
    out += ["Missile attack of shooters (bows, crossbows, guns) per species and tier, new (today):", ""]
    body = []
    for sp in species:
        line = [sp]
        for tier in TIERS:
            us = [r for r in ok if r["tags"].get("species") == sp and tag_tier(r["tags"]) == tier and not r["facts"]["cavalry"]
                  and r["facts"]["pri_missile"] in ("bow", "xbow", "arquebus", "musket")]
            line.append("%s (%s) n%d" % (_fmt(_med([r["stats"]["pri_atk"] for r in us])),
                                         _fmt(_med([r["now"]["pri_atk"] for r in us])), len(us)) if us else "-")
        body.append(line)
    out += [_table(head, body), ""]

    # ladder
    groups = ladder_groups(ok)
    out += ["## 3. The ladder", "",
            "Foot melee units, median per faction group and tier from the tags (training kind; old guard + noble = "
            "royal): attack / defence / morale, and a per-man score "
            "(attack + defence). Groups in the order of the approved ladder.", ""]
    body = []
    for g, _homes in LADDER:
        line = [g]
        for tier in TIERS:
            us = groups.get((g, tier), [])
            if not us:
                line.append("-")
                continue
            s = rep(us)
            line.append("%s / %s / %s = %s (n%d)" % (_fmt(s["atk"]), _fmt(s["def"]), _fmt(s["mor"]),
                                                    _fmt(s["atk"] + s["def"]), len(us)))
        body.append(line)
    out += [_table(["group"] + [TIER_LABEL[t] for t in TIERS], body), ""]
    out += ["Matchups (Lanchester-style estimate, > 1 = the first side wins; a rough proxy, not a battle). Each cell: "
            "square law / linear law (see the top of report.py); a real fight sits between them. 'today' = today's "
            "numbers and men; 'new' = generated numbers with today's men; 'new + new men' = generated numbers and "
            "men from men.json.", ""]
    body = []
    for label, a, b, want in MATCHUPS:
        cells = [label, {True: "first wins", False: "second wins", None: "close"}[want]]
        for which, men in (("now", "now"), ("new", "now"), ("new", "new")):
            sa, sb = _side(groups, a, which, men), _side(groups, b, which, men)
            if sa and sb:
                cells.append(_verdict(lanchester(sa, sb), want) + " / " + _verdict(linear(sa, sb), want))
            else:
                cells.append("no units")
        body.append(cells)
    out += [_table(["matchup", "wanted", "today", "new", "new + new men"], body), ""]

    # winners and losers
    def pct(values):
        order = sorted(values)
        return lambda v: 100.0 * sum(1 for x in order if x < v) / max(1, len(order) - 1)
    melee = [r for r in ok if not r["stats"]["beast"]]
    p_now = pct([power(r["now"], r["facts"]) for r in melee])
    p_new = pct([power(r["stats"], r["facts"]) for r in melee])
    moves = sorted(((p_new(power(r["stats"], r["facts"])) - p_now(power(r["now"], r["facts"])), r) for r in melee),
                   key=lambda m: m[0])
    out += ["## 4. Biggest winners and losers against today", "",
            "Rank of attack + defence among all units (percentile), today against generated. The scales differ, so "
            "only the rank is compared.", ""]

    def mv(m):
        d, r = m
        return [r["name"], r["home"], TIER_LABEL.get(r["tier"], r["tier"]), "%+.0f" % d,
                "%d/%d -> %d/%d" % (melee_atk(r["now"], r["facts"]), defence(r["now"]),
                                    melee_atk(r["stats"], r["facts"]), defence(r["stats"])),
                ", ".join("%s %s" % kv for kv in _tags_of(r).items())]
    head = ["unit", "home", "tier", "rank move", "atk/def today -> new", "tags"]
    out += ["Winners:", "", _table(head, [mv(m) for m in reversed(moves[-20:])]), ""]
    out += ["Losers:", "", _table(head, [mv(m) for m in moves[:20]]), ""]

    # identical
    key = lambda r: tuple(r["stats"][k] for k in STATS) + tuple(r["facts"][k] for k in
                                                                ("pri", "pri_missile", "sec", "sec_missile", "mount"))
    same = identical(ok, key)
    by_type = {r["type"]: r for r in ok}
    cross = [g for g in same if len({(by_type[t]["home"]) for t in g}) == 1
             and len({by_type[t]["tier"] for t in g}) > 1]
    out += ["## 5. Units that come out identical", "",
            "%d groups, %d units in them (same numbers and the same weapon kinds). The usual cause: the same tags on "
            "the same body. %d groups put different tiers of ONE faction on identical numbers:" % (
                len(same), sum(len(g) for g in same), len(cross)), ""]
    for g in cross[:30]:
        out.append("- " + ", ".join("%s (%s)" % (by_type[t]["name"], TIER_LABEL.get(by_type[t]["tier"], "")) for t in g)
                   + " [%s]" % by_type[g[0]]["home"])
    out += ["", "Largest groups:", ""]
    for g in same[:12]:
        out.append("- %d: %s%s" % (len(g), ", ".join(by_type[t]["name"] for t in g[:8]), " ..." if len(g) > 8 else ""))
    out.append("")

    # suspects
    out += ["## 6. Results that look wrong, and the tag behind them", ""]
    out += suspects(ok, groups)
    out += ["## 7. Where the tables need your decision", ""] + ["- " + d for d in decisions] + [""]
    return "\n".join(out)


def suspects(ok, groups):
    """tier inversions inside a faction group (foot melee): a unit stronger per man than the next tier's median,
    or weaker than the tier below's, by more than 3 points; with how its tags differ from its tier's usual ones"""
    out = []
    score = lambda r: power(r["stats"], r["facts"])
    order = TIERS
    med = {k: _med([score(r) for r in us]) for k, us in groups.items()}
    common = {}
    for k, us in groups.items():
        common[k] = {}
        for tag in ("social", "kind", "level", "armour", "helmet"):
            vals = [r["tags"].get(tag) for r in us]
            common[k][tag] = max(sorted(set(vals), key=str), key=vals.count)     # a tie: the first by name
    lines = []
    for (g, tier), us in groups.items():
        if tier not in order:
            continue
        i = order.index(tier)
        # the nearest tier above and below that the group has units in (a missing tier is skipped, not a stop)
        above = next((t for t in order[i + 1:] if med.get((g, t)) is not None), None)
        # (volunteers, a handful of Commonwealth units, are never the yardstick below militia: they are flagged
        # against militia themselves)
        below = next((t for t in reversed(order[:i]) if t != "volunteer" and med.get((g, t)) is not None), None)
        up = med[(g, above)] if above else None
        down = med[(g, below)] if below else None
        for r in us:
            s = score(r)
            if up is not None and s > up + 3:
                why = "above the %s median %s" % (TIER_LABEL[above], _fmt(up))
            elif down is not None and s < down - 3:
                why = "below the %s median %s" % (TIER_LABEL[below], _fmt(down))
            else:
                continue
            diff = ", ".join("%s %s (usual %s)" % (t, r["tags"].get(t), v) for t, v in common[(g, tier)].items()
                             if r["tags"].get(t) != v)
            lines.append((g, order.index(tier), r["name"], TIER_LABEL[tier], s, why, diff or "same tags as its tier"))
    out.append("Tier inversions (foot melee, per man attack + defence, %d units):" % len(lines))
    out.append("")
    out.append(_table(["group", "unit", "tier", "score", "why flagged", "tags that differ from its tier's usual"],
                      [[g, n, t, s, w, d] for g, _i, n, t, s, w, d in sorted(lines)]))
    out.append("")
    hp = [r for r in ok if r["now"]["hp"] > 1 and not r["stats"]["beast"] and r["stats"]["hp"] == 1]
    out.append("Units with more than 1 hit point today that no tag explains (generated with 1; open question): "
               + (", ".join("%s (%d hp, %d men)" % (r["name"], r["now"]["hp"], r["now"]["men"]) for r in hp) or "none"))
    out.append("")
    beasts = [r for r in ok if r["stats"]["beast"]]
    crowd = [r for r in beasts if r["now"]["men"] > 20]
    if crowd:
        out.append("Big Beasts with more than 20 men today (the beast rule assumes a handful; with 8 hit points each "
                   "these would be very strong): " + ", ".join("%s (%d men)" % (r["name"], r["now"]["men"]) for r in crowd))
        out.append("")
    out.append("Big Beasts (own rule): " + "; ".join(
        "%s: today %d men %d hp %d atk %d def, new %d hp %d atk %d def" % (
            r["name"], r["now"]["men"], r["now"]["hp"], r["now"]["pri_atk"], defence(r["now"]), r["stats"]["hp"],
            r["stats"]["pri_atk"], defence(r["stats"])) for r in beasts))
    out.append("")
    monsters = [r for r in ok if r["category"] == "monster" and not r["stats"]["beast"]]
    if monsters:
        out.append("Units in the monster category that are NOT tagged Big Beast (so they get soldier numbers): "
                   + ", ".join("%s [%s]" % (r["name"], r["tags"].get("nation")) for r in monsters))
        out.append("")
    unsure = sum(1 for r in ok if any(w == "UNSURE" for w in r["src"].values()))
    out.append("%d units still carry at least one guess flagged unsure (column `unsure` in the sheet)." % unsure)
    out.append("")
    return out
