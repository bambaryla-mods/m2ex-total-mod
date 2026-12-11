"""School rework, phase 2 (2026-11-12): delete the 10 Commonwealth school building chains and move what they did into
the normal buildings, gated on the per-province school that script/ss63/schools.nut sets as a hidden resource.

  recruit lines   every Commonwealth recruit_pool line of a school level is copied into the recruitment buildings,
                  with `and hidden_resource school_<id>` added (auxilia -> school_native; its lore_* checks stay):
                      city    artillery -> siege          everything else -> barracks
                      castle  artillery -> castle_siege   cavalry -> equestrian   foot archers -> missiles
                              everything else (incl. guns) -> castle_barracks
                  A target level gets the line set of the highest school level whose settlement_min it reaches
                  (school levels list their full set, lower tiers included). Levels the Commonwealth cannot build
                  are skipped. The lines go at the END of the level's capability block (school_boons.nut finds them
                  there at runtime by their count, see school_boon_data.nut).
  native trickle  every auxilia unit once more in the first barracks level (city town_watch, castle mustering_hall),
                  pool 0 / 0.25 / 1, `and not hidden_resource school_native and event_counter SS63_NATIVE_MIL 1`
                  (tier-1 units) or SS63_NATIVE_PRO (higher tiers) - the phase 3 native boon switches them on.
  core effects    core_building / core_castle_building levels 1-5 (tier 1,1,2,3,4) get the schools' recruitment_slots
                  for the Commonwealth unconditionally, and each school's other capability lines (religion_level,
                  law_bonus, happiness_bonus) gated on that school's hidden resource.
  deleted         the 10 chains (EDB), the 16 Schooling triggers (EDCT; schools.nut grants the traits instead) and the
                  chains' text entries (text/export_buildings.txt).
  data            script/ss63/school_boon_data.nut: unit categories for the phase 3 boons, and the appended lines per level.

Source is always the pristine copy in data/_backup_schools_2026-11-12/ (taken before any edit), so a re-run starts over.
usage: python gen_school_migration.py [--apply]     (dry run by default; always writes school_migration_review.md)
"""
import sys as _sys
if "--force-superseded" not in _sys.argv:
    _sys.exit("SUPERSEDED 2026-11-14: this rebuilds its output from an older backup and would undo the school reworks (romanus/britonus/polonus/burgher_rework.py), the armour spread and the gun-unit moves. Pass --force-superseded only if you mean that.")
import collections, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
DATA = os.path.join(MOD, "data")
BACKUP = os.path.join(DATA, "_backup_schools_2026-11-12")
EDB_SRC = os.path.join(BACKUP, "export_descr_buildings.txt")
EDB = os.path.join(DATA, "export_descr_buildings.txt")
EDCT = os.path.join(DATA, "export_descr_character_traits.txt")
TEXT = os.path.join(DATA, "text", "export_buildings.txt")
EDU = os.path.join(DATA, "export_descr_unit.txt")
NUT = os.path.join(MOD, "script", "ss63", "school_boon_data.nut")
REVIEW = os.path.join(HERE, "school_migration_review.md")

FACTION = "commonwealth"
NL = "\r\n"
HIDDEN = ["school_polonus", "school_romanus", "school_britonus", "school_burgher", "school_native"]
SCHOOL_CHAINS = {  # chain -> school id
    "polish_nation": "polonus", "polish_nation_city": "polonus",
    "roman_nation": "romanus", "roman_nation_city": "romanus",
    "british_nation": "britonus", "british_nation_castle": "britonus",
    "burgher_nation": "burgher", "burgher_nation_castle": "burgher",
    "auxilia_nation": "native", "auxilia_nation_city": "native",
}
SCHOOL_ORDER = ["polonus", "britonus", "romanus", "burgher", "native"]
SMIN = {"village": 0, "town": 1, "large_town": 2, "city": 3, "large_city": 4, "huge_city": 5}
TARGETS = {  # (settlement type, kind) -> chain
    ("city", "artillery"): "siege", ("city", "cavalry"): "barracks", ("city", "archer"): "barracks",
    ("city", "infantry"): "barracks",
    ("castle", "artillery"): "castle_siege", ("castle", "cavalry"): "equestrian", ("castle", "archer"): "missiles",
    ("castle", "infantry"): "castle_barracks",
}
TRICKLE = {"city": "barracks", "castle": "castle_barracks"}  # first level of each
CORE = {"city": "core_building", "castle": "core_castle_building"}
CORE_TIER = [0, 0, 1, 2, 3]  # core level index -> school tier (0-based)
TRICKLE_POOL = ("0", "0.25", "1", "0")
MIXED_GUNS = {"Dunedain Arquebusier Company": "lore_dunedain", "Northmen Bandolets": "lore_northmen",
              "Elven Rifle Company": "lore_elven"}
BASIC = re.compile(r"^(Polish |Roman |British )?(Swordsmen of Empire( mounted)?|Empire archers|Halberdmen|Handgunners)$")

POOL = re.compile(r'^(\s*)recruit_pool\s+"([^"]+)"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+requires\s+(.*?)\s*$')
HEADER = re.compile(r"^\s+(\S+)\s+(city|castle)\s+requires\s+(.*?)\s*$")


def src(path):
    """the pristine copy in the backup folder once it exists (a re-run starts over), else the live file"""
    b = os.path.join(BACKUP, os.path.basename(path))
    return b if os.path.exists(b) else path


# --- EDB structure ----------------------------------------------------------------------------------------------
def strip_nl(l):
    return l.rstrip("\r\n")


def chain_spans(lines):
    """{chain: (first line, last line)} - from `building X` to its closing brace, by the standalone { } lines."""
    out = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^building\s+(\S+)\s*$", strip_nl(lines[i]))
        if not m:
            i += 1
            continue
        depth, j = 0, i + 1
        while j < len(lines):
            s = strip_nl(lines[j]).strip()
            if s == "{":
                depth += 1
            elif s == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        out[m.group(1)] = (i, j)
        i = j + 1
    return out


def parse_levels(lines, span):
    """Levels of one chain in order: {name, type, req, smin, cap_close (index of the capability block's `}`),
    pools [(unit, a, b, c, d, req, indent)], effects [stripped capability lines that are not recruit_pool]}"""
    a, b = span
    names = None
    levels = []
    i = a
    while i <= b:
        s = strip_nl(lines[i])
        m = re.match(r"^\s*levels\s+(.*)$", s)
        if m and names is None:
            names = m.group(1).split()
        h = HEADER.match(s)
        if h and names and h.group(1) in names:
            lv = {"name": h.group(1), "type": h.group(2), "req": h.group(3), "smin": None,
                  "cap_close": None, "pools": [], "effects": []}
            # the level block: next standalone `{` to its `}`
            depth, j = 0, i + 1
            in_cap, cap_depth = False, 0
            while j <= b:
                t = strip_nl(lines[j]).strip()
                if t == "{":
                    depth += 1
                    if in_cap and cap_depth == 0:
                        cap_depth = depth
                elif t == "}":
                    if in_cap and depth == cap_depth:
                        lv["cap_close"] = j
                        in_cap = False
                    depth -= 1
                    if depth == 0:
                        break
                elif t == "capability" and depth == 1:
                    in_cap, cap_depth = True, 0
                elif in_cap and depth == cap_depth and t and not t.startswith(";"):
                    pm = POOL.match(strip_nl(lines[j]))
                    if pm:
                        lv["pools"].append(pm.groups()[1:] + (pm.group(1),))
                    else:
                        lv["effects"].append(t)
                m2 = re.match(r"^settlement_min\s+(\S+)", t)
                if m2 and depth == 1:
                    lv["smin"] = m2.group(1)
                j += 1
            levels.append(lv)
            i = j
        i += 1
    return levels


def factions_of(req):
    m = re.search(r"factions\s*\{([^}]*)\}", req)
    return [f.strip() for f in m.group(1).split(",") if f.strip()] if m else []


def cw_can_build(req):
    fs = factions_of(req)
    return FACTION in fs or "northern_european" in fs


# --- EDU --------------------------------------------------------------------------------------------------------
def read_edu():
    units, cur = {}, None
    for raw in open(EDU, encoding="latin-1"):
        line = raw.split(";")[0].rstrip()
        m = re.match(r"^type\s+(.+?)\s*$", line)
        if m:
            cur = {"name": m.group(1)}
            units[cur["name"]] = cur
            continue
        if cur is None:
            continue
        m = re.match(r"^(category|class|attributes|stat_pri|stat_sec|stat_pri_armour|stat_cost|ownership)\s+(.*)$", line)
        if m:
            cur[m.group(1)] = [x.strip() for x in m.group(2).split(",")]
    return units


def kind_of(u):
    if u.get("category", [""])[0] == "siege":
        return "artillery"
    if u.get("category", [""])[0] == "cavalry":
        return "cavalry"
    if missile_primary(u) and not is_gun(u):
        return "archer"
    return "infantry"


def missile_primary(u):
    pri = u.get("stat_pri", [])
    return len(pri) > 5 and pri[5] == "missile"


def is_gun(u):
    attrs = u.get("attributes", [])
    pri = u.get("stat_pri", [])
    return "gunpowder_unit" in attrs or "gunmen" in attrs or (len(pri) > 6 and pri[6] == "missile_gunpowder")


def is_sword_shield(u):
    if u.get("category", [""])[0] != "infantry" or is_gun(u) or missile_primary(u):
        return False
    pri, sec = u.get("stat_pri", []), u.get("stat_sec", [])
    melee = pri if len(pri) > 8 and pri[5] == "melee" else sec if len(sec) > 8 and sec[5] == "melee" else None
    arm = u.get("stat_pri_armour", [])
    shield = int(arm[2]) if len(arm) > 2 and arm[2].lstrip("-").isdigit() else 0
    return melee is not None and melee[8] == "sword" and shield > 0


# --- main ---------------------------------------------------------------------------------------------------------
def main():
    apply = "--apply" in sys.argv
    if not os.path.exists(EDB_SRC):
        sys.exit(f"missing pristine source {EDB_SRC}")
    text = open(EDB_SRC, encoding="latin-1", newline="").read()
    lines = text.splitlines(keepends=True)
    edu = read_edu()
    spans = chain_spans(lines)
    review = ["# School migration review (gen_school_migration.py)", ""]

    # 1. the school levels: per school id and settlement type, list of tiers [{smin, pools, effects}]
    school = collections.defaultdict(dict)
    for chain, sid in SCHOOL_CHAINS.items():
        lvls = parse_levels(lines, spans[chain])
        assert len(lvls) == 4, (chain, len(lvls))
        stype = lvls[0]["type"]
        tiers = []
        for lv in lvls:
            pools = [p for p in lv["pools"] if FACTION in factions_of(p[5])]
            tiers.append({"smin": lv["smin"], "pools": pools, "effects": lv["effects"]})
        school[sid][stype] = tiers

    # The mixed gun companies stood in the burgher school with no lore check; they are native mixed regiments: the
    # natives handed Commonwealth guns, available as early as the Commonwealth's own handgunners (user, 2026-11-12).
    # They move to the native lines with the Polish Handgunners' pool and experience at every tier, gated on their own
    # people's lore instead of Polish religion.
    for stype in ("city", "castle"):
        for t in range(4):
            school["burgher"][stype][t]["pools"] = [p for p in school["burgher"][stype][t]["pools"]
                                                    if p[0] not in MIXED_GUNS]
            tpl = next(p for p in school["polonus"][stype][t]["pools"] if p[0] == "Polish Handgunners")
            for unit, lore in MIXED_GUNS.items():
                req = f"factions {{ {FACTION}, }} and hidden_resource {lore}"
                school["native"][stype][t]["pools"].append((unit,) + tpl[1:5] + (req, tpl[6]))

    # unknown units in the school lines
    missing = sorted({p[0] for sid in school for st in school[sid] for t in school[sid][st] for p in t["pools"]
                      if p[0] not in edu})
    if missing:
        review += ["**Units missing from the EDU (lines dropped):** " + ", ".join(missing), ""]

    # 2. inserts: target line index (the capability `}`) -> [new lines]
    inserts = collections.defaultdict(list)
    appended = []   # for the nut: {chain, level, n, units=[(unit, repl, max)]}
    review += ["## Recruit lines moved", "", "| Target level | Settlement | Tier | Lines |", "|---|---|---|---|"]
    per_target_detail = []
    for stype in ("city", "castle"):
        chains = sorted({c for (st, _k), c in TARGETS.items() if st == stype})
        for chain in chains:
            for li, lv in enumerate(parse_levels(lines, spans[chain])):
                if not cw_can_build(lv["req"]) or lv["smin"] not in SMIN or lv["cap_close"] is None:
                    continue
                new, units, seen = [], [], set()
                tiers_used = []
                for sid in SCHOOL_ORDER:
                    tiers = school[sid][stype]
                    tier = max((t for t in range(4) if SMIN[tiers[t]["smin"]] <= SMIN[lv["smin"]]), default=None)
                    if tier is None:
                        continue
                    tiers_used.append(f"{sid} {tier + 1}")
                    for unit, a, b, c, d, req, indent in tiers[tier]["pools"]:
                        if unit not in edu or TARGETS[(stype, kind_of(edu[unit]))] != chain:
                            continue
                        req2 = f"{req} and hidden_resource school_{sid}"
                        key = (unit, a, b, c, d, req2)
                        if key in seen:
                            continue
                        seen.add(key)
                        new.append(f'\t\t\t\trecruit_pool "{unit}"  {a}   {b}   {c}  {d}  requires {req2}{NL}')
                        units.append((unit, float(b), float(c)))
                if chain == TRICKLE[stype] and li == 0:
                    aux = school["native"][stype]
                    first = {}
                    for t in range(4):
                        for p in aux[t]["pools"]:
                            first.setdefault(p[0], (t, p))
                    for unit, (t, p) in first.items():
                        counter = "SS63_NATIVE_MIL" if t == 0 else "SS63_NATIVE_PRO"
                        req2 = f"{p[5]} and not hidden_resource school_native and event_counter {counter} 1"
                        a, b, c, d = TRICKLE_POOL
                        new.append(f'\t\t\t\trecruit_pool "{unit}"  {a}   {b}   {c}  {d}  requires {req2}{NL}')
                        units.append((unit, float(b), float(c)))
                if new:
                    inserts[lv["cap_close"]].extend(new)
                    appended.append({"chain": chain, "level": li, "name": lv["name"], "units": units})
                    review.append(f"| {chain} / {lv['name']} | {stype} {lv['smin']} | {', '.join(tiers_used)} | {len(new)} |")
                    per_target_detail.append((chain, lv["name"], units))

    # 3. core effects
    review += ["", "## Core building effects (Commonwealth only)", ""]
    for stype, chain in CORE.items():
        for li, lv in enumerate(parse_levels(lines, spans[chain])):
            if li >= len(CORE_TIER) or lv["cap_close"] is None:
                continue
            tier = CORE_TIER[li]
            new, slots = [], 0
            for sid in SCHOOL_ORDER:
                for eff in school[sid][stype][tier]["effects"]:
                    m = re.match(r"^recruitment_slots\s+(\d+)", eff)
                    if m:
                        slots = max(slots, int(m.group(1)))
                        continue
                    body, _, _ = eff.partition(";")
                    body = body.strip()
                    if " requires " in body:
                        body = f"{body} and hidden_resource school_{sid}"
                    else:
                        body = f"{body} requires factions {{ {FACTION}, }} and hidden_resource school_{sid}"
                    new.append(f"\t\t\t\t{body}{NL}")
            if slots:
                new.insert(0, f"\t\t\t\trecruitment_slots {slots} requires factions {{ {FACTION}, }} and not event_counter freeze_recr_pool 1{NL}")
            inserts[lv["cap_close"]].extend(new)
            review.append(f"- {chain} / {lv['name']} (tier {tier + 1}): slots {slots}, {len(new) - (1 if slots else 0)} gated effect lines")

    # 4. build the new EDB: inserts, then drop the school chains, then the hidden resources
    drop = set()
    for chain in SCHOOL_CHAINS:
        a, b = spans[chain]
        drop.update(range(a, b + 1))
        if b + 1 < len(lines) and not strip_nl(lines[b + 1]).strip():
            drop.add(b + 1)
    out = []
    for i, l in enumerate(lines):
        if i in inserts:
            out.extend(inserts[i])
        if i not in drop:
            out.append(l)
    new_text = "".join(out)
    m = re.search(r"^hidden_resources[^\r\n]*", new_text, re.M)
    names = m.group(0).split()[1:]
    add = [h for h in HIDDEN if h not in names]
    if add:
        new_text = new_text[:m.end()] + " " + " ".join(add) + new_text[m.end():]
    names = names + add
    left = [c for c in SCHOOL_CHAINS if re.search(r"\b" + c + r"\b", new_text)]
    level_names = set()
    for chain in SCHOOL_CHAINS:
        for lv in parse_levels(lines, spans[chain]):
            level_names.add(lv["name"])
    left += [n for n in level_names if re.search(r"\b" + n + r"\b", new_text)]

    # 5. EDCT: drop Trigger blocks that test a school level
    edct = open(src(EDCT), encoding="latin-1", newline="").read().splitlines(keepends=True)
    edct_out, k, dropped = [], 0, []
    while k < len(edct):
        m = re.match(r"^Trigger\s+(\S+)", edct[k])
        if m:
            j = k + 1
            while j < len(edct) and not re.match(r"^(Trigger\s|;-)", edct[j]):
                j += 1
            block = "".join(edct[k:j])
            bm = re.search(r"SettlementBuildingExists\s*[>=<]+\s*(\S+)", block)
            if bm and bm.group(1) in level_names:
                dropped.append(m.group(1))
                k = j
                continue
        edct_out.append(edct[k])
        k += 1

    # 6. text: drop {key} lines of the chains and their levels
    raw = open(src(TEXT), "rb").read()
    bom = raw[:2] == b"\xff\xfe"
    ttext = raw[2:].decode("utf-16-le") if bom else raw.decode("utf-16-le")
    keys = set(SCHOOL_CHAINS) | level_names
    tl = ttext.splitlines(keepends=True)
    keep, tdrop = [], 0
    for l in tl:
        km = re.match(r"^\{([^}]+)\}", l)
        if km:
            k2 = km.group(1)
            if any(k2 == x or k2.startswith(x + "_") for x in keys):
                tdrop += 1
                continue
        keep.append(l)

    # 7. boon data
    unit_names = sorted({u for a in appended for (u, _r, _m) in a["units"]})
    aux_tier1 = {p[0] for st in ("city", "castle") for p in school["native"][st][0]["pools"]}
    cats = {}
    for u in unit_names:
        e = edu[u]
        c = []
        if is_gun(e) or kind_of(e) == "artillery":
            c.append("gun")
        if kind_of(e) == "cavalry":
            c.append("cavalry")
        if is_sword_shield(e):
            c.append("sword")
        if BASIC.match(u) or u == "Piechota" or u in aux_tier1:
            c.append("basic")
        own = set(e.get("ownership", []))
        cost = int(e["stat_cost"][1]) if len(e.get("stat_cost", [])) > 1 else 0
        cats[u] = (c, own <= {FACTION, "slave"}, cost)

    nut = ["// GENERATED by _session_tools/gen_school_migration.py. Do not edit by hand.",
           "// units: unit -> { cats (gun|cavalry|sword|basic), excl (only the Commonwealth owns it), cost }",
           "// lines: per building level, the recruit lines this generator appended at the END of its capability block,",
           "//        in order: [unit, replenish, max]. school_boons.nut finds them as the level's last n recruit lines.",
           "return {", "  units = {"]
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    for u in unit_names:
        c, ex, cost = cats[u]
        nut.append(f'    [{q(u)}] = {{ cats = [{", ".join(q(x) for x in c)}], excl = {"true" if ex else "false"}, cost = {cost} }},')
    nut += ["  }", "  lines = ["]
    for a in appended:
        us = ", ".join(f"[{q(u)}, {r}, {m}]" for u, r, m in a["units"])
        nut.append(f'    {{ chain = "{a["chain"]}", level = {a["level"]}, name = "{a["name"]}", units = [{us}] }}')
    nut += ["  ]", "}"]

    # review summary
    review += ["", "## Deleted", "",
               f"- {len(SCHOOL_CHAINS)} chains ({len(level_names)} levels) from export_descr_buildings.txt",
               f"- {len(dropped)} EDCT triggers: {', '.join(dropped)}",
               f"- {tdrop} text lines from text/export_buildings.txt",
               f"- hidden resources now {len(names)} (added: {', '.join(add) if add else 'none, already there'})", ""]
    if left:
        review += ["**WARNING: names still referenced after deletion:** " + ", ".join(sorted(set(left))), ""]
    review += ["## Unit categories (phase 3 boons)", "",
               "Britonus: gun (guns + artillery). Polonus: cavalry. Romanus: sword (sword & shield infantry). Burgher: basic.",
               "excl = only the Commonwealth owns the unit (cost discount by editing the unit type; otherwise refunded).", "",
               "| Unit | Kind | Categories | excl | Cost |", "|---|---|---|---|---|"]
    for u in unit_names:
        c, ex, cost = cats[u]
        review.append(f"| {u} | {kind_of(edu[u])} | {', '.join(c) or '-'} | {'yes' if ex else 'no'} | {cost} |")
    review += ["", "## Lines per target level", ""]
    for chain, name, units in per_target_detail:
        review.append(f"- **{chain} / {name}** ({len(units)}): " + ", ".join(sorted({u for u, _r, _m in units})))

    open(REVIEW, "w", encoding="utf-8", newline="\n").write("\n".join(review) + "\n")
    total = sum(len(v) for v in inserts.values())
    print(f"{total} lines inserted into {len(inserts)} capability blocks; {len(appended)} recruitment levels")
    print(f"chains dropped: {len(SCHOOL_CHAINS)}; EDCT triggers dropped: {len(dropped)}; text lines dropped: {tdrop}")
    print(f"hidden resources: {len(names)}")
    if left:
        print("WARNING still referenced:", sorted(set(left)))
    print("review:", REVIEW)
    if not apply:
        print("dry run; pass --apply to write")
        return
    for p in (EDCT, TEXT):
        dst = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    open(EDB, "w", encoding="latin-1", newline="").write(new_text)
    open(EDCT, "w", encoding="latin-1", newline="").write("".join(edct_out))
    open(TEXT, "wb").write((b"\xff\xfe" if bom else b"") + "".join(keep).encode("utf-16-le"))
    for stale in (TEXT + ".strings.bin",):
        if os.path.exists(stale):
            shutil.move(stale, os.path.join(BACKUP, os.path.basename(stale)))
    open(NUT, "w", encoding="utf-8", newline="\n").write("\n".join(nut) + "\n")
    print("wrote", EDB, EDCT, TEXT, NUT)


if __name__ == "__main__":
    main()
