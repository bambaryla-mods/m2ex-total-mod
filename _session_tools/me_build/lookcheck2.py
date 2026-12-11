"""User gun look-check round 2 (2026-11-25):
- Thorns' and Dol Amroth's battle captains (descr_character type general) wore Northern_Captain, whose every texture row
  is the Polish captain: they now use their named characters' model (Northern_General / the Swan Knight officer).
- Blue-Crag's cannon (gun_bluecrag_cannon) loses its officer line: Scros' only officer is a mace orc (guns_plan
  NO_CREW_OFFICERS keeps it so on a re-stage).
usage: python lookcheck2.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-25/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DC, EDU = os.path.join(SD, "descr_character.txt"), os.path.join(SD, "export_descr_unit.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-25")
CAPTAINS = ("thorns", "amroth")


def fix_dc(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    L = t.split(nl)
    typ, fac, named, where = None, None, {}, {}
    for i, l in enumerate(L):
        m = re.match(r"type\s+(.*?)\s*$", l)
        typ = m.group(1) if m else typ
        m = re.match(r"faction\s+(\S+)", l)
        fac = m.group(1) if m else fac
        m = re.match(r"(battle_model\s+)(\S+)", l)
        if m and fac in CAPTAINS:
            if typ == "named character":
                named[fac] = m.group(2)
            elif typ == "general":
                where[fac] = (i, m.group(1))
    for f, (i, pre) in where.items():
        L[i] = pre + named[f]
    return nl.join(L), {f: named[f] for f in where}


def fix_edu(t):
    return re.sub(r"(?ms)(^type\s+gun_bluecrag_cannon\s*$.*?)^officer[ \t]+me_crag_orc_blunt_upg_dourhands[ \t]*\r?\n",
                  r"\1", t, count=1)


def apply(dry):
    dc, chg = fix_dc(open(DC, encoding="latin-1", newline="").read())
    edu0 = open(EDU, encoding="latin-1", newline="").read()
    edu = fix_edu(edu0)
    print("captains ->", chg, "| bluecrag cannon officer removed:", edu != edu0, "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (DC, EDU):
        bk = os.path.join(BACKUP, os.path.basename(p) + ".before_lookcheck2")
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    open(DC, "w", encoding="latin-1", newline="").write(dc)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
