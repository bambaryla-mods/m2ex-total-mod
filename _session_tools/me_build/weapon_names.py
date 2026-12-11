"""Display names that match the weapon a re-modelled unit now carries and animates (user, 2026-11-24: 'those swordsmen
still have spears so either give them swords or rename them'). After build_models' soldier swaps these four carry the
DaC look's weapon: spears (3) and axes (Galadhrim Axemen look). Display names only; types and descriptions stay.
usage: python weapon_names.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, TXT = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "text", "export_units.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
NAMES = {"Dismounted Eored Lancers": "Eorling Spearmen",          # was Eorling Swordsmen (Golden Hall Spearmen look)
         "Dorwinion Armsmen": "Thornland Spearmasters",           # was Thornland Swordmasters (Avari Spearmen look)
         "Longbeard Swordsmen": "Longbeard Spearmen",             # Ered Luin Militia Spearmen look
         "Silvan Heavy Swordsmen": "Galadhrim Axemen"}            # was Galadhrim Swords (Galadhrim Axemen look)


def apply(dry):
    edu = open(EDU, encoding="latin-1").read()
    t = open(TXT, encoding="utf-16", newline="").read()
    n = 0
    for typ, name in NAMES.items():
        b = re.search(r"(?ms)^type\s+" + re.escape(typ) + r"\s*$.*?(?=^type\s|\Z)", edu).group(0)
        dic = re.search(r"(?m)^dictionary[ \t]+([^;\s]+)", b).group(1)
        t, k = re.subn(r"(?m)^(\{" + re.escape(dic) + r"\})[^\r\n]*", lambda m: m.group(1) + name, t, count=1)
        n += k
    print(f"renamed {n} of {len(NAMES)}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "export_units.before_weapon_names.txt")
    if not os.path.exists(dst):
        shutil.copy2(TXT, dst)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")


if __name__ == "__main__":
    apply("--dry" in sys.argv)
