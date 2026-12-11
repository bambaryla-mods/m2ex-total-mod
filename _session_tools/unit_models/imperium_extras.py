"""Imperium follow-ups (2026-11-18, user):
  - "doublehanders ... the other two can be used as upgrades to middenland": Middenland Swordsmen keep their own model
    before the upgrade; armour upgrades 1-3 = the Ulric two-handers built by mixed_single.py (imp_doublehanders0/1)
  - "drop the archers entirely": Imperial Archers can no longer be recruited (its 4 EDB recruit lines removed) and the
    campaign script's Imperium armies spawn Imperial Crossbowmen instead; the EDU entry stays (nothing names it any more)
usage: python imperium_extras.py <SS6.3 mod dir>      Backup: data/_backup_imperium_extras_2026-11-18/"""
import sys, os, re, shutil

SS = sys.argv[1]
D = os.path.join(SS, "data")
EDU = os.path.join(D, "export_descr_unit.txt")
EDB = os.path.join(D, "export_descr_buildings.txt")
CS = os.path.join(D, "world", "maps", "campaign", "imperial_campaign", "campaign_script.txt")
BK = os.path.join(D, "_backup_imperium_extras_2026-11-18")
os.makedirs(BK, exist_ok=True)
for f in (EDU, EDB, CS):
    if not os.path.exists(os.path.join(BK, os.path.basename(f))):
        shutil.copy2(f, BK)
rd = lambda p: open(p, encoding="latin-1", newline="").read()
wr = lambda p, s: open(p, "w", encoding="latin-1", newline="").write(s)

# Middenland Swordsmen: own model, then the Ulric two-handers
edu = rd(EDU)
parts = re.split(r"(?m)^(?=type\s)", edu)
for k, b in enumerate(parts):
    m = re.match(r"type\s+([^\r\n]+?)\s*$", b, re.M)
    if m and m.group(1) == "Middenland Swordsmen":
        own = re.search(r"(?m)^soldier\s+([^,\s]+)", b).group(1)
        b, n = re.subn(r"(?m)^armour_ug_models[^\r\n]*", f"armour_ug_models {own}, imp_doublehanders0, imp_doublehanders1, imp_doublehanders1", b, count=1)
        assert n == 1
        parts[k] = b
        print("Middenland Swordsmen:", re.search(r"(?m)^armour_ug_models[^\r\n]*", b).group(0))
wr(EDU, "".join(parts))

# dropped units: no recruitment; scripted spawns, starting armies and start garrisons get a replacement
# (2026-11-18: "drop the archers entirely"; later "drop imperial halberdiers, drop doublehanders, keep rest as is")
DROP = {"Imperial Archers": "Imperial Crossbowmen", "Imperial Halberdiers": "Imperial State Halberdiers",
        "Imperial Doublehanders": "Imperial Greatswords"}
STRAT = os.path.join(D, "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
GARR = os.path.join(SS, "script", "ss63", "start_garrison_data.nut")
for f in (STRAT, GARR):
    if not os.path.exists(os.path.join(BK, os.path.basename(f))):
        shutil.copy2(f, BK)
edb, cs, strat, garr = rd(EDB), rd(CS), rd(STRAT), open(GARR, encoding="utf-8", newline="").read()
for gone, repl in DROP.items():
    edb, n = re.subn(r'(?m)^[ \t]*recruit_pool\s+"%s"[^\r\n]*\r?\n' % re.escape(gone), "", edb)
    cs, n2 = re.subn(r"(?m)^(\s*unit\s+)%s(\s)" % re.escape(gone), lambda x: x.group(1) + repl + x.group(2), cs)
    strat, n3 = re.subn(r"(?m)^(\s*unit\s+)%s(\s)" % re.escape(gone), lambda x: x.group(1) + repl + x.group(2), strat)
    garr, n4 = re.subn(r'"%s"' % re.escape(gone), '"%s"' % repl, garr)
    print(f"{gone} -> {repl}: EDB -{n} recruit lines, campaign_script {n2}, descr_strat {n3}, start garrisons {n4}")
wr(EDB, edb); wr(CS, cs); wr(STRAT, strat)
open(GARR, "w", encoding="utf-8", newline="").write(garr)
print("re-run ../gen_renaissance_data.py now (EDB recruit lines removed)")
