"""Knightly orders CLI (2026-11-29; docs/superpowers/plans/2026-11-29-knightly-orders.md).
usage (from _session_tools):
  python -m orders_build.apply check                 what is installed / missing
  python -m orders_build.apply <area|all> [--dry]    install (all = models convert units edb script_data, in order)
  python -m orders_build.apply --remove <area|all>   take out only what this tool wrote (reverse order)
NOTE: regional_batch/units.py strips the EDU from ITS marker to the end of the file and export_units.txt from its first
{Rg_ line to the end. Our blocks sit after theirs, so a re-apply of the regional batch units area drops our units and
their text: run `python -m orders_build.apply units` again afterwards (`check` shows it)."""
import os, sys, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from orders_build import models, convert, units, edb, script_data, battles, shields, roster as RS
from orders_build.common import EDU, EDB, UNITS_TXT, MODDB, rd, load_manifest
from modeldb import parse

ORDER = ["models", "shields", "convert", "units", "edb", "script_data", "battles"]   # shields: round 2 (2026-11-29)
AREAS = {"models": models, "shields": shields, "convert": convert, "units": units, "edb": edb, "script_data": script_data, "battles": battles}


def check():
    out = []
    names = {e["name"].lower() for e in parse(rd(MODDB))[2]}
    M = load_manifest()
    for a in ("models", "convert"):
        want = M.get(a, {}).get("names", [])
        miss = [n for n in want if n.lower() not in names]
        out.append(f"{a}: {len(want) - len(miss)}/{len(want)} entries in the modeldb")
    edu = rd(EDU)
    have = set(re.findall(r"(?m)^type\s+(ord_\w+)", edu))
    want = sum(len(RS.pool_slots(o)) for o in RS.ALL)   # orders + the Oathkeeper set minus dropped swordsmen: 107
    out.append(f"units: {len(have)}/{want} EDU types" + ("" if len(have) == want else "  <-- run: python -m orders_build.apply units"))
    t = rd(UNITS_TXT, "utf-16")
    n_txt = len(re.findall(r"(?m)^\{Ord_[a-z]+_[a-z]+\}", t))      # names only (not _descr / _descr_short)
    out.append(f"units text: {n_txt}/{want} names" + ("" if n_txt == want else "  <-- run: python -m orders_build.apply units"))
    out.append(f"edb: chain order_montesa {'present' if 'building order_montesa' in rd(EDB) else 'MISSING'}")
    out.append(f"script_data: {'present' if os.path.exists(script_data.OUT) else 'MISSING'}")
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] == "check":
        print(check()); return 0
    if argv[0] == "--remove":
        areas = ORDER if argv[1] == "all" else [argv[1]]
        for a in reversed([x for x in ORDER if x in areas]):
            print(f"[{a}] {AREAS[a].remove()}")
        return 0
    areas = ORDER if argv[0] == "all" else [argv[0]]
    dry = "--dry" in argv
    for a in [x for x in ORDER if x in areas]:
        print(f"[{a}] {AREAS[a].apply(dry)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
