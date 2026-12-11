"""Recruitment filter (the people buttons on the Commonwealth recruitment list): read every Commonwealth
recruit_pool line in export_descr_buildings.txt and write the unit -> groups table the script reads
(script/ss63/recruit_groups.nut). READ-ONLY on the EDB.

Groups, per LINE (a unit recruited by two buildings can sit in two groups):
  the four schools  polish/roman/burgher/british_nation[_city|_castle]  -> polonus, romanus, burgher, british
  auxilia           auxilia_nation[_city]: by its lore requirement       -> dunedain, dwarves, elves, northmen
                    no lore requirement                                  -> european
  everything else   barracks, cannon, missiles, core buildings ...       -> other

History: a first version tagged each line with `and not event_counter ss63_rf_hide_<group> 1` so the native list
could be filtered. It cannot: M2 evaluates recruit_pool requirements when it updates the pools (turn start,
building changes), not when it builds the list, so flipping counters mid-turn changes nothing. The script now
draws its own filtered grid over the native one instead. Existing tags are still stripped if found.

usage: python gen_recruit_filter.py [--apply]     (dry run by default)
"""
import collections, os, re, sys

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDB = os.path.join(MOD, "data", "export_descr_buildings.txt")
OUT = os.path.join(MOD, "script", "ss63", "recruit_groups.nut")
FACTION = "commonwealth"

GROUPS = [  # id, button label - in button order
    ("polonus", "Polonus"), ("romanus", "Romanus"), ("burgher", "Burgher"), ("british", "British"),
    ("dunedain", "Dunedain"), ("dwarves", "Dwarves"), ("elves", "Elves"), ("northmen", "Northmen"),
    # 2026-11-18: "european" (lore-less native lines) and "renaissance" are empty since the Native/Renaissance merge
]
# 2026-11-24: the Renaissance nations are retired (retire_renaissance.py); "native" = the protectorate lines (prot_<id>)
GROUPS += [("native", "Protectorate"), ("other", "Other")]
SCHOOL = {"polish_nation": "polonus", "polish_nation_city": "polonus", "roman_nation": "romanus",
          "roman_nation_city": "romanus", "burgher_nation": "burgher", "burgher_nation_castle": "burgher",
          "british_nation": "british", "british_nation_castle": "british"}
AUXILIA = {"auxilia_nation", "auxilia_nation_city"}
LORE = {"lore_dunedain": "dunedain", "lore_dwarven": "dwarves", "lore_elven": "elves", "lore_northmen": "northmen"}

CLAUSE = re.compile(r"\s+and not event_counter ss63_rf_hide_\w+ 1")
CLAUSE_BYTES = re.compile(rb" and not event_counter ss63_rf_hide_\w+ 1")
POOL = re.compile(r'^(\s*recruit_pool\s+"([^"]+)".*?requires\s+)(.*)$')


def lore_group(req):
    for res, g in LORE.items():
        if re.search(r"hidden_resource\s+" + res + r"\b", req):
            return g
    return "european"


# Since the school rework (gen_school_migration.py, 2026-11-12) the school lines live in the normal buildings and carry
# the province's school as `hidden_resource school_<id>`; the native trickle lines carry SS63_NATIVE_MIL/PRO.
SCHOOL_RES = {"school_polonus": "polonus", "school_romanus": "romanus", "school_burgher": "burgher",
              "school_britonus": "british", "school_renaissance": "renaissance"}
# the native school's own artillery set (cw_artillery_sets.py, 2026-11-16) has no lore requirement
NATIVE_ARTILLERY = re.compile(r"^Native (Cannon|Serpentine|Mortar|Ribault|Rocket Launcher)$")


def group_of(building, req, unit=""):
    if re.search(r"(?<!not )hidden_resource\s+prot_\w+", req):
        return "native"
    for res, g in SCHOOL_RES.items():
        if re.search(r"(?<!not )hidden_resource\s+" + res + r"\b", req):
            return g
    if NATIVE_ARTILLERY.match(unit) and re.search(r"(?<!not )hidden_resource\s+school_native\b", req):
        return "native"
    if re.search(r"(?<!not )hidden_resource\s+school_native\b", req) or re.search(r"event_counter\s+SS63_NATIVE_(MIL|PRO)\b", req):
        return lore_group(req)
    if building in SCHOOL:
        return SCHOOL[building]
    if building in AUXILIA:
        for res, g in LORE.items():
            if re.search(r"hidden_resource\s+" + res + r"\b", req):
                return g
        return "european"
    return "other"


def main():
    apply = "--apply" in sys.argv
    raw = open(EDB, "rb").read()
    text = raw.decode("latin-1")  # byte-preserving; the file is mostly ASCII
    nl = "\r\n" if "\r\n" in text else "\n"
    out, building = [], None
    units = collections.defaultdict(set)
    count = collections.Counter()
    shared = []
    for line in text.replace("\r\n", "\n").split("\n"):   # the castle_keep block is LF-only (2026-11-27 fix)
        m = re.match(r"\s*building\s+(\S+)", line)
        if m:
            building = m.group(1)
        pm = POOL.match(line)
        if pm and building:
            head, unit, req = pm.groups()
            body, sep, comment = req.partition(";")
            fac = re.search(r"factions\s*\{([^}]*)\}", body)
            if fac and FACTION in [f.strip() for f in fac.group(1).split(",")]:
                others = [f.strip() for f in fac.group(1).split(",") if f.strip() and f.strip() != FACTION]
                if others:
                    shared.append((building, unit, others))
                body = CLAUSE.sub("", body).rstrip()
                g = group_of(building, body, unit)
                count[g] += 1
                units[unit].add(g)
        out.append(line)

    print(f"{sum(count.values())} {FACTION} recruit lines tagged:")
    for g, label in GROUPS:
        print(f"  {label:9} {count[g]:4} lines")
    multi = {u: g for u, g in units.items() if len(g) > 1}
    print(f"{len(units)} units; {len(multi)} sit in two or more groups (recruited by buildings of both):")
    for u, g in sorted(multi.items()):
        print(f"    {u}: {', '.join(sorted(g))}")
    if shared:
        print(f"! {len(shared)} lines also name other factions (the counters only ever rise during the player's own turn):")
        for b, u, o in shared[:10]:
            print(f"    {b}: {u} - also {', '.join(o)}")

    labels = dict(GROUPS)
    nut = ["// GENERATED by _session_tools/gen_recruit_filter.py from export_descr_buildings.txt. Do not edit by hand.",
           "// groups: button order. units: unit type name -> the groups whose recruit lines offer it.",
           "return {", "  groups = ["]
    nut += [f'    {{ id = "{g}", label = "{labels[g]}" }}' for g, _ in GROUPS]
    nut += ["  ]", "  units = {"]
    for u in sorted(units):
        name = u.replace("\\", "\\\\").replace('"', '\\"')
        # Quirrel needs a comma after a ["key"] = value slot (newlines alone do not separate them)
        nut.append(f'    ["{name}"] = [{", ".join(chr(34) + g + chr(34) for g in sorted(units[u]))}],')
    nut += ["  }", "}"]

    stripped = CLAUSE_BYTES.sub(b"", raw)
    if apply:
        if stripped != raw:  # tags from the old event-counter version: take them out
            open(EDB, "wb").write(stripped)
            print("stripped old ss63_rf tags from", EDB)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(nut) + "\n")
        print("wrote", OUT)
    else:
        print("dry run; pass --apply to write", OUT)


if __name__ == "__main__":
    main()
