"""Thorn units' flagless flag bearer (user look-check 2026-11-25). DaC's dorwin_flag officer model is a man with a
sword and a bare pole (no flag cloth; DaC ships it so). Every EDU block that names it: the line goes when the block
already has banner_thorns, else it becomes banner_thorns. Run faction_textures.py afterwards (banner_thorns needs a
texture row for every owner of the units that now carry it).
usage: python thorn_officers.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-25/export_descr_unit.txt"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU = os.path.join(SD, "export_descr_unit.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-25")
OLD, NEW = "dorwin_flag", "banner_thorns"


def fix_officers(officers):
    """The same rule on an officer list (build_new_units plans with it)."""
    if OLD not in officers:
        return list(officers)                            # repeated officers elsewhere are deliberate: untouched
    if NEW in officers:
        return [o for o in officers if o != OLD]
    return [NEW if o == OLD else o for o in officers]


def fix(edu):
    parts = re.split(r"(\n(?=type\s))", edu)
    changed = []
    for k, b in enumerate(parts):
        if not re.search(rf"(?m)^officer[ \t]+{OLD}[ \t]*\r?$", b):
            continue
        has_new = re.search(rf"(?m)^officer[ \t]+{NEW}[ \t]*\r?$", b)
        if has_new:
            b2 = re.sub(rf"(?m)^officer[ \t]+{OLD}[ \t]*\r?\n", "", b)
        else:
            b2 = re.sub(rf"(?m)^(officer[ \t]+){OLD}([ \t]*\r?)$", rf"\g<1>{NEW}\g<2>", b)
        parts[k] = b2
        changed.append(re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1))
    return "".join(parts), changed


def apply(dry):
    t = open(EDU, encoding="latin-1", newline="").read()
    t2, changed = fix(t)
    print(f"{len(changed)} units: {changed}", "(dry)" if dry else "")
    if dry or not changed:
        return
    os.makedirs(BACKUP, exist_ok=True)
    bk = os.path.join(BACKUP, "export_descr_unit.txt")
    if not os.path.exists(bk):
        shutil.copy2(EDU, bk)
    open(EDU, "w", encoding="latin-1", newline="").write(t2)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
