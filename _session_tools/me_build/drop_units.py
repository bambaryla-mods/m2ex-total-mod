"""Drop units the user rejects (2026-11-25: the Uruks' 'Farrhun Mercenaries' = 'Vampire skeleton spears me').
Removes the EDU block and every recruit_pool / mercenary pool / rebel list line naming it; refuses if a starting army or
script spawn still names it (those need a remap, see remap_refs.py).
usage: python drop_units.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-25/"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-25")
DROP = ["Vampire skeleton spears me"]
FILES = {"edu": os.path.join(SD, "export_descr_unit.txt"), "edb": os.path.join(SD, "export_descr_buildings.txt"),
         "mercs": os.path.join(CAMP, "descr_mercenaries.txt"), "rebels": os.path.join(SD, "descr_rebel_factions.txt")}
GUARD = [os.path.join(CAMP, "descr_strat.txt"), os.path.join(CAMP, "campaign_script.txt")]


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def drop_edu(t, name):
    parts = re.split(r"(\r?\n(?=type\s))", t)
    out, n = [], 0
    for k, p in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*$", p.split("\n")[0])
        if m and m.group(1) == name:
            if out and re.fullmatch(r"\r?\n", out[-1]):
                out.pop()
            n += 1
            continue
        out.append(p)
    return "".join(out), n


def drop_lines(t, name):
    rx = re.compile(r"^\s*(recruit_pool\s+\"%s\"|unit\s+%s\s*(,|$|\s+exp\b))" % (re.escape(name), re.escape(name)))
    keep, n = [], 0
    for l in t.splitlines(True):
        if rx.match(l):
            n += 1
            continue
        keep.append(l)
    return "".join(keep), n


def apply(dry):
    for g in GUARD:
        for u in DROP:
            if re.search(r"(?m)^\s*unit\s+%s(\s|$)" % re.escape(u), rd(g)):
                raise SystemExit(f"{u} is still used in {os.path.basename(g)}: remap first")
    new = {}
    for k, p in FILES.items():
        t = rd(p)
        for u in DROP:
            t, n = (drop_edu(t, u) if k == "edu" else drop_lines(t, u))
            print(f"{k}: {u}: {n} removed", "(dry)" if dry else "")
        new[k] = t
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for k, p in FILES.items():
        bk = os.path.join(BACKUP, os.path.basename(p) + ".before_drop")
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
        open(p, "w", encoding="latin-1", newline="").write(new[k])


if __name__ == "__main__":
    apply("--dry" in sys.argv)
