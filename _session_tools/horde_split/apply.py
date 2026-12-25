"""Horde split CLI (docs/superpowers/plans/2026-12-11-horde-split.md).
usage: python -m horde_split.apply --<area> [--<area> ...] (--dry | --apply | --remove)
areas in apply order: factions units strat cscript mercs newunits cards names kin tags texts traits   (--remove runs them in reverse)
After --apply: attitudes (gen_ai_db_ex.py --apply, apply_attitudes.py --apply), faction_textures, rosters, build_cards (real cards for the new units)."""
import sys, importlib

AFTER_REMOVE = """
Then, so nothing still names the removed factions (old saves need a new campaign):
  attitudes.py: take the ten split factions out of FACTIONS, BEASTS, DEAD and STYLE (lines marked
                "horde split 2026-12-11"; apply_attitudes asserts its list matches descr_strat), then:
  python gen_ai_db_ex.py --apply          AI labels of the removed factions out of descr_campaign_ai_db_ex.xml
  python apply_attitudes.py --apply       faction_standings / relationships of descr_strat without them
  python gen_region_map_colours.py        region map colours of the factions left
  max_factions in descr_ex.txt and the faction colours stay as they are (harmless)."""

ORDER = ["factions", "units", "strat", "cscript", "mercs", "newunits", "cards", "names", "kin", "tags", "texts", "traits"]


def main(argv):
    areas = [a for a in ORDER if f"--{a}" in argv]
    if not areas:
        print(__doc__); return 2
    mods = {a: importlib.import_module(f"horde_split.{a}") for a in areas}
    if "--remove" in argv:
        for a in reversed(areas):
            print(mods[a].remove())
        print(AFTER_REMOVE)
    else:
        dry = "--apply" not in argv
        for a in areas:
            print(mods[a].apply(dry))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
