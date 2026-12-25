"""Task 7 (docs/superpowers/plans/2026-12-07-tier-rebalance.md): recruit gates and pools, on a small made-up EDB."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import edb as X

GONDOR, CW = "factions { gondor, }", "factions { commonwealth, }"


def pool(unit, nums, cond):
    return '        recruit_pool "%s"  %s  requires %s' % (unit, nums, cond)


TINY_LINE = pool("Tiny Unit", "0   0.000001   0.1  0", GONDOR + " and event_counter ESC_MORDOR 1")
UNKNOWN_UNIT_LINE = pool("Ghost Unit", "1   0.2   3  0", GONDOR + " and region_religion eneidain 80")
SIEGE_LINE = pool("Skipped Unit", "1   0.1   1  0", GONDOR)
REFUGEE_LINE = pool("Elf Refugee", "0   0.1   1  0", CW + " and hidden_resource school_britonus and event_counter REFUGEE_ELF 1")
OUTPOST_LINE = pool("Outpost Man", "1   0.17   1  0", CW + " and hidden_resource school_polonus")     # one man every few years, any tier
SCHOOL = CW + " and region_religion polish 20 and hidden_resource school_polonus and hidden_resource cw_mil"


def chain(name, kind, levels):
    out = ["building " + name, "{", "  levels " + " ".join(l for l, _x in levels), "  {"]
    for level, lines in levels:
        out += ["    %s %s requires factions { all, }" % (level, kind), "    {", "      capability", "      {"] + lines
        out += ["        wall_level 1", "      }", "      material wooden", "      upgrades", "      {", "      }", "    }"]
    return out + ["  }", "  plugins", "  {", "  }", "}", ""]


FIX = "\n".join(
    chain("barracks", "city", [
        ("town_watch", [pool("Shared Unit", "1   0.2   3  0", "factions { gondor, arnor, }")]),
        ("town_guard", [pool("Gondor Promoted", "2   0.5   4  0", GONDOR + " and region_religion eneidain 20"),
                        pool("Polish Royals", "2   0.5   4  0", SCHOOL),
                        TINY_LINE,
                        pool("Orc Mob", "1   0.1   2  0", "factions { yrch, } and region_religion orcish 20")]),
        ("city_watch", [pool("Gondor Promoted", "2   0.55   5  0", GONDOR + " and region_religion eneidain 20 and event_counter ESC_LEVIES 1"),
                        pool("Polish Royals", "2   0.5   4  1", SCHOOL),
                        UNKNOWN_UNIT_LINE,
                        pool("Gondor Guns", "1   0.1   2  0", GONDOR + " and region_religion eneidain 20"),
                        pool("Orc Chief", "1   0.1   1  0", "factions { yrch, } and region_religion orcish 50")]),
        ("army_barracks", [pool("Gondor Promoted", "2   0.6   6  0", GONDOR + " and region_religion eneidain 20"),
                           pool("Gondor Guns", "1   0.1   2  0", GONDOR + " and region_religion eneidain 35"),
                           pool("Low Mover", "1   0.1   2  0", GONDOR + " and region_religion eneidain 65"),
                           REFUGEE_LINE]),
        ("royal_armoury", [pool("Gondor Promoted", "2   0.6   6  0", GONDOR + " and region_religion eneidain 20"),
                           pool("Low Mover", "1   0.1   2  0", GONDOR + " and region_religion eneidain 65")]),
    ])
    + chain("castle_keep", "castle", [
        (lvl, [pool("Keep Regional", "2   0.5   4  0", CW + " and hidden_resource prot_france and hidden_resource region_full"),
               pool("Gondor Promoted", "1   0.25   2  0", GONDOR)])
        for lvl in ("keep_motte", "keep_wooden", "keep_castle", "keep_fortress", "keep_citadel")])
    + chain("siege", "city", [("ballista_range", [SIEGE_LINE])])
    + chain("outpost_inn", "city", [("outpost_inn_site", [OUTPOST_LINE])])).replace(
        pool("Shared Unit", "1   0.2   3  0", "factions { gondor, arnor, }") + "\n",
        pool("Shared Unit", "1   0.2   3  0", "factions { gondor, arnor, }") + "\r\n")


def row(tier, size=1.0, role="sword", home="gondor", skip=""):
    return dict(skip=skip, tier=tier, size=size, role=role, home=home, monster=False)


ROWS = {"Outpost Man": row("elite", home="commonwealth"),
        "Gondor Promoted": row("elite", 0.85), "Polish Royals": row("royal", home="commonwealth"),
        "Gondor Guns": row("prof", 0.85, "gun"), "Shared Unit": row("militia"), "Tiny Unit": row("prof"),
        "Skipped Unit": dict(skip="siege"), "Keep Regional": row("prof", 0.85, home="europa"),
        "Orc Mob": row("elite", 1.3, home="yrch"), "Orc Chief": dict(skip="general"),
        "Elf Refugee": row("prof", 0.65, home="elves"), "Low Mover": row("militia", 0.85)}
KEEP = {"Keep Regional"}


def after(unit, facs=None):
    return [r for r in X.parse(X.regate(FIX, ROWS, KEEP)) if r.get("unit") == unit and (facs is None or r["factions"] == facs)]


class TestParse(unittest.TestCase):
    def test_records(self):
        recs = X.parse(FIX)
        self.assertEqual(len(recs), len(FIX.splitlines()))
        r = next(r for r in recs if r.get("unit") == "Shared Unit")
        self.assertEqual((r["chain"], r["level"], r["start"], r["gain"], r["max"], r["xp"], r["factions"]),
                         ("barracks", "town_watch", 1, 0.2, 3, 0, ["gondor", "arnor"]))
        self.assertTrue(r["cond"].startswith("factions { gondor, arnor, }"))
        self.assertNotIn("unit", next(r for r in recs if "wall_level" in r["raw"]))


class TestRegate(unittest.TestCase):
    def test_faith_threshold_and_level_move(self):
        mine = [r for r in after("Gondor Promoted", ["gondor"]) if r["chain"] == "barracks"]
        self.assertEqual([r["level"] for r in mine], ["army_barracks", "royal_armoury"])       # level index 3 and later
        self.assertTrue(all("region_religion eneidain 65" in r["cond"] for r in mine))
        self.assertEqual([(r["start"], r["gain"], r["max"]) for r in mine], [(1, 0.085, 2), (1, 0.094, 2)])

    def test_royal_school_line_only_on_top_level_max_one(self):
        out = after("Polish Royals")
        self.assertEqual([r["level"] for r in out], ["royal_armoury"])
        self.assertTrue(out[0]["cond"].endswith("hidden_resource school_polonus and hidden_resource region_full "
                                                "and hidden_resource region_cap"))
        self.assertNotIn("cw_mil", out[0]["cond"])
        self.assertEqual((out[0]["start"], out[0]["gain"], out[0]["max"], out[0]["xp"]), (0, 0.05, 1, 1))

    def test_untouched_lines(self):
        out = X.regate(FIX, ROWS, KEEP)
        for raw in (TINY_LINE, UNKNOWN_UNIT_LINE, SIEGE_LINE, OUTPOST_LINE):
            self.assertIn(raw + "\n", out)

    def test_gun_keeps_levels(self):
        before = [r["level"] for r in X.parse(FIX) if r.get("unit") == "Gondor Guns"]
        got = after("Gondor Guns")
        self.assertEqual(before, [r["level"] for r in got])
        self.assertTrue(all("region_religion eneidain 35" in r["cond"] for r in got))

    def test_faith_threshold_is_capped_at_what_the_faction_uses(self):
        got = after("Orc Mob")                               # nobody of the yrch goes above orcish 50
        self.assertEqual([r["level"] for r in got], ["army_barracks", "royal_armoury"])
        self.assertTrue(all("region_religion orcish 50" in r["cond"] for r in got))
        self.assertEqual((got[0]["gain"], got[0]["max"]), (0.13, 2))                            # 0.1 * 1.3 (Horde)

    def test_a_unit_moved_down_fills_every_level_up_to_its_old_top(self):
        got = after("Low Mover")
        self.assertEqual([r["level"] for r in got], ["town_guard", "city_watch", "army_barracks", "royal_armoury"])
        self.assertTrue(all("region_religion eneidain 20" in r["cond"] for r in got))
        self.assertEqual([(r["start"], r["gain"], r["max"]) for r in got],
                         [(2, 0.425, 4), (2, 0.468, 5), (2, 0.51, 6), (2, 0.51, 6)])           # grows two steps, then holds

    def test_keep_store_unit_starts_on_its_tiers_keep_level(self):
        got = after("Keep Regional")
        self.assertEqual([r["level"] for r in got], ["keep_castle", "keep_fortress", "keep_citadel"])
        self.assertTrue(all(r["cond"].endswith("hidden_resource prot_france and hidden_resource region_full") for r in got))
        self.assertEqual([(r["start"], r["max"]) for r in got], [(1, 3)] * 3)
        garrison = [r for r in after("Gondor Promoted") if r["chain"] == "castle_keep"]         # no gate: levels stay
        self.assertEqual(len(garrison), 5)
        self.assertEqual({(r["start"], r["max"]) for r in garrison}, {(1, 2)})

    def test_refugee_school_line_keeps_its_gates(self):
        got = after("Elf Refugee")
        self.assertEqual([r["cond"] for r in got], [CW + " and hidden_resource school_britonus and event_counter REFUGEE_ELF 1"])
        self.assertEqual((got[0]["start"], got[0]["gain"], got[0]["max"]), (1, 0.163, 3))        # 0.25 * 0.65 (Few)

    def test_multi_faction_line_and_its_line_ending(self):
        out = X.regate(FIX, ROWS, KEEP)
        self.assertIn(pool("Shared Unit", "2   0.5   4  0", "factions { gondor, arnor, }") + "\r\n", out)
        self.assertEqual(out.count("\r\n"), 1)

    def test_a_line_added_for_another_faction_never_follows_the_commonwealth_block(self):
        # school_boons.nut finds the Commonwealth's school lines as the LAST recruit lines of a level
        recs = [r for r in X.parse(X.regate(FIX, ROWS, KEEP)) if r.get("unit") and r["level"] == "army_barracks"]
        self.assertIn("Orc Mob", [r["unit"] for r in recs])
        self.assertEqual(recs[-1]["unit"], "Elf Refugee")
        top = [r for r in X.parse(X.regate(FIX, ROWS, KEEP)) if r.get("unit") and r["level"] == "royal_armoury"]
        self.assertEqual(top[-1]["unit"], "Polish Royals")

    def test_idempotent(self):
        once = X.regate(FIX, ROWS, KEEP)
        self.assertNotEqual(once, FIX)
        self.assertEqual(X.regate(once, ROWS, KEEP), once)

    def test_stats(self):
        stats = {}
        X.regate(FIX, ROWS, KEEP, stats)
        self.assertEqual(stats["gondor"]["before"], 17)
        self.assertGreater(stats["gondor"]["dropped"], 0)
        self.assertGreater(stats["gondor"]["added"], 0)


class TestCheck(unittest.TestCase):
    def test_check_clean_on_fixture(self):
        self.assertEqual(X.check(X.regate(FIX, ROWS, KEEP), FIX, ROWS), [])

    def test_check_finds_a_lost_unit_a_fat_royal_and_a_new_ghost(self):
        good = X.regate(FIX, ROWS, KEEP)
        lost = "".join(l for l in good.splitlines(True) if '"Low Mover"' not in l)
        self.assertTrue(any("Low Mover" in p for p in X.check(lost, FIX, ROWS)))
        fat = good.replace('"Polish Royals"  0   0.05   1', '"Polish Royals"  0   0.05   2')
        self.assertTrue(any("Polish Royals" in p for p in X.check(fat, FIX, ROWS)))
        ghost = good.replace('"Shared Unit"', '"Nobody"')
        self.assertTrue(any("Nobody" in p for p in X.check(ghost, FIX, ROWS)))
        self.assertTrue(X.check(good + "}\n", FIX, ROWS))


class TestStore(unittest.TestCase):
    def test_store_patch(self):
        recs = [{"unit": "Rohan Royal", "ini": 1.0, "gain": 0.1, "max": 1.0, "xp": 0, "cond": "c", "tier": "elite", "chain": "barracks"},
                {"unit": "Marked", "ini": 1.0, "gain": 0.1, "max": 1.0, "xp": 0, "cond": "c", "tier": "elite", "chain": "barracks"}]
        out = X.patch_store(recs, {"Rohan Royal": dict(skip="", tier="royal", size=1.0), "Marked": dict(skip="marked")})
        self.assertEqual((out[0]["tier"], out[0]["ini"], out[0]["gain"], out[0]["max"], out[0]["cond"]), ("royal", 0, 0.05, 1, "c"))
        self.assertEqual(out[1], recs[1])
        self.assertEqual(recs[0]["tier"], "elite")           # the input is not changed in place

    def test_keep_generator_knows_royals(self):
        import castle_keep
        self.assertEqual(castle_keep.TIER_START["royal"], 4)


if __name__ == "__main__":
    unittest.main()


class TestLiveKeep(unittest.TestCase):
    """Review focus 3: the pass after a castle_keep.py rebuild gives the regional Keep lines the file already has."""

    def test_a_keep_rebuild_from_the_store_then_the_pass_changes_no_regional_line(self):
        import json
        import castle_keep as K
        from tier_rebalance import table as T
        rows = T.build_live()
        now = X._read(X.EDB_PATH)
        with open(X.STORE) as f:
            store = json.load(f)
        keep = {r["unit"] for r in store}
        self.assertEqual(X.patch_store(store, rows), store)                       # the store is already patched
        new, regional, volunteers, all_pools, _rep = K.transform(now)
        self.assertEqual(regional, [])                                            # nothing regional outside the Keep
        rebuilt = new.rstrip() + "\n\n" + K.keep_block(K.regional_lines(store), volunteers, K.ai_lines(all_pools))
        again = X.regate(rebuilt, rows, keep)

        from outposts import edb as O                                             # the nations' cannon stand in the foundry since 2026-12-19

        def regional_lines(text):
            return sorted((r["unit"], r["level"], r["start"], r["gain"], r["max"], r["xp"], r["cond"])
                          for r in X.parse(text) if r.get("unit") in keep - O.siege_units() and r["chain"] == "castle_keep"
                          and "hidden_resource prot_" in r["cond"] and "region_full" in r["cond"])
        self.assertEqual(regional_lines(again), regional_lines(now))
        self.assertEqual(X.regate(again, rows, keep), again)

    # recruit lines written by hand or by a later batch, with their own pools (one at a time, no cap above 2): the
    # refugees, the Warcraft and undead units of 2026-12-13, the 2026-12-11 evil import and two regional TESTWUP units
    LATER = {"Warrior of chaos of Nurgl", "hs_barrow_elite_axes", "hs_barrow_elite_spears", "hs_barrow_elite_swords",
             "hs_barrow_elite_xbows", "brightwing_vindicators", "bt_kroxigors", "bt_rat_ogres", "doomforge_overseers",
             "moltenfist_harbingers", "dwf_ref_axemen", "dwf_ref_warriors",
             "frost_giants", "frostborn_bear_riders", "icebound_wraiths", "iron_golems", "mire_colossus",
             "qt_foot_knights", "tw_khulari_landsknechts", "tw_thrafey_sentinels"}

    def test_live_file_is_settled(self):
        """a second pass changes nothing, except on the LATER units and on two faith gates: the faith pass of 2026-12-10
        gave the Thorns and Dominion lines their own religion but kept the percentage, 35, on purpose"""
        import json, re
        from collections import Counter
        from tier_rebalance import table as T
        rows, now = T.build_live(), X._read(X.EDB_PATH)
        with open(X.STORE) as f:
            keep = {r["unit"] for r in json.load(f)}
        again = X.regate(now, rows, keep)
        faith = lambda l: re.sub(r"(factions \{ (?:thorns|dominion), \} and region_religion (?:northmen|angmari)) (?:35|65)\b", r"\1 N", l)
        unit = lambda l: re.search(r'recruit_pool\s+"([^"]+)"', l)
        a, b = (Counter(faith(l) for l in t.splitlines()) for t in (now, again))
        moved = [l for l in (a - b) + (b - a)]
        self.assertEqual([l for l in moved if not unit(l) or unit(l).group(1) not in self.LATER], [])
        self.assertEqual(X.regate(again, rows, keep), again)
        royal = [r for r in X.parse(now) if r.get("unit") and rows.get(r["unit"], {}).get("tier") == "royal"
                 and not rows[r["unit"]]["skip"] and r["max"] > 1]
        self.assertEqual(royal, [])
