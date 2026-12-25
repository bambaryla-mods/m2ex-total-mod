"""Texture rows for hired units (user 2026-12-12: "hell nurglings are invisible for dead kings").
descr_mercenaries sells a unit to every faction of the line's religions. A unit WITHOUT the mercenary_unit attribute is
drawn with the hirer's own modeldb row, so a hirer without a row gets invisible men. This gives every model of such a
unit (soldier, armour upgrades, officers, mount) a copy of its merc row (else slave, else the first) for each possible
hirer. mercenary_unit units use the merc row and are left alone.
Re-run after changing descr_mercenaries, a faction's religion or adding a faction.

usage: python merc_rows.py [--apply | --remove]       (dry run without arguments; "0 models" = nothing missing)
       python merc_rows.py --cards FACTION...|all [--apply]   unit cards of everything FACTION can hire, copied
       from ui/*/mercs, else the unit's owner, else any folder that has it; existing cards are never replaced; list in merc_rows_cards.json, --remove deletes them
backup: data/_backup_merc_rows_2026-12-12/battle_models.modeldb (first apply); manifest merc_rows.json =
{model: {tex: [factions], att: [factions]}}, --remove takes exactly those out."""
import os, re, sys, json, shutil
from collections import defaultdict
from general_rows import tc, parse, rewrite, SD, MDB, HERE

BACKUP = os.path.join(SD, "_backup_merc_rows_2026-12-12")
MANIFEST = os.path.join(HERE, "merc_rows.json")
CARDS = os.path.join(HERE, "merc_rows_cards.json")
MERCS = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt")


def religions():
    out = {}
    for b in re.split(r"\r?\n(?=faction\s)", tc.rd(os.path.join(SD, "descr_sm_factions.txt"))):
        m = re.match(r"faction\s+(\w+)", b)
        if m:
            out[m.group(1)] = tc.get(b, "religion")
    return out


def hirers():
    """{unit: factions that can hire it}"""
    rel, out = religions(), defaultdict(set)
    for l in tc.rd(MERCS).splitlines():
        l = l.split(";")[0]
        m = re.match(r"\s*unit\s+(.+?)\s*,?\s+exp\s", l)
        if m:
            r = re.search(r"religions\s*\{([^}]*)\}", l)
            out[m.group(1)] |= {f for f in rel if not r or rel[f] in r.group(1).split()}
    return out


def mount_models():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", tc.rd(os.path.join(SD, "descr_mount.txt"))):
        if b.startswith("type"):
            out[tc.get(b, "type").lower()] = tc.get(b, "model").lower()
    return out


def plan(E):
    need, mounts = defaultdict(set), mount_models()
    units = tc.blocks(os.path.join(SD, "export_descr_unit.txt"))
    for u, facs in hirers().items():
        b = units.get(u)
        if b is None:
            print("NOT IN EDU:", u)
            continue
        if "mercenary_unit" in tc.nums(tc.get(b, "attributes")):
            continue
        models = [tc.nums(tc.get(b, "soldier"))[0], *tc.look_models(b), *tc.getall(b, "officer")]
        models.append(mounts.get(tc.get(b, "mount").lower(), ""))
        for m in models:
            if m.lower() in E:
                need[m.lower()] |= facs
    add = {}
    for m, facs in need.items():
        e = E[m]
        # a model with no rows of a kind (no attachments) has nothing to copy
        miss = {k: sorted(facs - {r[0].lower() for r in e[k]}) if e[k] else [] for k in ("tex", "att")}
        if any(miss.values()):
            add[e["name"]] = miss
    return add


def cards(factions, write):
    """copy the missing unit + info cards of hireable units into the factions' folders"""
    units, ui = tc.blocks(os.path.join(SD, "export_descr_unit.txt")), os.path.join(SD, "ui")
    made, none = [], []
    for u, facs in sorted(hirers().items()):
        d = tc.get(units[u], "dictionary")
        own = sorted(tc.nums(tc.get(units[u], "ownership")), key=lambda f: f == "slave")   # real owners first
        for f in sorted(facs & set(factions)):
            for sub, name in (("units", f"#{d}.tga"), ("unit_info", f"{d}_info.tga")):
                dst = os.path.join(ui, sub, f, name)
                if os.path.exists(dst):
                    continue
                src = next((p for p in (os.path.join(ui, sub, s, name) for s in ("mercs", *own, "undead", *sorted(os.listdir(os.path.join(ui, sub)))))
                            if os.path.exists(p)), None)
                if not src:
                    none.append(f"{f}/{name}")
                    continue
                if write:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                made.append(os.path.relpath(dst, SD))
    if write and made:
        old = json.load(open(CARDS)) if os.path.exists(CARDS) else []
        json.dump(sorted(set(old) | set(made)), open(CARDS, "w"), indent=1)
    print(len(made), "cards", "copied" if write else "to copy", "| no source:", none)


def donor(rows):
    by = {r[0].lower(): r for r in reversed(rows)}
    return by.get("merc") or by.get("slave") or rows[0]


def main():
    if "--cards" in sys.argv:
        facs = [a for a in sys.argv[1:] if not a.startswith("--")]
        facs = list(religions()) if facs == ["all"] else facs
        assert facs and set(facs) <= set(religions()), facs
        cards(facs, "--apply" in sys.argv)
        return
    st = tc.rd(MDB)
    E = {}
    for e in parse(st)[2]:
        E.setdefault(e["name"].lower(), e)
    M = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}
    if "--remove" in sys.argv:
        def drop(e):
            if e["name"] not in M:
                return False
            for k, facs in M[e["name"]].items():
                e[k] = [r for r in e[k] if r[0] not in facs]
            return True
        new = rewrite(st, E, drop)                # computed before open "w" truncates
        open(MDB, "w", encoding="latin-1", newline="").write(new)
        os.remove(MANIFEST)
        for rel in json.load(open(CARDS)) if os.path.exists(CARDS) else []:
            if os.path.exists(os.path.join(SD, rel)):
                os.remove(os.path.join(SD, rel))
        if os.path.exists(CARDS):
            os.remove(CARDS)
        print("removed rows from", len(M), "models")
        return
    add = plan(E)
    for n, miss in sorted(add.items()):
        print(f"{n}: + {miss['tex'] or miss['att']} from {donor(E[n.lower()]['tex'])[0]}")
    print(len(add), "models")
    if "--apply" not in sys.argv or not add:
        return
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "battle_models.modeldb")):
        shutil.copy2(MDB, os.path.join(BACKUP, "battle_models.modeldb"))

    def put(e):
        if e["name"] not in add:
            return False
        for k, facs in add[e["name"]].items():
            if facs:
                d = donor(e[k])
                e[k] = e[k] + [(f, *d[1:]) for f in facs]
        return True
    new = rewrite(st, E, put)
    open(MDB, "w", encoding="latin-1", newline="").write(new)
    for n, miss in add.items():
        for k, facs in miss.items():
            old = M.setdefault(n, {}).setdefault(k, [])
            old += [f for f in facs if f not in old]
    json.dump(M, open(MANIFEST, "w"), indent=1)
    print("applied")


if __name__ == "__main__":
    main()
