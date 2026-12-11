"""TESTWUP Phase 3, Task 1: Commonwealth-scale stats for the tw_ units (spec option 1, user 2026-11-27).
- Commonwealth units: atk/chg (stat_pri), arm/dfn (stat_pri_armour) and morale = ep_common.cw_average(role, tier), as the
  regional-nation units get them (protectorate_build.py:157-160); stat_cost = the same-role/tier CW template's.
- Draugr: the undead template's stats scaled to the median score of the undead professional units; its stat_cost.
Only tw_ blocks change. usage: python stats.py [--dry]      backup: data/_backup_tw_phase3_2026-11-27/stats/"""
import os, re, sys, shutil, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
import tw_groups as G
from ep_common import cw_average, edu_stats, scale_to, score
from europa_mercs import _set_nums

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU = os.path.join(SD, "export_descr_unit.txt")
BK = os.path.join(SD, "_backup_tw_phase3_2026-11-27", "stats")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def undead_prof_target():
    import me_stats as ms
    return round(statistics.median(score(u["stats"]) for t, u in ms.ss_units().items()
                                   if "undead" in u["own"] and u["tier"].get("undead") == "prof"))


def wanted(edu):
    """type -> (stats dict, stat_cost line or None)."""
    import protectorate_build as pb
    T, B = pb._templates(edu)
    st = edu_stats(EDU)
    out = {}
    target = None
    for t, (g, role, tier) in G.UNITS.items():
        if g == "draugr":
            tpl = G.DRAUGR_TEMPLATE[t]
            target = target or undead_prof_target()
            s = scale_to(st[tpl], target)
            out[t] = (s, re.search(r"(?m)^stat_cost[^\r\n]*", B[tpl]).group(0))
        else:
            tpl = T[(role, tier)][0]
            out[t] = (cw_average(role, tier), re.search(r"(?m)^stat_cost[^\r\n]*", B[tpl]).group(0))
    return out


# user 2026-11-29: "hunter's mounted skirmishers are freakishly fast" - TESTWUP gives them move_speed_mod 1.6; 1.15 is the
# top of SS6.3's light cavalry (the knightly orders' Hunters' light cavalry copy this block)
SPEED = {"tw_hunters_order_mounted_skirmishers": "1.15"}


def edit(block, s, cost, speed=None):
    if speed:
        block = re.sub(r"(?m)^(move_speed_mod[ \t]+)[\d.]+", lambda m: m.group(1) + speed, block, count=1)
    for key, iv in (("stat_pri", [(0, s["atk"]), (1, s["chg"])]), ("stat_pri_armour", [(0, s["arm"]), (1, s["dfn"])]),
                    ("stat_mental", [(0, s["mor"])])):
        block = re.sub(r"(?m)^%s[ \t]+[^\r\n]*" % key, lambda m: _set_nums(m.group(0), iv), block, count=1)
    return re.sub(r"(?m)^stat_cost[^\r\n]*", lambda _m: cost, block, count=1)


def apply(dry):
    edu = rd(EDU)
    W = wanted(edu)
    n = 0
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    for i, p in enumerate(parts):
        m = re.match(r"type\s+(\S+)", p)
        if m and m.group(1) in W:
            new = edit(p, *W[m.group(1)], speed=SPEED.get(m.group(1)))
            n += new != p
            parts[i] = new
    print(f"stats: {n} tw_ blocks changed", "(dry)" if dry else "")
    if not dry and n:
        os.makedirs(BK, exist_ok=True)
        if not os.path.exists(os.path.join(BK, "export_descr_unit.txt")):
            shutil.copy2(EDU, BK)
        open(EDU, "w", encoding="latin-1", newline="").write("".join(parts))
    return n


if __name__ == "__main__":
    apply("--dry" in sys.argv)
