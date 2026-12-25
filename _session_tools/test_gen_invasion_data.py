"""Tests for gen_invasion_data.py (border invasions rosters, 2026-12-06). usage: python -I test_gen_invasion_data.py"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_invasion_data as G  # noqa: E402

HOSTILE = ["yrch", "uruks", "goblins", "ondonti", "tanarukk", "scros", "adunaim", "noldor", "imperium", "rhun",
           "duergar", "laconum"]
TIERS = ("militia", "prof", "elite")

D = G.build()
EDU = G.edu_units()   # name -> { category, cls, attributes, ownership, missile }


def units_of(fac):
    return [(t, u["n"], u["k"]) for t in TIERS for u in D[fac][t]]


def guns_of(fac):
    return {u["n"] for t in TIERS for u in D[fac][t] if u["g"]}


def unit(fac, n):
    return next(u for t in TIERS for u in D[fac][t] if u["n"] == n)


def test_every_faction_has_units():
    for f in HOSTILE:
        assert f in D, f"{f} missing"
        us = units_of(f)
        assert us, f"{f}: no units"
        assert any(k == "inf" for t, n, k in us if t in ("prof", "elite")), f"{f}: no prof/elite infantry for the general"


def test_units_are_valid():
    for f in HOSTILE:
        for t, n, k in units_of(f):
            e = EDU.get(n)
            assert e is not None, f"{f}: {n} not in EDU"
            assert f in e["ownership"], f"{f}: {n} not owned"
            assert e["category"] in ("infantry", "cavalry"), f"{f}: {n} is {e['category']}"
            assert "general_unit" not in e["attributes"], f"{f}: {n} is a general unit"
            assert "Mercs" not in n, f"{f}: {n} is a merc"
            assert k in ("inf", "missile", "cav"), f"{f}: {n} kind {k}"


def test_uruk_samples():
    tier = {n: t for t, n, k in units_of("uruks")}
    kind = {n: k for t, n, k in units_of("uruks")}
    assert tier.get("Orc Band") == "militia", tier.get("Orc Band")
    assert kind.get("Mordor Archers") == "missile", kind.get("Mordor Archers")
    assert tier.get("Dismounted Numenorians") == "elite", tier.get("Dismounted Numenorians")


def test_tiers_follow_stats():
    # the level view put these in militia (2026-12-06); stats must not
    tier = {n: t for t, n, k in units_of("imperium")}
    # (Imperium's "Knights of Origo" copy was the example until it was deleted in comment batch 5, 2026-12-08)
    assert tier.get("Imperial Knights") in ("prof", "elite"), tier.get("Imperial Knights")
    for f in HOSTILE:
        us = units_of(f)
        if len(us) >= 6:
            assert any(t == "elite" for t, n, k in us), f"{f}: {len(us)} units but no elite"
            assert any(t == "militia" for t, n, k in us), f"{f}: {len(us)} units but no militia"


def test_only_recruitable_units():
    # review #2: a recruit_pool line with max < 1 never yields a unit (e.g. uruks "Grail knights me" 0 0.000001 0.1)
    names = {n for t, n, k in units_of("uruks")}
    assert "Grail knights me" not in names, "dead pool unit in uruks roster"
    assert "Reiksguard Knights" not in {n for t, n, k in units_of("imperium")}, "dead pool unit in imperium roster"
    live = G.roster_units()
    for f in HOSTILE:
        for t, n, k in units_of(f):
            assert n in live[f], f"{f}: {n} has no live recruit line"


def test_gun_units_tagged():
    # "gunpowder units should wait" (user 2026-12-06): the roster marks them so the picker can hold them back
    assert {"gun_isengard_arq", "Yrch Riflemen"} <= guns_of("yrch"), guns_of("yrch")
    assert "Uruk Arquebusiers" in guns_of("uruks")
    assert "Imperial Pistoliers" in guns_of("imperium")   # a pistol is gunpowder too
    assert "Orc Band" not in guns_of("uruks")
    assert "Mordor Archers" not in guns_of("uruks")
    for f in HOSTILE:
        for t, n, k in units_of(f):
            if "gunpowder_unit" in EDU[n]["attributes"]:
                assert n in guns_of(f), f"{f}: {n} has gunpowder_unit but no gun tag"


def test_no_artillery():
    # spec: artillery is too slow for hunters; the Dourhand Grenadiers are infantry-category artillery
    assert "me_dourhand_elite_grenadiers" not in {n for t, n, k in units_of("duergar")}
    for f in HOSTILE:
        for t, n, k in units_of(f):
            assert "artillery" not in EDU[n]["attributes"], f"{f}: {n} is artillery"


def test_unit_stages():
    # user 2026-12-06: invasion units wait for the escalation stage that unlocks them in the faction's own recruitment
    u = unit("yrch", "Uruk-Hai Archers")
    assert (u["e"], u["d"]) == ("ESC_WATCHFIRES", 40), u
    assert unit("yrch", "Snaga Skirmishers")["e"] is None   # an ungated line
    u = unit("scros", "me_blue_crag_orc_javs")              # lines at ESC_LEVIES (130) and ESC_MORDOR (85): the earlier
    assert (u["e"], u["d"]) == ("ESC_MORDOR", 85), u
    assert G.stage_dates()["ESC_STANDING"] == 315


def test_every_other_faction_is_covered():
    # provoke.nut (2026-12-25) raises a host for any neighbour
    sm = re.findall(r"(?m)^faction\s+(\w+)", open(G.SM, encoding="latin-1").read())
    for f in set(sm) - {"commonwealth", "papal_states", "slave"} - set(G.DEAD):
        assert units_of(f), f"{f}: no units"
    others, G.OTHERS = G.OTHERS, []   # the invaders' lists must not depend on the others
    try:
        alone = G.build()
    finally:
        G.OTHERS = others
    assert {f: D[f] for f in HOSTILE} == alone and list(D)[:12] == HOSTILE


def test_render():
    s = G.render(D)
    assert s.count("{") == s.count("}"), "unbalanced braces"
    assert s.count("[") == s.count("]"), "unbalanced brackets"
    for n in re.findall(r'n = "([^"]+)"', s):
        assert n in EDU, f"render names unknown unit {n}"
    assert "GENERATED by _session_tools/gen_invasion_data.py" in s
    assert '{ n = "gun_isengard_arq", k = "missile", g = true }' in s, "gun tag not rendered"
    assert '{ n = "Uruk-Hai Archers", k = "missile", e = "ESC_WATCHFIRES", d = 40 }' in s, "stage not rendered"
    assert '{ n = "Snaga Skirmishers", k = "missile" }' in s, "ungated unit rendered with a tag"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("pass", name)
    print("OK")
