"""Remove gunmen units installed by install_gunmen.py.
usage: python uninstall_gunmen.py <SS6.3/data> <backup_tag> <Dictionary> [...] [--dry]

Per dictionary (looked up in the EDU): EDU block, EDB recruit_pool lines (by type), text keys
({Dict}, {Dict_descr}, {Dict_descr_short}), cards in ui/units/{commonwealth,mercs} and ui/unit_info/commonwealth.
The unit's models (soldier line / soldiers block / armour_ug_models) are removed from battle_models.modeldb if no
other EDU unit uses them, and their ss63_custom mesh + texture files are moved into the backup.
Everything touched is backed up to data/_backup_remove_<backup_tag>/ first."""
import sys, os, re, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeldb import parse


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def main():
    args = [a for a in sys.argv[1:] if a != "--dry"]
    DRY = "--dry" in sys.argv
    DATA, TAG, DICTS = args[0], args[1], args[2:]
    P = lambda *a: os.path.join(DATA, *a)
    BK = P(f"_backup_remove_{TAG}")
    MODELDB, EDU, EDB, TXT = (P("unit_models", "battle_models.modeldb"), P("export_descr_unit.txt"),
                              P("export_descr_buildings.txt"), P("text", "export_units.txt"))

    def wr(p, s, enc="latin-1"):
        if not DRY:
            open(p, "w", encoding=enc, newline="").write(s)

    def stash(src):                              # move a file into the backup, keeping its data-relative path
        dst = os.path.join(BK, os.path.relpath(src, DATA))
        print("  move", os.path.relpath(src, DATA))
        if not DRY:
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst)

    if not DRY:
        os.makedirs(BK, exist_ok=True)
        for f in (MODELDB, EDU, EDB, TXT):
            dst = os.path.join(BK, os.path.basename(f))
            if not os.path.exists(dst):
                shutil.copy2(f, dst)

    edu = rd(EDU)
    blocks = {m.group(0): m for m in re.finditer(r"^type\s+.*?(?=^\s*$)", edu, re.M | re.S)}
    types, models = [], set()
    for dic in DICTS:
        hit = [b for b in blocks if re.search(rf"^dictionary\s+{re.escape(dic)}\s*$", b, re.M)]
        assert len(hit) == 1, (dic, len(hit))
        b = hit[0]
        types.append(re.search(r"^type\s+(.+?)\s*$", b, re.M).group(1))
        sol = re.search(r"^soldier\s+([^,\s]+)", b, re.M)
        if sol:
            models.add(sol.group(1))
        for line in re.findall(r"^armour_ug_models\s+(.+)$", b, re.M):
            models |= {x.strip() for x in line.split(",")}
        blk = re.search(r"^soldiers\s.*?^\}", b, re.M | re.S)
        if blk:
            models |= set(re.findall(r"^\s{8}(\S+)\s*$", blk.group(0), re.M)) | set(re.findall(r"skeleton\s+(\S+)", blk.group(0)))
    for b in hit_blocks(blocks, DICTS):
        edu = edu.replace(b + "\n", "", 1) if (b + "\n") in edu else edu.replace(b, "", 1)
    edu = re.sub(r"(\r?\n){4,}", lambda m: m.group(1) * 3, edu)
    # models still used by another unit stay
    still = set()
    for m in re.finditer(r"^(?:soldier|armour_ug_models)\s+(.+)$", edu, re.M):
        still |= {x.strip() for x in m.group(1).split(",")}
    still |= set(re.findall(r"skeleton\s+(\S+)", edu))
    models -= still
    print("EDU: removed", types, "| models to drop:", sorted(models))
    wr(EDU, edu)

    edb = rd(EDB)
    lines = edb.split("\n")
    keep = [ln for ln in lines if not re.match(r'\s*recruit_pool\s+"(%s)"' % "|".join(map(re.escape, types)), ln)]
    print("EDB: removed", len(lines) - len(keep), "recruit lines")
    wr(EDB, "\n".join(keep))

    txt = rd(TXT, "utf-16")
    tl = txt.split("\n")
    keys = tuple("{" + d + k for d in DICTS for k in ("}", "_descr}", "_descr_short}"))
    tk = [ln for ln in tl if not ln.startswith(keys)]
    print("text: removed", len(tl) - len(tk), "lines")
    wr(TXT, "\n".join(tk), "utf-16")

    for dic in DICTS:
        for f in (P("ui", "units", "commonwealth", f"#{dic}.tga"), P("ui", "units", "mercs", f"#{dic}.tga"),
                  P("ui", "unit_info", "commonwealth", f"{dic}_info.tga")):
            if os.path.exists(f):
                stash(f)

    t = rd(MODELDB)
    count, (c0, c1), E = parse(t)
    drop = [e for e in E if e['name'] in models]
    files = set()
    for e in sorted(drop, key=lambda e: -e['span'][0]):
        s0, s1 = e['span']
        while s1 < len(t) and t[s1] in " \r\n":
            s1 += 1
        t = t[:s0] + t[s1:]
        files |= {p for p, _ in e['lods']} | {x for tx in e['tex'] for x in tx[1:3]} | {x for a in e['att'] for x in a[1:3]}
    t = t[:c0] + str(count - len(drop)) + t[c1:]
    c2, _, E2 = parse(t)
    assert c2 == count - len(drop) and len(E2) + 1 == c2 and not any(e['name'] in models for e in E2)
    print("modeldb:", count, "->", c2)
    wr(MODELDB, t)
    # custom files no remaining entry references
    used = {x for e in E2 for x in [p for p, _ in e['lods']] + [y for tx in e['tex'] for y in tx[1:3]] + [y for a in e['att'] for y in a[1:3]]}
    for f in sorted(files - used):
        if "ss63_custom" in f and os.path.exists(P(*f.split("/"))):
            stash(P(*f.split("/")))
    print("DRY RUN" if DRY else "removed")


def hit_blocks(blocks, dicts):
    return [b for b in blocks if any(re.search(rf"^dictionary\s+{re.escape(d)}\s*$", b, re.M) for d in dicts)]


if __name__ == "__main__":
    main()
