"""Europa's scripted armies use its new roster (plan Task 9, 2026-11-23).
usage: python europa_refs.py [--dry]     backup: data/_backup_europa_refs_2026-11-23 (first run only)
2026-11-24: transforms the LIVE files (idempotent), so a re-run no longer undoes later tools (retire_renaissance.py
rewrote descr_strat after this). Also rewrites the SOURCE of the garrisons, start_garrison_overrides.json; the .nut is
regenerated from it by gen_start_garrisons.py, which had undone the .nut-only fix.

Only EUROPA contexts change: campaign_script spawn_army blocks with `faction europa`, the `faction europa` section of
descr_strat (starting armies) and the start garrisons of Europa's own settlements. European Guard / Knights Guard stay
(Europa's general bodyguards). Everything else (other factions, the CW's European bodyguard fallback) is untouched."""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.abspath(os.path.join(HERE, ".."))
CAMP = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign")
GARR = os.path.join(SS, "script", "ss63", "start_garrison_data.nut")
OVR = os.path.join(HERE, "start_garrison_overrides.json")
BK = os.path.join(SS, "data", "_backup_europa_refs_2026-11-23")

# the replaced unit (europa_roster pairs) or the nearest Europa unit for the unpaired ones
OLD_TO_NEW = {
    "European Spear Militia": "Europa Levy Spearmen", "European Levy Archers": "Europa Levy Archers",
    "European Crossbowmen": "Europa Town Crossbowmen", "European Mounted Sergeants": "Europa Light Horse",
    "European Sword Militia": "Europa Swordsmen", "European Men-at-Arms": "Europa Men-at-Arms",
    "European Spearmen": "Europa Sergeant Spearmen", "European Halberdiers": "Europa Halberdiers",
    "European Pavise Crossbowmen": "Europa Pavise Crossbowmen", "European Longbowmen": "Europa Bowmen",
    "European Cavalry Retainers": "Europa Mounted Sergeants", "European Mounted Crossbowmen": "Europa Mounted Crossbowmen",
    "European Foot Knights": "Europa Foot Knights", "European Two-Handed Swordsmen": "Europa Two-Handed Swordsmen",
    "European Landsknecht Pikemen": "Europa Veteran Pikemen", "European Feudal Knights": "Europa Knights",
    "European Mailed Knights": "Europa Heavy Knights",
    # unpaired
    "European Pikemen": "Europa Halberdiers", "European Archers": "Europa Levy Archers",
    "European Skirmishers": "Europa Levy Archers", "European Arquebusiers": "Europa Town Crossbowmen",
    "European Late Arquebusiers": "Europa Pavise Crossbowmen", "European Horse Archers": "Europa Mounted Crossbowmen",
    "European Mounted Arquebusiers": "Europa Mounted Crossbowmen", "European Pistoliers": "Europa Mounted Crossbowmen",
    "European Axemen": "Europa Two-Handed Swordsmen", "European Dismounted Knights": "Europa Foot Knights",
}
UNIT_LINE = re.compile(r"(?m)^(\s*unit\s+)(European [^\t\r\n]+?)(\s+exp )")


def _units(text):
    return UNIT_LINE.sub(lambda m: m.group(1) + OLD_TO_NEW.get(m.group(2).strip(), m.group(2)) + m.group(3), text)


def rewrite_script(text):
    return re.sub(r"(?ms)^\s*spawn_army\s*$.*?^\s*end\s*$",
                  lambda m: _units(m.group(0)) if re.search(r"(?m)^\s*faction europa\s*$", m.group(0)) else m.group(0), text)


def rewrite_strat(text):
    return re.sub(r"(?ms)^faction\s+europa\b.*?(?=^faction\s|\Z)", lambda m: _units(m.group(0)), text, count=1)


def europa_settlements(strat):
    """settlement names of the provinces Europa holds at the start (descr_strat region lines -> realm_data settlements)"""
    sec = re.search(r"(?ms)^faction\s+europa\b.*?(?=^faction\s|\Z)", strat).group(0)
    provs = set(re.findall(r"(?m)^\s*region\s+(\S+)", sec))
    rt = open(os.path.join(SS, "script", "ss63", "realm_data.nut"), encoding="utf-8", errors="replace").read()
    s = {m.group(1): m.group(2) for m in re.finditer(r'"([^"]+_Province)" : \{ settlement = "([^"]+)"', rt)}
    return {s[p] for p in provs if p in s}


def rewrite_garrisons(text, towns):
    def row(m):
        if m.group(1) not in towns:
            return m.group(0)
        return re.sub(r'"(European [^"]+)"', lambda q: f'"{OLD_TO_NEW.get(q.group(1), q.group(1))}"', m.group(0))
    return re.sub(r'(?m)^\s*"([^"]+)"\s*:\s*\[[^\]]*\]', row, text)


def main(dry):
    os.makedirs(BK, exist_ok=True)
    files = [os.path.join(CAMP, "campaign_script.txt"), os.path.join(CAMP, "descr_strat.txt"), GARR, OVR]
    for p in files:
        b = os.path.join(BK, os.path.basename(p))
        if not os.path.exists(b):
            shutil.copy2(p, b)
    rd = lambda p: open(p, encoding="latin-1", newline="").read()
    s0, d0, g0, o0 = (rd(p) for p in files)
    towns = europa_settlements(d0)
    new = [rewrite_script(s0), rewrite_strat(d0), rewrite_garrisons(g0, towns), rewrite_garrisons(o0, towns)]
    for p, a, b in zip(files, (s0, d0, g0, o0), new):
        print(f"{os.path.basename(p)}: {sum(1 for x, y in zip(a.splitlines(), b.splitlines()) if x != y)} lines changed")
    print("Europa towns:", sorted(towns))
    if dry:
        print("DRY RUN"); return
    for p, t in zip(files, new):
        open(p, "w", encoding="latin-1", newline="").write(t)
    print("written; backup", BK)


if __name__ == "__main__":
    main("--dry" in sys.argv)
