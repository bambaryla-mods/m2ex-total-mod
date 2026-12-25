"""Tests for gen_start_pool.py (start randomizer pool, 2026-12-03). usage: python -I test_gen_start_pool.py"""
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_start_pool as G  # noqa: E402

POOL = G.build()
OWN = G.owners()
XY = G.settlement_tiles()          # settlement -> (x, y) engine coords, read from map_regions.tga black pixels


def dist(a, b):
    return math.hypot(XY[a][0] - XY[b][0], XY[a][1] - XY[b][1])


def region_setts(r):
    return [G.PROV2SETT[p] for p in r["provinces"]]


def test_pool_not_empty():
    assert len(POOL["regions"]) >= 40, len(POOL["regions"])


def test_rules():
    busy = [s for s, o in OWN.items() if o not in G.EMPTY and o != "commonwealth"]
    homes = G.arrival_homes()
    for r in POOL["regions"]:
        ss = region_setts(r)
        assert len(ss) >= 2, r["name"]
        assert all(OWN[s] in G.EMPTY for s in ss), (r["name"], [OWN[s] for s in ss])
        assert min(dist(s, b) for s in ss for b in busy) >= G.CUT, r["name"]
        assert min(dist(s, h) for s in ss for h in homes) >= G.CUT, r["name"]
        assert min(dist(s, "Thorn") for s in ss) >= G.CUT, r["name"]


def test_named_exclusions():
    names = {r["name"] for r in POOL["regions"]}
    assert "Prussia" not in names
    # Galadhrim (Jerusalem) and Rhudaur (Kenora since the faction moves of 2026-12-18, Hamar before)
    for r in POOL["regions"]:
        for s in region_setts(r):
            assert dist(s, "Jerusalem") >= G.CUT and dist(s, "Kenora") >= G.CUT, (r["name"], s)


def test_missing_part_raises():
    name = POOL["regions"][0]["name"]
    part = G.part_of(name)
    G.PARTS[part].discard(name)
    try:
        G.build()
        raise AssertionError("build() accepted a candidate with no part")
    except ValueError as e:
        assert name in str(e), e
    finally:
        G.PARTS[part].add(name)


def test_capital_is_bigger():
    pop = G.populations()
    for r in POOL["regions"]:
        a, b = r["home"]
        assert a["settlement"] == r["capital"], r["name"]
        assert pop[a["settlement"]] >= pop[b["settlement"]], (r["name"], a, b)


def strat_character_tiles(royal_only):
    """(x, y) of descr_strat character lines (a character on a town's tile sits inside it); royal_only: leaders/heirs."""
    import re
    t = open(os.path.join(G.SS, "..", "..", "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"),
             encoding="utf-8", errors="replace").read()
    out = set()
    for line, x, y in re.findall(r"(?m)^(character\s[^\n]*?)x\s+(\d+),\s*y\s+(\d+)", t):
        if not royal_only or re.search(r",\s*(leader|heir)\s*,", line):
            out.add((int(x), int(y)))
    return out


def lua_to_re(pat):
    """A Lua pattern (the subset start_panel.lua uses) as a Python regex."""
    import re
    out, i = [], 0
    while i < len(pat):
        c = pat[i]
        if c == "%" and i + 1 < len(pat):
            n = pat[i + 1]
            out.append({"s": r"\s", "d": r"\d", "a": "[A-Za-z]", "w": r"\w"}.get(n, re.escape(n)))
            i += 2
            continue
        out.append("\\" + c if c in "{}" else c)
        i += 1
    return "".join(out)


def test_lua_panel_reads_the_pool_in_order():
    # the panel's 1-based indices are only right if its patterns see every region, in file order
    import re
    lua = open(os.path.join(G.MOD, "youneuoy_data", "plugins", "lua", "start_panel.lua"), encoding="utf-8").read()
    region_pat = re.search(r"text:gmatch\('(.*?)'\)", lua).group(1)
    parts_pat = re.search(r'text:match\("(.*?)"\)', lua).group(1).replace("\\n", "\n")
    text = open(G.OUT, encoding="utf-8").read()
    ids = [m[0] for m in re.findall(lua_to_re(region_pat), text)]
    assert ids == [r["id"] for r in POOL["regions"]], (len(ids), len(POOL["regions"]))
    parts = re.findall(r'"([^"]+)"', re.search(lua_to_re(parts_pat), text).group(1))
    assert parts == POOL["parts"], parts


def test_names_have_no_quote_or_backslash():
    for r in POOL["regions"]:
        for k in ("id", "name", "part", "land"):
            assert '"' not in r[k] and "\\" not in r[k], (k, r[k])


def test_home_towns_hold_no_leader_or_heir():
    # start_move clears a home town's descr_strat lord with his garrison, but never a faction's leader or heir
    occ = strat_character_tiles(True)
    bad = [(r["name"], h["settlement"]) for r in POOL["regions"] for h in r["home"] if (h["x"], h["y"]) in occ]
    assert not bad, bad


def test_towns_with_a_lord_stay_in_the_pool():
    # Skye (Argyll) holds a rebel general: the move clears him, so Argyll is a start; Cairo holds the undead LEADER, so
    # Egypt starts from its two other biggest towns
    ids = {r["id"]: r for r in POOL["regions"]}
    assert "Argyll" in ids and {h["settlement"] for h in ids["Argyll"]["home"]} == {"Argyll", "Skye"}, ids.get("Argyll")
    assert "Cairo" in ids and "Cairo" not in {h["settlement"] for h in ids["Cairo"]["home"]}, ids.get("Cairo")
    occ = strat_character_tiles(False)
    assert any((h["x"], h["y"]) in occ for r in POOL["regions"] for h in r["home"])


def test_tiles_land_in_region():
    for r in POOL["regions"]:
        for h in r["home"]:
            assert h["tiles"], (r["name"], h["settlement"], "no free tile")
            for x, y in h["tiles"]:
                assert G.tile_ok(x, y, h["prov"]), (r["name"], h["settlement"], x, y)
                assert max(abs(x - h["x"]), abs(y - h["y"])) <= 4


def test_land_labels():
    for r in POOL["regions"]:
        holders = {OWN[s] for s in region_setts(r)}
        if holders == {"slave"}:
            assert r["land"] == "rebel", r
        elif holders == {"forest"}:
            assert r["land"] == "beastmen", r
        elif holders == {"undead"}:
            assert r["land"] == "undead", r


def test_thorn_rebels():
    u = POOL["thorn"]["rebels"]
    assert len(u) == 2, u


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted((k, v) for k, v in globals().items() if k.startswith("test_")):
        try:
            fn()
            print("PASS", name)
        except Exception as e:
            failed += 1
            print("FAIL", name, type(e).__name__, str(e)[:300])
    print(f"{failed} failed")
    sys.exit(1 if failed else 0)
