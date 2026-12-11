"""The stat generator: every unit's fighting numbers on the vanilla scale, from its tags as they stand now.

    cd _session_tools
    python -m stat_generator                 dry run -> stat_generator/out/sheet.csv, analysis.md, spot_checks.md
    python -m stat_generator --write         numbers + vanilla-scale prices into the unit file and merc costs
    python -m stat_generator --write --force   ... over values something else changed since the last write
    python -m stat_generator --undo          the frozen baseline values back into the fields the writer owns

The dry run changes no game file. Designs: docs/superpowers/specs/2026-12-08-stat-generator-design.md,
docs/superpowers/specs/2026-12-09-stat-generator-write-design.md.
"""
import collections, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
from tier_rebalance import edu as E, table as T
from stat_generator import baseline as BL, facts, mercs as MC, model, prices, report, spot, tables, tagsrc
from stat_generator import write as W

OUT = os.path.join(HERE, "out")
VANILLA = os.path.join(TOOLS, "vanilla_reference", "export_descr_unit.txt")
LEFT_OUT = ("marked", "never", "ship", "siege")
#: a refugee unit (recruit gate REFUGEE_*) takes the nation.csv row of the school it is recruited under (like "school")
SCHOOL_ROW = {"school_burgher": "Burgher", "school_romanus": "Roman", "school_polonus": "Polish",
              "school_britonus": "British"}


def school_of(gates):
    """the nation.csv row of a refugee unit's recruit school, else '' (none, or several schools)"""
    if not any(g.startswith("REFUGEE_") for g in gates):
        return ""
    found = sorted({SCHOOL_ROW[g] for g in gates if g in SCHOOL_ROW})
    return found[0] if len(found) == 1 else ""

PLAIN = (  # (name, tags, facts, vanilla unit it is sized on)
    ("militia", dict(armour="none", helmet="cap", social="citizen", kind="militia", level="recruit"),
     dict(pri="spear"), "Town Militia"),
    ("professional", dict(armour="chainmail", helmet="full", social="soldier", kind="professional",
                          level="professional"), dict(pri="spear"), "Armored Sergeants"),
    ("noble", dict(armour="halfplate", helmet="full", social="noble", kind="professional", level="veteran"),
     dict(pri="sword"), "Dismounted Chivalric Knights"),
)

DECISIONS = [
    "**Men per unit** (decided 2026-12-08): set by the generator from `tables/men.json` = base x species x social "
    "(x cavalry), Big Beasts by `beast_men`. Sheet: `now_men` / `new_men` / `why_men`; the ladder's last column "
    "fights with the new men. Species follow your ranking (undead/hell, beastmen, "
    "northmen/southrons, CW/eneidain/europeans, dwarves, elves); a nation or faction counts only through "
    "`tables/override.csv` (decided 2026-12-09).",
    "**Gear specialities** (decided: per people AND per nation): `tables/speciality.csv`, one line per who (species "
    "or nation) and gear (weapon / missile kind, or `mounted` = +charge on every melee slot of a ridden unit). It adds "
    "only to the slot carrying that gear; species and nation lines stack. First draft is mine: +1 each, see section 9.",
    "**Overrides** (`tables/override.csv`): per home faction or nation a men multiplier and stat leans on top of "
    "the tags (Noldor and Adunaim: more men; Lindon: better stats; the orc ladder's numbers). See section 10.",
    "**Nation stories** (decided 2026-12-09, `docs/STAT_STORIES_NUMBERS.md`): `nation.csv` rows with `like` (copy "
    "another row's leans), `discipline` (blank = today's), `speed` (x today's move speed) and `hp`; class lines in "
    "`speciality.csv` (cav, light_cav, heavy_cav, inf, light_inf, heavy_inf, shooters); refugee units take their "
    "recruit school's row.",
    "**Mounts and beasts** (decided 2026-12-09, review with vanilla): horse charge light 0 / horse 1 / heavy 2 / "
    "barded 3 (a barded noble lancer = Chivalric Knights 13/8); a lancer's sidearm gets +1 charge for riding, not "
    "the horse's; mounted skill stays -2 (lancers -3 with the lance, = vanilla). Units on a beast mount keep "
    "today's men (crew, no override) and hit points, and the animal's own attack (secondary slot of weapon type none) comes from "
    "`tables/ridden.csv`. Big Beast men stay `beast_men`, half-trolls `beast_words` (a bit more). Homeland kept "
    "as is.",
    "**Write step** (decided 2026-12-09): `--write` puts the numbers, vanilla-scale prices (section 11) and armour "
    "level re-spacing into the unit file; mercenary costs keep their ratio to the old price; campaign money, lock "
    "morale, ships, siege and left-out units untouched; training word = a spectrum over training kind and level "
    "(`tables/training.csv`: kind none 0 / militia 1 / professional 2 / oldguard 3 + level recruit 0 / professional 1 / "
    "veteran 2 / elite 3; 0-1 untrained, 2-4 trained, 5+ highly_trained; user 2026-12-09 after test battle 02). Today's numbers come from the frozen `baseline.json` after the first write; `--undo` "
    "puts it back. No matchup battles: judged by the spot checks (`out/spot_checks.md`) and campaign play.",
    "**Hit points** (decided: only Big Beasts and the Automatons (nation.csv hp) get more than 1): the units listed "
    "in section 6 with more hit points today and no hp from the tables drop to 1.",
    "**Armour upgrades** (decided: re-space the levels so the game's per-level bonus matches each level's tags; "
    "`new_armour_per_level`): applied when the file is written; the models and their order stay as they are, only "
    "armour_ug_levels moves. What a write would do (bumps, repeated models, units left as they are): "
    "`out/armour_levels.md`.",
    "**Shield size** is read from today's shield number (infantry 1-4 = small, 5+ = large; cavalry 1-3 small, 4+ "
    "large: `shield.csv` from_*). Today's numbers are inflated, so some small shields read as large (Byzantine Guard "
    "Archers: vanilla 3, today 17 -> large). Check a few in the sheet; a wrong size moves defence by 3. A shield tag "
    "in the viewer would settle it.",
    "**Tags against tiers**: most tier inversions in section 6 are units whose tags read a tier above or below their "
    "tier mark. The clearest: the Hell professionals (Hellforged Warriors / Halberdiers / Chosen) are tagged noble, "
    "old guard, elite in advanced plate, so they beat Commonwealth elites (they already do today). Either their tags "
    "or their tier mark should move.",
    "**Training kind 'none' and level 'none'** cost a point of attack, skill and morale each. Used by few units.",
    "**Nations without a line** in `nation.csv` add nothing (most European and Northmen nations). Add a row to "
    "give a nation its own lean.",
    "**Generals' bodyguards** are generated like everyone else (tier shows as 'general'). Today's design left them "
    "untouched; say if they should stay out when the file is written.",
]


def now(u):
    return {"men": u["men"], "hp": u["hp"], "pri_atk": u["pri"]["atk"], "pri_chg": u["pri"]["chg"],
            "sec_atk": u["sec"]["atk"], "sec_chg": u["sec"]["chg"], "arm": u["arm"], "dfn": u["dfn"],
            "shd": u["shd"], "mor": u["mor"], "disc": u["disc"], "speed": u["speed"]}


def anchors(tb):
    vanilla = {u["type"]: u for u in facts.parse(E.read(VANILLA))}
    out = []
    for name, tags, f, target in PLAIN:
        t = dict(tags, homeland="", species="europeans", nation="")
        fa = dict(dict(pri="", pri_missile="", sec="", sec_missile="", shield="large", mount="none", cavalry=False,
                       levels=[0]), **f)
        s = model.generate(fa, t, tb)
        v = vanilla[target]
        out.append({"name": "plain " + name, "tags": ", ".join("%s %s" % kv for kv in tags.items()) + ", " + f["pri"],
                    "got": "%d / %d / %d / %d / %d / %d" % (s["pri_atk"], s["pri_chg"], s["arm"], s["dfn"], s["shd"],
                                                            s["mor"]),
                    "want": "%d / %d / %d / %d / %d / %d" % (v["pri"]["atk"], v["pri"]["chg"], v["arm"], v["dfn"],
                                                             v["shd"], v["mor"]), "target": target})
    return out


def build(data=None, base=None, rule=None, tb=None):
    """rows for every unit; `base` (the frozen baseline, default baseline.json) feeds today's numbers, `rule` (the
    price rule) prices each generated row, `tb` the tables (default tables/)"""
    tb = tables.load() if tb is None else tb
    data = E.read() if data is None else data
    base = BL.load() if base is None else base
    fields = E.read_fields(data)
    units = facts.parse(data)
    BL.overlay(units, base)
    live = tagsrc.load_live()                       # also puts the viewer's unitlib on sys.path
    from unitlib import ss63meta
    meta = ss63meta.load(T.MOD)["units"]
    eunits = E.units(data)
    names = T.load_names(eunits)
    gates = T.load_gates()
    trows = T.build(eunits, meta, T.load_picks(), T.load_marks(), gates, names, T.load_keep_tiers())
    named = facts.named_live()
    rows, left, orphans = [], collections.Counter(), []
    for u, eu in zip(units, eunits):
        t = u["type"]
        assert t == eu["type"], (t, eu["type"])
        tr = trows.get(t, {})
        skip = tr.get("skip", "")
        if skip in LEFT_OUT or u["category"] in ("ship", "siege"):
            left[skip or u["category"]] += 1
            continue
        if not facts.handed_out(u, named):
            left["not handed out"] += 1
            orphans.append(names.get(t, t) + " (" + t + ")")
            continue
        lv = live.get(t.lower())
        if not lv:
            left["no tags"] += 1
            continue
        name = tr.get("name") or names.get(t, t)
        tier = tr.get("tier") or ("general" if skip == "general" else "")
        home = tr.get("home") or T._home(eu, meta.get(t.lower(), {}), gates.get(t, set()), name)[0]
        f = facts.classify(u, tb, name)
        f["levels"] = [r["idx"] for r in lv["runs"]] or [0]
        f["faction"] = home
        f["school"] = school_of(gates.get(t, set()))
        row = {"type": t, "name": name, "home": home, "tier": tier, "tags": lv["tags"], "src": lv["src"],
               "runs": lv["runs"], "facts": f, "now": now(u), "category": u["category"]}
        today = u.get("baseline") or fields.get(t, {})
        row["now"].update(cost=today.get("cost", 0), upkeep=today.get("upkeep", 0), training=today.get("training", ""))
        try:
            row["stats"] = model.generate(f, lv["tags"], tb)
        except KeyError as e:
            row["error"] = str(e).strip("'\"")
        if row.get("stats") and rule is not None:
            row["price"] = rule.price(W._numbers(row["stats"]), f["cavalry"], bool(f["pri_missile"]))
        rows.append(row)
    return rows, left, tb, orphans


def specialities_section(rows, tb):
    """section 9: each speciality line and how many units it reaches; lines reaching none are named (typo or no unit)"""
    hits = {}
    for r in rows:
        labels = {l for parts in (r.get("stats") or {}).get("why", {}).values() for l, _v in parts}
        for l in labels:
            if l.startswith("speciality "):
                hits[l] = hits.get(l, 0) + 1
    lines, dead = [], []
    for who, gears in tb["speciality"].items():
        for gear, row in gears.items():
            n = hits.get("speciality %s %s" % (who, gear), 0)
            lean = ", ".join("%s %+d" % (c, v) for c, v in row.items() if v)
            (lines if n else dead).append("%s %s (%s): %d" % (who, gear, lean, n) if n else "%s %s" % (who, gear))
    out = "\n## 9. Gear specialities\n\n`tables/speciality.csv`, units each line reaches: " + "; ".join(lines) + ".\n"
    if dead:
        out += "\n**Lines that reach no unit** (a typo, or nobody of that people carries it): " + ", ".join(dead) + ".\n"
    return out


def factions_section(rows, tb):
    """section 10: each override row, what it does and how many units it reaches"""
    lines = []
    for who, row in tb["override"].items():
        n = sum(1 for r in rows if r.get("stats") and who in (r["home"], r["tags"].get("nation")))
        lean = ", ".join(["men x%g" % row["men"]] * (row["men"] != 1)
                         + ["%s %+d" % (c, row[c]) for c in tables.COLS if row[c]])
        lines.append("- %s (%s): %d units%s" % (who, lean or "nothing", n,
                                                "" if n else " - **no unit has this home or nation**"))
    return ("\n## 10. Overrides\n\n`tables/override.csv`, by the unit's home faction (the sheet's `home`) or its "
            "nation, on top of everything else:\n\n" + "\n".join(lines) + "\n")


def _tier(tags):
    return report.TIER_LABEL.get(report.tag_tier(tags), report.tag_tier(tags))


def prices_section(rows, rule):
    van = {u["type"]: u for u in facts.parse(E.read(VANILLA))}
    tb = tables.load()
    lines = ["\n## 11. Prices (vanilla's scale, decided 2026-12-09)\n",
             "Rule fitted on vanilla's own units (`prices.py`): price per man = a + b x power, by class (foot / horse x "
             "melee / missile), times men x hit points; upkeep %.3f, weapon upgrade %.3f, armour upgrade %.3f of the "
             "price; custom battle = price; range %d..%d. Mercenary costs keep their ratio to the unit's old price.\n"
             % (rule.ratios["upkeep"], rule.ratios["wpn_upg"], rule.ratios["arm_upg"], rule.bottom, rule.top),
             "| anchor (vanilla numbers) | vanilla | rule |", "|---|---|---|"]
    for name in ("Town Militia", "Armored Sergeants", "Dismounted Chivalric Knights", "Chivalric Knights"):
        u = van[name]
        f = facts.classify(u, tb, name)
        real = E.read_fields(E.read(VANILLA))[name]["cost"]
        lines.append("| %s | %d | %d |" % (name, real, rule.price(prices.numbers(u), f["cavalry"],
                                                                     bool(f["pri_missile"]))["cost"]))
    priced = [r for r in rows if r.get("price")]
    med = lambda xs: report._fmt(report._med(list(xs)))

    def table(title, key):
        groups = collections.defaultdict(list)
        for r in priced:
            groups[key(r)].append(r)
        out = ["", title, "", "| %s | units | price today (median) | new price (median) | new men (median) |" % title.split()[1],
               "|---|---|---|---|---|"]
        for k, rs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
            out.append("| %s | %d | %s | %s | %s |" % (k, len(rs), med(r["now"]["cost"] for r in rs),
                                                     med(r["price"]["cost"] for r in rs), med(r["stats"]["men"] for r in rs)))
        return out

    lines += table("By tier (from the tags)", lambda r: _tier(r["tags"]))
    lines += table("By home faction", lambda r: r["home"] or "-")
    drops = sorted(priced, key=lambda r: r["price"]["cost"] - r["now"]["cost"])[:20]
    lines += ["", "Biggest drops: " + "; ".join("%s %d -> %d" % (r["name"], r["now"]["cost"], r["price"]["cost"])
                                                for r in drops) + "."]
    return "\n".join(lines) + "\n"


def status_section():
    base = BL.load()
    written = W._load_written()
    lines = ["\n## 12. Write status\n"]
    if not base["edu"]:
        lines.append("No baseline yet: nothing has been written. Today's numbers are read from the unit file.")
    else:
        lines.append("Baseline (`baseline.json`): %d units and %d merc lines frozen; today's numbers come from it."
                     % (len(base["edu"]), len(base["mercs"])))
    if written:
        moved = W.drift(E.read_fields(E.read()), MC.read_costs(MC.read()), written)
        lines.append("Last write (`written.json`): %d units, %d merc lines. Changed since by something else: %s."
                     % (len(written["edu"]), len(written["mercs"]), ("; ".join(moved[:20]) or "nothing")))
    else:
        lines.append("Nothing written now (no `written.json`).")
    return "\n".join(lines) + "\n"


def _spot(rows, values, tb, expected=None):
    with open(os.path.join(OUT, "spot_checks.md"), "w", encoding="utf-8") as f:
        f.write(spot.report(rows, values, tb, expected=expected))
    print("written", os.path.join(OUT, "spot_checks.md"))


USAGE = ("usage: python -m stat_generator [--write [--force] | --undo [--force] | [--tables DIR] --preview-json]")


def _flags(argv):
    """(mode, force, tables folder or None) or None for a bad command line: unknown flags, two modes, a lone
    --force, --tables without a folder or outside --preview-json"""
    argv, tables = list(argv), None
    if "--tables" in argv:
        i = argv.index("--tables")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            return None
        tables = argv[i + 1]
        del argv[i:i + 2]
    flags = set(argv)
    modes = flags & {"--write", "--undo", "--preview-json"}
    if flags - {"--write", "--undo", "--force", "--preview-json"} or len(modes) > 1 or len(flags) != len(argv):
        return None
    mode = {"--write": "write", "--undo": "undo", "--preview-json": "preview"}.get(next(iter(modes), ""), "dry")
    force = "--force" in flags
    if (force and mode not in ("write", "undo")) or (tables is not None and mode != "preview"):
        return None
    return mode, force, tables


def preview(tables_dir=None):
    """print what a write would change as one JSON document; writes no file (the stat tables tab)"""
    import contextlib, json
    from stat_generator import preview as PV
    with contextlib.redirect_stdout(sys.stderr):            # stdout carries the JSON only
        tb = tables.load(tables_dir or tables.FOLDER)
        rule = prices.fit(E.read(VANILLA), tb)
        data, mdata = W._read(W.EDU_PATH), W._read(W.MERC_PATH)
        base, written = BL.load(W.BASELINE), W._load_written()
        blocked = W.write_block(written, base)                  # before the freeze hides a lost baseline
        BL.freeze(base, E.read_fields(data), MC.read_costs(mdata), E.read_raw(data))   # in memory, as a write would
        rows = build(data, base, rule, tb)[0]
        out = PV.make(rows, base, rule, tb, data, mdata, written)
        out["blocked"] = blocked
    # UTF-8 whatever the console's codepage (found 2026-12-09: a cp1252 console wrote unit names as latin-1 bytes)
    sys.stdout.flush()
    sys.stdout.buffer.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
    sys.stdout.buffer.flush()
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    parsed = _flags(argv)
    if parsed is None:
        print(USAGE)
        return 64
    mode, force, tables_dir = parsed
    if mode == "preview":
        return preview(tables_dir)
    os.makedirs(OUT, exist_ok=True)
    if mode == "undo":
        return W.do_undo(force=force)
    tb = tables.load()
    rule = prices.fit(E.read(VANILLA), tb)
    if mode == "write":
        code = W.do_write(lambda data, base: build(data, base, rule)[0], rule, force=force)
        if code:
            return code
        data = E.read()
        base = BL.load()
        rows = build(data, base, rule)[0]
        now = E.read_fields(data)
        expected = W.changes(rows, base, rule, now)[0]      # every field the write owns, priced and re-spaced
        _spot(rows, now, tb, expected=expected)
        return 0
    rows, left, tb, orphans = build(rule=rule)
    data = E.read()
    ahead = BL.load()                                       # in memory only: what a write would start from
    fields = E.read_fields(data)
    BL.freeze(ahead, fields, MC.read_costs(MC.read()))
    print("written", W.save_notes(W.changes(rows, ahead, rule, fields)[2], os.path.join(OUT, "armour_levels.md"),
                                  title="Armour levels (dry run: what --write would do)"))
    report.write_sheet(rows, os.path.join(OUT, "sheet.csv"))
    text = report.analysis(rows, anchors(tb), left, tb, DECISIONS)
    text += ("\n## 8. Units nothing hands out\n\nNot in a recruit line, a start army, the mercenary pools, the campaign "
             "script or a script that gives units; not a bodyguard or a Legion type. Left out of this run. I propose "
             "deleting them (%d): %s.\n" % (len(orphans), ", ".join(orphans)))
    text += specialities_section(rows, tb)
    text += factions_section(rows, tb)
    text += prices_section(rows, rule)
    text += status_section()
    with open(os.path.join(OUT, "analysis.md"), "w", encoding="utf-8") as f:
        f.write(text)
    _spot(rows, None, tb)
    done = sum(1 for r in rows if r.get("stats"))
    print("%d units generated, %d with errors; left out: %s" % (
        done, len(rows) - done, ", ".join("%s %d" % kv for kv in sorted(left.items()))))
    print("written", os.path.join(OUT, "sheet.csv"))
    print("written", os.path.join(OUT, "analysis.md"))
    print("no game file was changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
