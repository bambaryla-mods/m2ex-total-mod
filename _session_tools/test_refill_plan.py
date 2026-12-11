"""Tests for refill_plan.py / me_sides.py (rebel land refill, 2026-12-03). usage: python -I test_refill_plan.py"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "map"))
MOD = os.path.dirname(HERE)

import json  # noqa: E402
import refill_plan  # noqa: E402
import me_sides  # noqa: E402

# the plan is defined against the PRE-refill owners: once applied, descr_strat has no such rebels left. They are frozen
# in a fixture (settlement -> owner, read 2026-12-04 from _backup_rebel_refill_2026-12-03/descr_strat.txt), so the
# tests do not depend on a backup folder that may be cleaned away
FIXTURE = os.path.join(HERE, "fixtures", "refill_pre_owners.json")
PRE_OWNERS = json.load(open(FIXTURE, encoding="utf-8"))
refill_plan.owners = lambda: dict(PRE_OWNERS)
PLAN = refill_plan.plan()
OWN = refill_plan.owners()


def arrival_homes():
    t = open(os.path.join(MOD, "script", "ss63", "arrivals_data.nut"), encoding="utf-8").read()
    return {h for arr in re.findall(r"homes = \[([^\]]*)\]", t) for h in re.findall(r'"([^"]+)"', arr)}


def test_gondor():
    assert PLAN["Lossarnach"] == "adunaim", PLAN.get("Lossarnach")
    assert PLAN["Anduin_Straits"] == "adunaim", PLAN.get("Anduin_Straits")   # rule says rebel; Gondor wins


def test_east_undead():
    assert PLAN["Nurunk"] == "undead", PLAN.get("Nurunk")       # Rhovanion, forest 0.95


def test_west_forest():
    assert PLAN["Tharbad"] == "forest", PLAN.get("Tharbad")     # Cardolan


def test_nonfitting_stays():
    assert "Pukel_Gap" not in PLAN                              # forest 0.12


def test_arrival_homes_untouched():
    homes = arrival_homes()
    assert homes, "no arrival homes parsed"
    assert not homes & set(PLAN), sorted(homes & set(PLAN))
    assert "Deep_Far_Harad" not in PLAN


def test_only_rebels_move():
    bad = [s for s in PLAN if OWN.get(s) != "slave"]
    assert not bad, bad[:10]
    assert "Bree" not in PLAN


def test_every_me_realm_has_a_side():
    # every Middle-earth realm, rebel land or not: castle zones read the side of every province
    from me_garrisons import PEOPLE
    known = me_sides.GONDOR | me_sides.WEST | me_sides.EAST | me_sides.HELD | me_sides.KEEP
    missing = sorted(r for r in PEOPLE if r not in known)
    assert not missing, missing


def test_castle_zone_raises_for_unsided_realm():
    t = refill_plan.terrain()
    me_sides.HELD.discard("Khand")
    try:
        me_sides.zone_for(t["Khand"])
        raise AssertionError("zone_for accepted a Middle-earth realm with no side")
    except ValueError as e:
        assert "Khand" in str(e), e
    finally:
        me_sides.HELD.add("Khand")


def test_fixture_matches_the_backup_while_it_exists():
    pre = os.path.join(MOD, "_backup_rebel_refill_2026-12-03", "descr_strat.txt")
    if not os.path.exists(pre):
        return
    import importlib
    fresh = importlib.reload(refill_plan)
    fresh.STRAT = pre
    try:
        assert fresh.owners() == PRE_OWNERS
    finally:
        fresh.owners = lambda: dict(PRE_OWNERS)


def test_missing_side_raises():
    saved = set(me_sides.WEST)
    me_sides.WEST.discard("Cardolan")
    try:
        refill_plan.plan()
        raise AssertionError("plan() accepted a Middle-earth realm with no side")
    except ValueError as e:
        assert "Cardolan" in str(e), e
    finally:
        me_sides.WEST.clear()
        me_sides.WEST.update(saved)


def test_castle_zone_follows_anduin():
    import gen_castle_data
    t = refill_plan.terrain()
    assert gen_castle_data.zone_of(t["Nurunk"]) == "undead", gen_castle_data.zone_of(t["Nurunk"])   # east forest
    assert gen_castle_data.zone_of(t["Tharbad"]) == "forest"                                         # west forest


def test_counts():
    after = dict(OWN)
    after.update(PLAN)
    assert sum(1 for o in after.values() if o == "adunaim") == 21, sum(1 for o in after.values() if o == "adunaim")


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("PASS", name)
        except Exception as e:
            failed += 1
            print("FAIL", name, type(e).__name__, e)
    print(f"{failed} failed")
    sys.exit(1 if failed else 0)
