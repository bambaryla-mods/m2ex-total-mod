"""Riding rows for general figures (user 2026-12-11): the officer model of a general_unit is the general's own figure,
and the engine puts it into whatever unit the general leads. An officer model with only a foot row then stands on
the horse's back when that unit is cavalry (seen with the undead tw_worm_cult; that one is patched by evil_import.py).
Every general_unit officer without a horse row gets horse + camel rows picked by its foot skeleton (RIDE below, the
riding skeleton SS6.3 models of the same family use) and an elephant-crew row.

usage: python general_rows.py [--apply | --remove]       (dry run without arguments)
backup: data/_backup_general_rows_2026-12-11/battle_models.modeldb (first apply); manifest general_rows.json =
the rows added per model, --remove takes exactly those out."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "tw_build"), os.path.join(HERE, "unit_models")]
import tw_common as tc
from modeldb import parse, emit

SD = tc.SD
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_general_rows_2026-12-11")
MANIFEST = os.path.join(HERE, "general_rows.json")
SHIELD = "fs_test_shield"
# foot primary skeleton (lower case) -> (riding skeleton, its weapon attachment); the most used pairings in the modeldb
RIDE = {
    "mtw2_mace": ("MTW2_HR_Mace", ["MTW2_Mace_Primary", SHIELD]),
    "mtw2_slow_swordsman": ("MTW2_HR_Sword", ["MTW2_Sword_Primary", SHIELD]),
    "mtw2_swordsman": ("MTW2_HR_Sword", ["MTW2_Sword_Primary", SHIELD]),
    "mtw2_2hswordsman": ("warhammer_hr_2h", ["MTW2_Mace_Primary"]),
    "mtw2_2h_axe": ("warhammer_hr_2h", ["MTW2_Mace_Primary"]),
    "warhammer_scale1.1_mace": ("warhammer_scale1.1_hr_mace", ["warhammer_scale1.1_mace_primary", SHIELD]),
    "mtw2_dwarf_mace": ("MTW2_Dwarf_HR_Sword_new", ["MTW2_Dwarf_Sword_Primary_new"]),
    "mtw2_dwarf_fast_2h_axe": ("MTW2_Dwarf_HR_Sword_new", ["MTW2_Dwarf_Sword_Primary_new"]),
    "warhammer_orc_scale1.2_double_axe_slow": ("warhammer_orc_boar_scale1.2_sword", ["MTW2_Sword_Primary", SHIELD]),
    "mtw2_fast_longbowman_string": ("MTW2_HR_Bow", ["MTW2_HR_Bow_Primary"]),
    "mtw2_fast_spear": ("MTW2_HR_Spear", ["MTW2_HR_spear_Primary", SHIELD]),
    "mtw2_legion_pilum": ("MTW2_HR_Javelin", ["MTW2_HR_Javelin_Primary"]),
    "mtw2_goblin_mace": ("EUR_Goblin_HR_Sword", ["MTW2_Goblin_Mace_Primary", SHIELD]),
}
ELEPHANT = dict(type="elephant", pskel="MTW2_Elephant_Crew", sskel="", pri=["MTW2_Sword_Primary"], sec=[])


def general_officers():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", tc.rd(os.path.join(SD, "export_descr_unit.txt"))):
        if re.search(r"(?m)^attributes[^\r\n]*\bgeneral_unit\b", b):
            # no officer: the general is one of the soldiers -> the soldier model (foot bodyguards only)
            figs = tc.getall(b, "officer") or ([] if tc.get(b, "mount") else [tc.nums(tc.get(b, "soldier"))[0]])
            for o in figs:
                out.setdefault(o.lower(), []).append(tc.get(b, "type"))
    return out


def plan(E):
    """{model: rows to add}; unknown foot skeletons are reported, not guessed"""
    add, unknown = {}, {}
    for name, units in general_officers().items():
        e = E.get(name)
        if not e:
            continue
        types = {q["type"].lower() for q in e["mounts"]}
        if "horse" in types:
            continue
        foot = next((q for q in e["mounts"] if q["type"].lower() == "none"), None)
        r = RIDE.get(foot["pskel"].lower()) if foot else None
        if not r:
            unknown[name] = (foot["pskel"] if foot else None, units)
            continue
        rows = [dict(type=t, pskel=r[0], sskel="", pri=list(r[1]), sec=[]) for t in ("horse", "camel") if t not in types]
        if "elephant" not in types:
            rows.append(dict(ELEPHANT))
        add[e["name"]] = rows
    return add, unknown


def rewrite(st, E, change):
    """change(entry) -> True when it altered entry['mounts']; only the FIRST definition of a name (the one the game
    uses; E holds those) is touched; entries re-emitted from the end of the file"""
    count, _, L = parse(st)
    for e in sorted(E.values(), key=lambda e: -e["span"][0]):
        if change(e):
            s0, s1 = e["span"]
            st = st[:s0] + emit(e).rstrip(" \r\n") + " \r\n" + st[s1:].lstrip(" \r\n")
    c2, _, E2 = parse(st)
    assert c2 == count and len(E2) == len(L), (c2, len(E2), len(L))
    return st


def main():
    st = tc.rd(MDB)
    E = {}
    for e in parse(st)[2]:
        E.setdefault(e["name"].lower(), e)
    if "--remove" in sys.argv:
        M = json.load(open(MANIFEST))

        def drop(e):
            rows = M.get(e["name"])
            if not rows:
                return False
            e["mounts"] = [q for q in e["mounts"] if not any(q == r for r in rows)]
            return True
        open(MDB, "w", encoding="latin-1", newline="").write(rewrite(st, E, drop))
        os.remove(MANIFEST)
        print("removed rows from", sorted(M))
        return
    add, unknown = plan(E)
    for n, rows in add.items():
        print(f"{n}: + {[(r['type'], r['pskel']) for r in rows]}")
    for n, (f, us) in unknown.items():
        print(f"SKIPPED {n}: foot skeleton {f} not in RIDE ({us})")
    if "--apply" not in sys.argv or not add:
        return
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "battle_models.modeldb")):
        shutil.copy2(MDB, os.path.join(BACKUP, "battle_models.modeldb"))
    have = {s.lower() for s in tc.ss_skeletons()}
    for rows in add.values():
        for r in rows:
            assert r["pskel"].lower() in have, r["pskel"]

    def put(e):
        rows = add.get(e["name"])
        if not rows:
            return False
        e["mounts"] = e["mounts"] + [dict(r) for r in rows]
        return True
    new = rewrite(st, E, put)                     # computed before open "w" truncates
    open(MDB, "w", encoding="latin-1", newline="").write(new)
    M = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    M.update(add)
    json.dump(M, open(MANIFEST, "w"), indent=1)
    print("applied to", len(add), "models")


if __name__ == "__main__":
    main()
