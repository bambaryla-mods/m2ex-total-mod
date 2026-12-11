"""Batch 2 (user 2026-12-03): EDB recruit lines of the batch-2 units (units: batch2_units.py).
Ledger .superpowers/sdd/2026-12-03-batch2/progress.md.
Each rule twins the recruit_pool lines of a TEMPLATE unit (only the lines whose requires-clause matches `where`):
the twin goes right after the template line, with the unit name swapped, optional pool numbers and requires-clause
rewrites. Idempotent: every run first removes the lines it added before (state batch2_recruit.json, exact lines).
usage: python batch2_recruit.py [--apply] | --remove     backup: data/_backup_tw_batch2_2026-12-03/pre_recruit_EDB"""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tw_common as tc

SD = tc.SD
EDB = os.path.join(SD, "export_descr_buildings.txt")
BACKUP = os.path.join(SD, "_backup_tw_batch2_2026-12-03")
STATE = os.path.join(HERE, "batch2_recruit.json")
LINE = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(\s+)(\S+\s+\S+\s+\S+\s+\S+)(\s+requires\s+.*?)(\r?)$')

DUE_ELITE = dict(template="me_dourhand_flails", where=r"factions \{ duergar, \}")
# (unit, rule): pool = "initial rate max experience" (None: the template's); sub = [(regex, replacement)] on requires
RULES = [
    # Duergar: Factotums with the Duergar elites (ESC_GOBLINS, dwarven faith 80)
    ("tw_factotum_adjudicators", dict(DUE_ELITE)),
    ("tw_factotum_arbalests", dict(DUE_ELITE)),
    ("tw_factotum_conduits", dict(DUE_ELITE)),
    # beyond elite: the same buildings, the last escalation window, slow pools
    ("tw_imperfect", dict(DUE_ELITE, pool="1  0.06  1  2", sub=[(r"ESC_GOBLINS", "ESC_DOMINION")])),
    ("tw_aurorans", dict(DUE_ELITE, pool="1  0.06  1  2", sub=[(r"ESC_GOBLINS", "ESC_DOMINION")])),
    ("tw_akhulahan", dict(DUE_ELITE, pool="0  0.04  1  3", sub=[(r"ESC_GOBLINS", "ESC_DOMINION")], last=True)),
    # Duergar militia: Maormer thralls where the Iron Halberdiers are, no faith / escalation gate
    ("tw_thrall_javelins", dict(template="me_dourhand_halberds", where=r"factions \{ duergar, \}",
                                requires="requires factions { duergar, }", pool="1  0.15  2  0")),
    ("tw_thrall_archers", dict(template="me_dourhand_halberds", where=r"factions \{ duergar, \}",
                               requires="requires factions { duergar, }", pool="1  0.15  2  0")),
    ("tw_thrall_spears", dict(template="me_dourhand_halberds", where=r"factions \{ duergar, \}",
                              requires="requires factions { duergar, }", pool="1  0.15  2  0")),
]

# Refugees (items 8/9): twins of the Keep's volunteer line "Merc Cuirassiers" (plain commonwealth gate, one per Keep
# level = every Commonwealth castle). Limited: 1 at most, one every 10 turns. The contact counters REFUGEE_ELF /
# REFUGEE_ORC are set by script/ss63/refugees.nut. Elves also need the castle's region to be of the colour's school.
# CASTLE_KEEP RERUN WIPES THESE: rerun this tool after castle_keep.py.
from batch2_units import REFUGEES
# review 2026-12-03: main castle settlements never get a Keep (castle_keep.py) and recruit from castle_barracks ->
# its 5 volunteer lines are twinned too (the refugee requires-clause replaces their cw_noschool gate)
KEEP = dict(template="Merc Cuirassiers", where=r"factions \{ commonwealth, \}\s*$", pool="0  0.1  1  0")
CASTLE = dict(KEEP, where=r"cw_noschool", building="castle_barracks")
for _rule in (KEEP, CASTLE):
    for _c, _types in REFUGEES["elf"].items():
        for _t in _types:
            RULES.append((_t, dict(_rule, requires="requires factions { commonwealth, } and hidden_resource school_"
                                                  f"{REFUGEES['elf_school'][_c]} and event_counter REFUGEE_ELF 1")))
    for _t in REFUGEES["orc"]:
        RULES.append((_t, dict(_rule, requires="requires factions { commonwealth, } and event_counter REFUGEE_ORC 1")))


def strip(lines, state):
    drop = set(state)
    return [l for l in lines if l not in drop]


def plan(lines):
    """new line list + the added lines"""
    added, extra = [], {}                    # template line index -> [twins]
    bld, cur = [], None                      # the building each line sits in (rule key `building`)
    for l in lines:
        b = re.match(r"\s*building\s+(\S+)", l)
        cur = b.group(1) if b else cur
        bld.append(cur)
    for unit, r in RULES:
        hits = []
        for i, l in enumerate(lines):
            m = LINE.match(l)
            if m and m.group(2) == r["template"] and re.search(r["where"], m.group(5)) and                     r.get("building", bld[i]) == bld[i]:
                hits.append((i, m))
        if r.get("last"):
            hits = hits[-1:]
        assert hits, (unit, r["template"])
        for i, m in hits:
            req = m.group(5)
            if r.get("requires"):
                req = " " + r["requires"]
            for a, b in r.get("sub", []):
                req = re.sub(a, b, req)
            new = f'{m.group(1)}"{unit}"{m.group(3)}{r.get("pool") or m.group(4)}{req}{m.group(6)}'
            extra.setdefault(i, []).append(new)
            added.append(new)
    out = []
    for i, l in enumerate(lines):
        out.append(l)
        out += extra.get(i, [])
    return out, added


def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else []
    text = tc.rd(EDB)
    lines = strip(text.split("\n"), state)
    if "--remove" in sys.argv:
        new = "\n".join(lines)
        open(EDB, "w", encoding="latin-1", newline="").write(new)
        os.remove(STATE)
        print("removed", len(state))
        return
    out, added = plan(lines)
    from collections import Counter
    print(Counter(LINE.match(l).group(2) for l in added))
    if "--apply" not in sys.argv:
        for l in added[:4] + added[-4:]:
            print(" ", l.strip())
        return
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "pre_recruit_export_descr_buildings.txt")
    if not os.path.exists(dst):
        shutil.copy2(EDB, dst)
    new = "\n".join(out)                   # computed before open "w" (it truncates first)
    open(EDB, "w", encoding="latin-1", newline="").write(new)
    json.dump(added, open(STATE, "w"), indent=0)
    print("applied", len(added))


if __name__ == "__main__":
    main()
