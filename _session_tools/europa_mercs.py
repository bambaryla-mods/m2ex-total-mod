"""European units -> mercenaries (plan Task 6, 2026-11-23; spec docs/features/2026-11-23-europa-protectorates-design.md A2).
usage: python europa_mercs.py [--dry]      backup: data/_backup_europa_mercs_2026-11-23

- KEPT (26): Europa ownership + every Europa recruit line removed, attack/charge/armour/defence/morale x0.9
  (ep_common.merc_cut), display name "Mercenary <name>". Their merc windows are applied by Task 7 (gen_merc_pools).
- DROPPED: Pistoliers - no Europa recruitment, no merc entry; the EDU block stays (harmless, CW bodyguard trees).
- GUARDS: European Guard / Knights Guard are Europa's GENERAL BODYGUARDS (ownership europa only, no recruit lines).
  The user's "drop" meant "not a mercenary", so they are left untouched.
Idempotent: the stat cut applies only while 'europa' is still in a unit's ownership."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep_common import merc_cut

SD = os.path.join(HERE, "..", "data")
BK = os.path.join(SD, "_backup_europa_mercs_2026-11-23")
# EDU type -> escalation window (on, off): ladder indexes 1..5 (ep_common.ESC), None = from the start / forever
KEPT = {
    "European Mailed Knights": (None, 1), "European Cavalry Retainers": (1, 3), "European Feudal Knights": (2, 4),
    "European Mounted Sergeants": (None, None),
    "European Mounted Arquebusiers": (4, None), "European Mounted Crossbowmen": (3, 5), "European Horse Archers": (1, 4),
    "European Foot Knights": (1, 3), "European Two-Handed Swordsmen": (2, 5), "European Dismounted Knights": (1, 3),
    "European Axemen": (None, 2),
    "European Landsknecht Pikemen": (4, None), "European Pikemen": (1, 3),
    "European Halberdiers": (None, None), "European Men-at-Arms": (None, None), "European Sword Militia": (None, 2),
    "European Spearmen": (None, None), "European Spear Militia": (None, 2),
    "European Skirmishers": (None, 2), "European Late Arquebusiers": (5, None), "European Longbowmen": (1, 4),
    "European Arquebusiers": (3, 5), "European Pavise Crossbowmen": (3, 5), "European Archers": (None, 3),
    "European Crossbowmen": (None, None), "European Levy Archers": (None, 2),
}
DROPPED = ["European Pistoliers"]
GUARDS = ["European Guard", "European Knights Guard"]


def _set_nums(line, idx_vals):
    key, _, rest = line.partition(" ")
    parts = rest.split(",")
    for i, v in idx_vals:
        lead = re.match(r"\s*", parts[i]).group(0)
        parts[i] = f"{lead}{v}"
    return key + " " + ",".join(parts)


def _block_fix(b):
    own_m = re.search(r"(?m)^(ownership\s+)([^;\r\n]*)", b)
    owners = [x.strip() for x in own_m.group(2).split(",")]
    if "europa" not in owners:
        return b                                          # already done
    ty = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0]).group(1)
    b = b[:own_m.start(2)] + ", ".join(o for o in owners if o != "europa") + b[own_m.end(2):]
    if ty in KEPT:
        g = lambda k: [x.strip() for x in re.search(r"(?m)^%s\s+([^;\r\n]*)" % k, b).group(1).split(",")]
        p, a, m = g("stat_pri"), g("stat_pri_armour"), g("stat_mental")
        new = merc_cut({"atk": int(p[0]), "chg": int(p[1]), "arm": int(a[0]), "dfn": int(a[1]), "mor": int(m[0])})
        for key, iv in (("stat_pri", [(0, new["atk"]), (1, new["chg"])]), ("stat_pri_armour", [(0, new["arm"]), (1, new["dfn"])]),
                        ("stat_mental", [(0, new["mor"])])):
            b = re.sub(r"(?m)^%s\s+[^\r\n]*" % key, lambda mm: _set_nums(mm.group(0), iv), b, count=1)
    return b


def transform(edu, edb, txt):
    """-> (edu, edb, txt) with the Task 6 changes; pure."""
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    for i, b in enumerate(parts):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if m and (m.group(1) in KEPT or m.group(1) in DROPPED):
            parts[i] = _block_fix(b)
    edu2 = "".join(parts)
    names = "|".join(re.escape(t) for t in list(KEPT) + DROPPED)
    edb2 = re.sub(r'(?m)^[ \t]*recruit_pool\s+"(?:%s)"[^\r\n]*factions \{ europa, \}[^\r\n]*\r?\n' % names, "", edb)
    for t in KEPT:
        dic = t.replace(" ", "_").replace("-", "_")
        txt = re.sub(r"(\{%s\})European " % re.escape(dic), r"\1Mercenary ", txt)
    return edu2, edb2, txt


def main(dry):
    files = {"edu": os.path.join(SD, "export_descr_unit.txt"), "edb": os.path.join(SD, "export_descr_buildings.txt"),
             "txt": os.path.join(SD, "text", "export_units.txt")}
    enc = {"edu": "latin-1", "edb": "latin-1", "txt": "utf-16"}
    cur = {k: open(p, encoding=enc[k], newline="").read() for k, p in files.items()}
    new = dict(zip(("edu", "edb", "txt"), transform(cur["edu"], cur["edb"], cur["txt"])))
    for k in files:
        print(f"{k}: {'changed' if new[k] != cur[k] else 'unchanged'}")
    print("recruit lines removed:", cur["edb"].count("recruit_pool") - new["edb"].count("recruit_pool"))
    if dry:
        print("DRY RUN"); return
    os.makedirs(BK, exist_ok=True)
    for k, p in files.items():
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
        open(p, "w", encoding=enc[k], newline="").write(new[k])
    print("written; backup", BK)


if __name__ == "__main__":
    main("--dry" in sys.argv)
