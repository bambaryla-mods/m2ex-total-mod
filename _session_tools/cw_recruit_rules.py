"""Commonwealth recruitment rules (2026-11-22, spec docs/features/2026-11-21-cw-power-pass.md Revision 2).
Rewrites every Commonwealth recruit_pool line of the four nation schools and of the volunteers in
data/export_descr_buildings.txt from the tier table (_session_tools/cw_tiers.py):

  school line (hidden_resource school_<polonus|britonus|romanus|burgher>) of a TIERS unit:
     - the school token is set to the unit's school in the table (Noble Pikemen + Scottish Crossbowmen -> britonus)
     - old gates removed (region_full, region_cap, region_noncap, cw_mil), the tier's gates appended (cw_tiers.GATES)
     - pool numbers = cw_tiers.POOLS[tier]; the experience column is kept
  volunteer line (factions { commonwealth, }, unit in VOLUNTEERS): + hidden_resource cw_noschool, POOLS["volunteer"]
  lines without a school token (tiny ESC_* wall pools etc.) and native lines are left alone.
Also declares cw_tiers.NEW_RESOURCES on the hidden_resources line.

Replaces school_elite_lock.py (RETIRED 2026-11-22: re-running it would lock everything outside its old early set).
Idempotent. usage: python cw_recruit_rules.py [--apply]     (dry run prints counts only)
Afterwards run: rebuild_boon_data.py, gen_recruit_filter.py, gen_renaissance_data.py, gen_volunteer_data.py
"""
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cw_tiers import TIERS, VOLUNTEERS, POOLS, GATES, VOLUNTEER_GATE, NEW_RESOURCES

SS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDB = os.path.join(SS, "data", "export_descr_buildings.txt")
LINE = re.compile(r'^(\s*recruit_pool\s+"([^"]+)"\s+)([\d.]+)(\s+)([\d.]+)(\s+)([\d.]+)(\s+)([\d.]+)(\s+requires\s+)(.*?)(\s*)$')
OLD_GATES = ("region_full", "region_cap", "region_noncap", "cw_mil", VOLUNTEER_GATE)


def fmt(x):
    return str(int(x)) if float(x).is_integer() else str(x)


def rewrite(text):
    stats = collections.Counter()
    out = []
    for ln in text.split("\n"):
        cr = "\r" if ln.endswith("\r") else ""
        body = ln[:-1] if cr else ln
        m = LINE.match(body)
        if not m or "commonwealth" not in m.group(11):
            out.append(ln); continue
        unit, req = m.group(2), m.group(11)
        for g in OLD_GATES:
            req = re.sub(r"\s+and\s+hidden_resource\s+" + g + r"\b", "", req)
        sch = re.search(r"hidden_resource\s+school_(polonus|britonus|romanus|burgher)\b", req)
        if unit in TIERS and sch:
            school, _role, tier = TIERS[unit]
            req = req[:sch.start(1)] + school + req[sch.end(1):]
            req += "".join(f" and hidden_resource {g}" for g in GATES[tier])
            pool = POOLS[tier]; stats[tier] += 1
            if sch.group(1) != school:
                stats["school moved"] += 1
        elif unit in VOLUNTEERS and "school_" not in req and float(m.group(7)) >= 1:   # not the tiny ESC_* wall pools
            req += f" and hidden_resource {VOLUNTEER_GATE}"
            pool = POOLS["volunteer"]; stats["volunteer"] += 1
        else:
            out.append(ln); continue
        out.append(f"{m.group(1)}{fmt(pool[0])}{m.group(4)}{fmt(pool[1])}{m.group(6)}{fmt(pool[2])}{m.group(8)}"
                   f"{m.group(9)}{m.group(10)}{req}{m.group(12)}{cr}")
    text = "\n".join(out)
    hr = re.search(r"(?m)^hidden_resources[^\r\n]*", text)
    have = hr.group(0).split()
    add = [r for r in NEW_RESOURCES if r not in have]
    if add:
        text = text[:hr.end()] + " " + " ".join(add) + text[hr.end():]
    stats["resources added"] = len(add)
    return text, stats


if __name__ == "__main__":
    src = open(EDB, encoding="latin-1", newline="").read()
    new, st = rewrite(src)
    again, _ = rewrite(new)
    assert again == new, "not idempotent"
    print(dict(st))
    missing = sorted(u for u in TIERS if f'"{u}"' not in new)
    print("tier units with no recruit line:", missing)
    if "--apply" in sys.argv:
        open(EDB, "w", encoding="latin-1", newline="").write(new)
        print("applied")
