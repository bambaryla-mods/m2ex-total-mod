"""stat_generator write step (2026-12-09): owned fields, merc costs, prices, baseline, write / undo, spot checks."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tier_rebalance import edu as E

A = (b"type             A\r\n"
     b"dictionary       a\r\n"
     b"category         infantry\r\n"
     b"soldier          a_model, 40, 0, 1\r\n"
     b"attributes       sea_faring, hardy\r\n"
     b"move_speed_mod   0.9\r\n"
     b"stat_health      1, 0\r\n"
     b"stat_pri         9, 3, no, 0, 0, melee, melee_blade, piercing, sword, 25, 1\r\n"
     b"stat_sec         0, 0, no, 0, 0, no, melee_simple, blunt, none, 25, 1\r\n"
     b"stat_pri_armour  5, 4, 6, metal\r\n"
     b"stat_sec_armour  0, 0, flesh\r\n"
     b"stat_mental      9, normal, trained, lock_morale\r\n"
     b"stat_mental      3, low, untrained\r\n"
     b"stat_cost        1, 500, 150, 80, 70, 500, 4, 120 ; note\r\n"
     b"armour_ug_levels 0, 1\r\n"
     b"armour_ug_models a0, a1\r\n"
     b"\r\n")
B = (b"type             B\n"
     b"dictionary       b\n"
     b"category         cavalry\n"
     b"soldiers         30, 0, 1.5\n"
     b"mount            elephant\n"
     b"attributes       sea_faring\n"
     b"stat_health      2, 6\n"
     b"stat_pri         6, 2, arrow, 120, 30, missile, missile_mechanical, piercing, none, 25, 1\n"
     b"stat_sec         12, 9, no, 0, 0, melee, melee_simple, piercing, none, 25, 1\n"
     b"stat_pri_armour  2, 3, 0, flesh\n"
     b"stat_sec_armour  2, 3, flesh\n"
     b"stat_mental      7, disciplined, highly_trained\n"
     b"stat_cost        1, 900, 300, 100, 90, 900, 4, 200\n")
DATA = A + B


class TestFields(unittest.TestCase):
    def test_word_field_ignores_an_unmarked_comment(self):
        """found 2026-12-09: 'stat_mental 11, low, trained (merc = low discipline)' read training as the whole tail"""
        data = DATA.replace(b"normal, trained", b"low, trained (merc = low discipline)", 1)
        self.assertEqual(E.read_fields(data)["A"]["training"], "trained")
        self.assertEqual(E.read_fields(data)["A"]["disc"], "low")

    def test_read_fields(self):
        f = E.read_fields(DATA)
        a, b = f["A"], f["B"]
        self.assertEqual((a["men"], a["hp"], a["pri_atk"], a["pri_chg"], a["sec_atk"], a["arm"], a["dfn"], a["shd"],
                          a["mount_arm"], a["mor"], a["disc"], a["training"], a["lock_morale"], a["speed"]),
                         (40, 1, 9, 3, 0, 5, 4, 6, 0, 9, "normal", "trained", True, 0.9))
        self.assertEqual((a["cost"], a["upkeep"], a["wpn_upg"], a["arm_upg"], a["custom"]), (500, 150, 80, 70, 500))
        self.assertEqual((a["ug_levels"], a["ug_models"]), ([0, 1], ["a0", "a1"]))
        self.assertEqual((b["men"], b["hp"], b["sec_atk"], b["sec_chg"], b["mount_arm"], b["disc"], b["training"],
                          b["lock_morale"], b["speed"], b["ug_levels"], b["ug_models"]),
                         (30, 2, 12, 9, 2, "disciplined", "highly_trained", False, None, [], []))

    def same(self, t):
        return {k: v for k, v in E.read_fields(DATA)[t].items() if k != "lock_morale"}

    def test_write_round_trip_is_identity(self):
        self.assertEqual(E.write_fields(DATA, {"A": self.same("A"), "B": self.same("B")}), DATA)

    def test_write_changes_only_the_field(self):
        out = E.write_fields(DATA, {"A": dict(mor=11, disc="disciplined", training="highly_trained", cost=290,
                                              wpn_upg=48, mount_arm=3, men=39)})
        want = (A.replace(b"soldier          a_model, 40,", b"soldier          a_model, 39,")
                 .replace(b"stat_sec_armour  0, 0,", b"stat_sec_armour  3, 0,")
                 .replace(b"stat_mental      9, normal, trained, lock_morale",
                          b"stat_mental      11, disciplined, highly_trained, lock_morale")
                 .replace(b"stat_cost        1, 500, 150, 80,", b"stat_cost        1, 290, 150, 48,")) + B
        self.assertEqual(out, want)
        self.assertIn(b"; note\r\n", out)
        self.assertIn(b"stat_mental      3, low, untrained\r\n", out)          # only the first line of a key

    def test_speed_insert_and_remove(self):
        out = E.write_fields(DATA, {"B": {"speed": 0.9}})
        self.assertEqual(out, A + B.replace(b"attributes       sea_faring\n",
                                            b"attributes       sea_faring\nmove_speed_mod   0.9\n"))
        self.assertEqual(E.read_fields(out)["B"]["speed"], 0.9)
        self.assertEqual(E.write_fields(out, {"B": {"speed": None}}), DATA)
        self.assertEqual(E.write_fields(DATA, {"A": {"speed": 1.125}}),
                         DATA.replace(b"move_speed_mod   0.9\r\n", b"move_speed_mod   1.125\r\n"))

    def test_unchanged_values_keep_their_spelling(self):
        odd = DATA.replace(b"move_speed_mod   0.9\r\n", b"move_speed_mod\t 0.90\r\n").replace(
            b"armour_ug_levels 0, 1\r\n", b"armour_ug_levels 0 ,1\r\n")
        f = {k: v for k, v in E.read_fields(odd)["A"].items() if k != "lock_morale"}
        self.assertEqual(E.write_fields(odd, {"A": f}), odd)

    def test_lists(self):
        out = E.write_fields(DATA, {"A": {"ug_levels": [0, 2, 5], "ug_models": ["a0", "a1", "a2"]}})
        self.assertIn(b"armour_ug_levels 0, 2, 5\r\narmour_ug_models a0, a1, a2\r\n", out)

    def test_missing_comma_between_attack_and_charge(self):
        """review 2026-12-09: facts read '9 3, no' as attack 9 charge 3, the patcher read charge 'no'"""
        odd = DATA.replace(b"stat_pri         9, 3, no,", b"stat_pri         9 3, no,")
        f = E.read_fields(odd)["A"]
        self.assertEqual((f["pri_atk"], f["pri_chg"]), (9, 3))
        out = E.write_fields(odd, {"A": {"pri_atk": 11, "pri_chg": 5}})
        self.assertIn(b"stat_pri         11 5, no, 0, 0, melee,", out)

    def test_word_change_keeps_an_unmarked_comment(self):
        odd = DATA.replace(b"normal, trained", b"low, trained (merc = low discipline)", 1)
        out = E.write_fields(odd, {"A": {"training": "highly_trained"}})
        self.assertIn(b"stat_mental      9, low, highly_trained (merc = low discipline), lock_morale\r\n", out)

    def test_restore_raw_gives_the_spelling_back_only_for_equal_values(self):
        odd = DATA.replace(b"move_speed_mod   0.9\r\n", b"move_speed_mod   0.90\r\n").replace(
            b"armour_ug_levels 0, 1\r\n", b"armour_ug_levels 0 ,1\r\n")
        raw = E.read_raw(odd)
        self.assertEqual(raw["A"]["armour_ug_levels"], "armour_ug_levels 0 ,1")
        respelt = E.write_fields(odd, {"A": {"speed": 0.8, "ug_levels": [0, 3]}})
        respelt = E.write_fields(respelt, {"A": {"speed": 0.9, "ug_levels": [0, 1]}})
        self.assertNotEqual(respelt, odd)                                 # "0.9" and "0, 1" now
        self.assertEqual(E.restore_raw(respelt, raw), odd)
        moved = E.write_fields(odd, {"A": {"speed": 0.8}})
        self.assertEqual(E.restore_raw(moved, raw), moved)                # other values: left alone

    def test_unknown_key_or_type_raises(self):
        with self.assertRaises(KeyError):
            E.write_fields(DATA, {"A": {"banana": 1}})
        with self.assertRaises(KeyError):
            E.write_fields(DATA, {"Nobody": {"mor": 1}})
        with self.assertRaises(KeyError):
            E.write_fields(DATA, {"A": {"lock_morale": False}})
        with self.assertRaises(KeyError):                     # B has no armour_ug_levels line to put levels in
            E.write_fields(DATA, {"B": {"ug_levels": [0, 1]}})


if __name__ == "__main__":
    unittest.main()


from stat_generator import mercs as MC

MERC = (b";  comment cost 999\r\n"
        b"pool North\r\n"
        b"\tregions A_Province\r\n"
        b"\tunit Undead Skeleton Warriors\t\t\texp 1 cost 205 replenish 0.07 - 0.23 max 3 initial 1 religions { evil }\t;undead\r\n"
        b"\tunit Gondor Levy\t\t\texp 0 cost 300 replenish 0.10 - 0.20 max 2 initial 1\r\n"
        b"\tunit Undead Skeleton Warriors\t\t\texp 2 cost 410 replenish 0.07 - 0.23 max 3 initial 1\r\n"
        b"\r\n"
        b"pool South\r\n"
        b"\tunit Gondor Levy\t\t\texp 0 cost 330 replenish 0.10 - 0.20 max 2 initial 1\r\n")


class TestMercs(unittest.TestCase):
    def test_read_costs(self):
        self.assertEqual(MC.read_costs(MERC), {
            "North|Undead Skeleton Warriors|1|0": ("Undead Skeleton Warriors", 205),
            "North|Gondor Levy|0|0": ("Gondor Levy", 300),
            "North|Undead Skeleton Warriors|2|0": ("Undead Skeleton Warriors", 410),
            "South|Gondor Levy|0|0": ("Gondor Levy", 330)})

    def test_same_unit_and_experience_twice_keeps_two_keys(self):
        twice = MERC.replace(b"exp 2 cost 410", b"exp 1 cost 410")
        self.assertEqual(MC.read_costs(twice)["North|Undead Skeleton Warriors|1|1"], ("Undead Skeleton Warriors", 410))

    def test_removing_a_line_moves_no_other_key(self):
        """review 2026-12-09: with "pool|unit|k" the second line took the first one's key"""
        gone = MERC.replace(b"\tunit Undead Skeleton Warriors\t\t\texp 1 cost 205 replenish 0.07 - 0.23 max 3 initial 1 "
                            b"religions { evil }\t;undead\r\n", b"")
        self.assertEqual(MC.read_costs(gone)["North|Undead Skeleton Warriors|2|0"], ("Undead Skeleton Warriors", 410))

    def test_round_trip_is_identity(self):
        self.assertEqual(MC.write_costs(MERC, {k: c for k, (_u, c) in MC.read_costs(MERC).items()}), MERC)

    def test_changes_only_the_cost(self):
        out = MC.write_costs(MERC, {"North|Undead Skeleton Warriors|2|0": 120})
        self.assertEqual(out, MERC.replace(b"exp 2 cost 410 ", b"exp 2 cost 120 "))

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            MC.write_costs(MERC, {"Nowhere|X|0|0": 1})


from stat_generator import prices as PR, facts as FA, tables as TB
import stat_generator.__main__ as GM

_TB = TB.load()
_VAN = E.read(GM.VANILLA)
_RULE = PR.fit(_VAN, _TB)


def _vanilla(name):
    u = next(u for u in FA.parse(_VAN) if u["type"] == name)
    f = FA.classify(u, _TB, name)
    return PR.numbers(u), f["cavalry"], bool(f["pri_missile"])


class TestPrices(unittest.TestCase):
    def test_anchors(self):
        for name, want in (("Town Militia", 290), ("Armored Sergeants", 540), ("Dismounted Chivalric Knights", 610),
                           ("Chivalric Knights", 930)):
            got = _RULE.price(*_vanilla(name))["cost"]
            self.assertLessEqual(abs(got - want) / want, 0.10, "%s: %d, vanilla %d" % (name, got, want))

    def test_ranks_vanilla(self):
        self.assertGreaterEqual(PR.spearman_on(_VAN, _TB, _RULE), 0.8)

    def test_monotonic(self):
        for name in ("Town Militia", "Armored Sergeants", "Dismounted Chivalric Knights", "Chivalric Knights"):
            n, cav, mis = _vanilla(name)
            base = _RULE.price(n, cav, mis)["cost"]
            for k, d in (("pri_atk", 1), ("arm", 1), ("dfn", 1), ("shd", 1), ("mor", 1), ("men", 10), ("hp", 1)):
                self.assertGreaterEqual(_RULE.price(dict(n, **{k: n[k] + d}), cav, mis)["cost"], base, (name, k))

    def test_other_fields(self):
        p = _RULE.price(*_vanilla("Armored Sergeants"))
        r = _RULE.ratios
        self.assertEqual(p["custom"], p["cost"])
        self.assertEqual(p["upkeep"], int(round(p["cost"] * r["upkeep"])))
        self.assertEqual(p["wpn_upg"], int(round(p["cost"] * r["wpn_upg"])))
        self.assertEqual(p["arm_upg"], int(round(p["cost"] * r["arm_upg"])))
        self.assertEqual(p["cost"] % 10, 0)

    def test_every_vanilla_rider_and_footman_within_double(self):
        """found 2026-12-09: vanilla's elephants in the horse-missile fit priced horse archers 380 -> 90"""
        known = {"Welsh Longbowmen", "Welsh Longbowmen Mercs", "Halberd Militia", "Religious Fanatics",
                 "Mutatawwi'a"}  # range, stakes, armour piercing, crusade/jihad-only
        off = []
        for n, cav, mis, f in PR._vanilla(_VAN, _TB):
            if f.get("beast") or f["type"] in known:
                continue
            got = _RULE.price(n, cav, mis)["cost"]
            if not 0.5 <= got / float(f["cost"]) <= 2.0:
                off.append((f["type"], f["cost"], got))
        self.assertEqual(off, [])

    def test_empty_main_slot_prices_the_second(self):
        """review 2026-12-09: beasts fighting with the second slot (pri 0) were priced as if they had no attack"""
        n, cav, mis = _vanilla("Armored Sergeants")
        swapped = dict(n, pri_atk=0, pri_chg=0, sec_atk=n["pri_atk"], sec_chg=n["pri_chg"])
        self.assertEqual(_RULE.price(swapped, cav, mis)["cost"], _RULE.price(n, cav, mis)["cost"])

    def test_ties_share_their_rank(self):
        self.assertEqual(list(PR._ranks([5, 1, 5, 3])), [2.5, 0.0, 2.5, 1.0])

    def test_clamped_to_vanilla_range(self):
        n, cav, mis = _vanilla("Town Militia")
        self.assertLessEqual(_RULE.price(dict(n, men=10000, pri_atk=40), cav, mis)["cost"], _RULE.top)
        self.assertGreaterEqual(_RULE.price(dict(n, men=1, pri_atk=0, mor=0), cav, mis)["cost"], _RULE.bottom)


from stat_generator import baseline as BL


class TestBaseline(unittest.TestCase):
    def test_freeze_keeps_what_it_has_and_adds_new(self):
        base = BL.load(os.path.join(os.path.dirname(__file__), "no_such_baseline.json"))
        self.assertEqual(base, {"edu": {}, "mercs": {}, "raw": {}})
        added = BL.freeze(base, E.read_fields(A), MC.read_costs(MERC), E.read_raw(A))
        self.assertEqual(added, ["A"])
        self.assertEqual(base["raw"]["A"]["stat_mental"], "stat_mental      9, normal, trained, lock_morale")
        changed = E.read_fields(A.replace(b"stat_mental      9,", b"stat_mental      4,") + B)
        self.assertEqual(BL.freeze(base, changed, {"North|Gondor Levy|0|0": ("Gondor Levy", 1)}), ["B"])
        self.assertEqual(base["edu"]["A"]["mor"], 9)                      # frozen value kept
        self.assertEqual(base["mercs"]["North|Gondor Levy|0|0"], ["Gondor Levy", 300, 0])     # no such unit: no price

    def test_merc_line_keeps_the_unit_price_it_was_frozen_against(self):
        """review 2026-12-09: a merc line added after a write was measured against the pre-write price"""
        base = BL.load(os.path.join(os.path.dirname(__file__), "no_such_baseline.json"))
        BL.freeze(base, E.read_fields(DATA), {"North|A|0|0": ("A", 100)})
        self.assertEqual(base["mercs"]["North|A|0|0"], ["A", 100, 500])

    def test_overlay_feeds_classify_and_today(self):
        base = {"edu": {}, "mercs": {}}
        BL.freeze(base, E.read_fields(DATA), {})
        later = DATA.replace(b"stat_pri_armour  5, 4, 6,", b"stat_pri_armour  5, 4, 3,").replace(
            b"soldiers         30,", b"soldiers         12,").replace(b"stat_health      2, 6", b"stat_health      1, 6")
        units = FA.parse(later)
        BL.overlay(units, base)
        a, b = units
        self.assertEqual(FA.classify(a, _TB, "A")["shield"], "large")      # baseline shield 6, the file now says 3
        fb = FA.classify(b, _TB, "B")
        self.assertEqual((fb["crew"], fb["crew_hp"]), (30, 2))
        self.assertEqual((a["speed"], b["speed"], b["disc"]), (0.9, 1.0, "disciplined"))
        self.assertEqual(a["baseline"]["cost"], 500)

    def test_save_and_load(self):
        import tempfile
        base = {"edu": {}, "mercs": {}, "raw": {}}
        BL.freeze(base, E.read_fields(DATA), MC.read_costs(MERC), E.read_raw(DATA))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b.json")
            BL.save(base, p)
            self.assertEqual(BL.load(p), base)


from stat_generator import write as W


def _runs(models):
    """the viewer's runs (unitlib.tags.level_runs): idx = the LIST POSITION of each run's first model"""
    out = []
    for i, m in enumerate(models):
        if out and out[-1]["model"].lower() == m.lower():
            continue
        out.append({"idx": i, "level": i, "model": m})
    return out


class TestRespace(unittest.TestCase):
    def test_levels_follow_armour_gained(self):
        m = ["a", "b", "c", "d"]
        self.assertEqual(W.respace(None, [0, 1, 2, 3], m, _runs(m), [(0, 2), (1, 4), (2, 5), (3, 9)]),
                         ([0, 2, 3, 7], ""))

    def test_repeated_models_keep_their_slots(self):
        """review 2026-12-09: collapsing [a, a, b] to [a, b] moved b from armour@2 to armour@1 in the viewer"""
        m = ["a", "a", "b"]
        self.assertEqual([r["idx"] for r in _runs(m)], [0, 2])
        levels, note = W.respace(None, [0, 1, 3], m, _runs(m), [(0, 1), (2, 3)])
        self.assertEqual(levels, [0, 1, 2])                      # same length: the model list stays as it is
        self.assertEqual(note, "")                               # normal: counted once by changes(), not per unit
        m = ["a", "b", "b", "b"]
        self.assertEqual(W.respace(None, [0, 1, 2, 3], m, _runs(m), [(0, 1), (1, 3)])[0], [0, 2, 3, 4])

    def test_first_level_comes_from_the_baseline(self):
        m = ["a", "b"]
        self.assertEqual(W.respace(5, [0, 1], m, _runs(m), [(0, 1), (1, 3)])[0], [5, 7])

    def test_runs_that_do_not_match_the_models_leave_it_alone(self):
        m = ["a", "b"]
        self.assertEqual(W.respace(None, [0, 4], m, [{"idx": 0, "level": 0, "model": "x"}], [(0, 1)]),
                         ([0, 4], "models and tag levels do not line up: left as is"))
        self.assertIn("differ in length", W.respace(None, [0, 4, 5], m, _runs(m), [(0, 1), (1, 2)])[1])

    def test_equal_armour_is_bumped_with_a_note(self):
        m = ["a", "b"]
        levels, note = W.respace(None, [0, 1], m, _runs(m), [(0, 4), (1, 4)])
        self.assertEqual(levels, [0, 1])
        self.assertIn("bump", note)

    def test_squeezed_under_the_top(self):
        m = ["a", "b", "c"]
        levels, note = W.respace(None, [2, 3, 4], m, _runs(m), [(0, 1), (1, 30), (2, 40)], top=27)
        self.assertEqual(levels, [2, 26, 27])
        self.assertIn("squeeze", note)

    def test_no_levels_line_is_left_alone(self):
        self.assertEqual(W.respace(None, [], [], [], [(0, 3)]), ([], ""))


def _stats(**kw):
    s = dict(men=50, hp=1, pri_atk=7, pri_chg=3, sec_atk=0, sec_chg=0, arm=5, dfn=3, shd=6, mor=5, disc="", training="trained",
             speed=1.0, levels=[(0, 5)], mount_arm=0)
    s.update(kw)
    return s


def _row(t, stats=None, f=None, kind="professional", runs=None):
    facts = dict(pri="spear", pri_missile="", sec="", sec_missile="", mount="none", cavalry=False)
    facts.update(f or {})
    return {"type": t, "stats": stats or _stats(), "facts": facts, "tags": {"kind": kind},
            "runs": runs if runs is not None else [{"idx": 0, "level": 0, "model": "a0"}]}


class TestChanges(unittest.TestCase):
    def setUp(self):
        self.base = {"edu": {}, "mercs": {}}
        BL.freeze(self.base, E.read_fields(DATA), MC.read_costs(MERC.replace(b"Gondor Levy", b"A")))

    def test_fields(self):
        ch, _m, _n = W.changes([_row("A", runs=[{"idx": 0, "level": 0, "model": "a0"}, {"idx": 1, "level": 1, "model": "a1"}],
                                     stats=_stats(levels=[(0, 5), (1, 8)]))], self.base, _RULE)
        a = ch["A"]
        self.assertEqual((a["men"], a["mor"], a["training"], a["disc"], a["speed"]), (50, 5, "trained", "normal", 0.9))
        self.assertNotIn("sec_atk", a)                     # the generator left the second slot empty
        self.assertNotIn("mount_arm", a)                   # not on a beast
        self.assertNotIn("lock_morale", a)
        self.assertEqual(a["ug_levels"], [0, 3])
        self.assertNotIn("ug_models", a)                   # the models are never written
        self.assertEqual(a["cost"], _RULE.price(dict(men=50, hp=1, pri_atk=7, pri_chg=3, sec_atk=0, sec_chg=0, arm=5,
                                                     dfn=3, shd=6, mor=5), False, False)["cost"])

    def test_kings_legion_costs_no_upkeep(self):
        """2026-12-18: the 2026-12-09 write gave the 108 Legion units an upkeep again (legion_upkeep.py had set it to 0)"""
        t = "Romanus Militia Legion Spearmen"
        self.base["edu"][t] = self.base["edu"]["A"]
        ch = W.changes([_row("A"), _row(t)], self.base, _RULE)[0]
        self.assertGreater(ch["A"]["upkeep"], 0)
        self.assertEqual(ch[t]["upkeep"], 0)
        self.assertEqual(ch[t]["cost"], ch["A"]["cost"])

    def test_armour_levels_follow_the_file_as_it_is_now(self):
        """review 2026-12-09: the frozen model list wrote old models back over a later swap, and a unit whose
        armour_ug lines went away after the freeze crashed the write"""
        cur = E.read_fields(DATA.replace(b"armour_ug_levels 0, 1\r\narmour_ug_models a0, a1\r\n",
                                         b"armour_ug_levels 0, 1, 2\r\narmour_ug_models a0, a1, a2\r\n"))
        runs = _runs(["a0", "a1", "a2"])
        ch, _m, _n = W.changes([_row("A", runs=runs, stats=_stats(levels=[(0, 5), (1, 8), (2, 9)]))],
                               self.base, _RULE, cur)
        self.assertEqual(ch["A"]["ug_levels"], [0, 3, 4])
        gone = E.read_fields(DATA.replace(b"armour_ug_levels 0, 1\r\narmour_ug_models a0, a1\r\n", b""))
        ch, _m, notes = W.changes([_row("A", runs=_runs(["a0", "a1"]), stats=_stats(levels=[(0, 5), (1, 8)]))],
                                  self.base, _RULE, gone)
        self.assertNotIn("ug_levels", ch["A"])
        self.assertTrue(any("not re-spaced" in n for n in notes))
        E.write_fields(DATA, ch)                           # no KeyError

    def test_training_words_and_speed(self):
        for word in ("untrained", "trained", "highly_trained"):       # the model's word (training.csv spectrum)
            ch, _m, _n = W.changes([_row("B", f=dict(mount="beast", cavalry=True, sec="animal"),
                                         stats=_stats(mount_arm=2, sec_atk=12, sec_chg=10, training=word))],
                                   self.base, _RULE)
            self.assertEqual(ch["B"]["training"], word)
        b = ch["B"]
        self.assertIsNone(b["speed"])                      # no line today, factor 1.0: still no line
        self.assertEqual((b["mount_arm"], b["sec_atk"], b["sec_chg"]), (2, 12, 10))
        ch, _m, _n = W.changes([_row("B", stats=_stats(speed=1.1))], self.base, _RULE)
        self.assertEqual(ch["B"]["speed"], 1.1)

    def test_mercs_keep_their_ratio(self):
        _ch, mch, _n = W.changes([_row("A")], self.base, _RULE)
        new = W.changes([_row("A")], self.base, _RULE)[0]["A"]["cost"]
        self.assertEqual(mch["North|A|0|0"], int(round(new * 300 / 500.0)))
        self.assertNotIn("North|Undead Skeleton Warriors|1|0", mch)    # not a written unit

    def test_merc_added_after_a_write_keeps_its_own_ratio(self):
        self.base["mercs"]["East|A|0|0"] = ["A", 60, 40]      # frozen when the file already said 40 for A
        _ch, mch, _n = W.changes([_row("A")], self.base, _RULE)
        new = W.changes([_row("A")], self.base, _RULE)[0]["A"]["cost"]
        self.assertEqual(mch["East|A|0|0"], int(round(new * 60 / 40.0)))

    def test_merc_of_a_unit_with_no_price_is_left(self):
        for entry in self.base["mercs"].values():
            entry[2] = 0
        _ch, mch, _n = W.changes([_row("A")], self.base, _RULE)
        self.assertEqual(mch, {})

    def test_errored_rows_are_skipped(self):
        r = _row("A")
        r["stats"] = None
        self.assertEqual(W.changes([r], self.base, _RULE)[0], {})


# spellings the real file has (review 2026-12-09): "0.70", "4 ,5", attack and charge without a comma, a comment
# without ';' after the training word, one model listed twice in a row
ODD = (b"type             C\r\n"
       b"dictionary       c\r\n"
       b"category         infantry\r\n"
       b"soldier          c_model, 20, 0, 1\r\n"
       b"attributes       sea_faring\r\n"
       b"move_speed_mod   0.70\r\n"
       b"stat_health      1, 0\r\n"
       b"stat_pri         5 2, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1\r\n"
       b"stat_pri_armour  1, 1, 2, flesh\r\n"
       b"stat_mental      3, low, trained (merc = low discipline)\r\n"
       b"stat_cost        1, 100, 50, 10, 10, 100, 4, 20\r\n"
       b"armour_ug_levels 2, 3, 4 ,5\r\n"
       b"armour_ug_models c0, c0, c1, c2\r\n")
FAKE = {"A": dict(levels={0: 5, 1: 8}), "B": dict(speed=1.1), "C": dict(speed=1.2, training="highly_trained",
                                                                        levels={0: 1, 2: 3, 3: 6})}


def _fake_build(edu_data, base, skip=()):
    """rows from the baseline numbers + 1 morale, runs from the file's models as the viewer makes them"""
    rows = []
    now = E.read_fields(edu_data)
    for u in FA.parse(edu_data):
        if u["type"] in skip:
            continue
        BL.overlay([u], base)
        f = FA.classify(u, _TB, u["type"])
        how = FAKE.get(u["type"], {})
        runs = _runs(now[u["type"]]["ug_models"]) or [{"idx": 0, "level": 0, "model": "x"}]
        lv = how.get("levels", {})
        rows.append(_row(u["type"], f=f, runs=runs, stats=_stats(
            men=u["men"], mor=u["mor"] + 1, speed=how.get("speed", 1.0), training=how.get("training", "trained"),
            levels=[(r["idx"], lv.get(r["idx"], 5)) for r in runs])))
    return rows


class TestWriteUndo(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.d = tempfile.mkdtemp()
        self.edu, self.mer = os.path.join(self.d, "edu.txt"), os.path.join(self.d, "merc.txt")
        with open(self.edu, "wb") as f:
            f.write(DATA + ODD)
        with open(self.mer, "wb") as f:
            f.write(MERC.replace(b"Gondor Levy", b"A"))
        self.names = ("EDU_PATH", "MERC_PATH", "WRITTEN", "BASELINE", "BACKUP_ROOT", "BATTLE_MANIFEST", "NOTES")
        self.saved = {n: getattr(W, n) for n in self.names}
        W.EDU_PATH, W.MERC_PATH = self.edu, self.mer
        W.WRITTEN, W.BASELINE = os.path.join(self.d, "written.json"), os.path.join(self.d, "baseline.json")
        W.BACKUP_ROOT, W.NOTES = self.d, os.path.join(self.d, "notes.md")
        W.BATTLE_MANIFEST = os.path.join(self.d, "battle_manifest.json")

    def tearDown(self):
        import shutil
        for n, v in self.saved.items():
            setattr(W, n, v)
        shutil.rmtree(self.d)

    def files(self):
        return tuple(open(p, "rb").read() for p in (self.edu, self.mer))

    def put(self, edu):
        with open(self.edu, "wb") as f:
            f.write(edu)

    def test_second_write_changes_nothing_and_undo_restores(self):
        before = self.files()
        self.assertEqual(W.do_write(_fake_build, _RULE), 0)
        once = self.files()
        self.assertNotEqual(once, before)
        f = E.read_fields(once[0])
        self.assertEqual(f["A"]["mor"], 10)
        self.assertEqual((f["A"]["ug_levels"], f["A"]["ug_models"]), ([0, 3], ["a0", "a1"]))     # re-spaced
        self.assertEqual(f["B"]["speed"], 1.1)                                                  # line inserted
        self.assertEqual((f["C"]["speed"], f["C"]["ug_levels"], f["C"]["training"]), (0.84, [2, 3, 4, 7],
                                                                                       "highly_trained"))
        self.assertIn(b"highly_trained (merc = low discipline)", once[0])
        self.assertEqual(f["C"]["ug_models"], ["c0", "c0", "c1", "c2"])                          # never touched
        self.assertEqual(W.do_write(_fake_build, _RULE), 0)
        self.assertEqual(self.files(), once)
        self.assertEqual(W.do_undo(), 0)
        self.assertEqual(self.files(), before)                       # byte for byte, odd spellings included
        self.assertFalse(os.path.exists(W.WRITTEN))
        self.assertEqual(W.do_write(_fake_build, _RULE), 0)            # write after undo
        self.assertEqual(self.files(), once)

    def test_a_unit_no_longer_generated_goes_back_to_the_baseline(self):
        """review 2026-12-09: written.json held only the last write, so a dropped unit kept generated numbers"""
        before = self.files()
        W.do_write(_fake_build, _RULE)
        self.assertEqual(W.do_write(lambda d, b: _fake_build(d, b, skip=("A",)), _RULE), 0)
        now = self.files()
        self.assertEqual(E.read_fields(now[0])["A"], E.read_fields(before[0])["A"])
        self.assertNotIn("A", W._load_written()["edu"])
        self.assertEqual(MC.read_costs(now[1]), MC.read_costs(before[1]))            # A's merc lines too
        self.assertEqual(W.do_undo(), 0)
        self.assertEqual(self.files(), before)

    def test_model_swap_after_a_write_is_kept(self):
        W.do_write(_fake_build, _RULE)
        edu, _mer = self.files()
        self.put(edu.replace(b"armour_ug_models a0, a1", b"armour_ug_models a0, z9"))
        self.assertEqual(W.do_write(_fake_build, _RULE), 0)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["ug_models"], ["a0", "z9"])
        self.assertEqual(W.do_undo(), 0)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["ug_models"], ["a0", "z9"])

    def test_model_added_after_a_write(self):
        W.do_write(_fake_build, _RULE)
        edu, _mer = self.files()
        self.put(edu.replace(b"armour_ug_levels 0, 3\r\narmour_ug_models a0, a1",
                             b"armour_ug_levels 0, 3, 4\r\narmour_ug_models a0, a1, a2"))
        self.assertEqual(W.do_write(_fake_build, _RULE, force=True), 0)
        f = E.read_fields(self.files()[0])["A"]
        self.assertEqual((f["ug_levels"], f["ug_models"]), ([0, 3, 4], ["a0", "a1", "a2"]))
        self.assertEqual(W.do_undo(), 0)                       # 2 levels frozen, 3 models now: levels stay
        self.assertEqual(E.read_fields(self.files()[0])["A"]["ug_levels"], [0, 3, 4])

    def test_armour_lines_gone_after_the_freeze_do_not_crash(self):
        W.do_write(_fake_build, _RULE)
        edu, _mer = self.files()
        self.put(edu.replace(b"armour_ug_levels 0, 3\r\narmour_ug_models a0, a1\r\n", b""))
        self.assertEqual(W.do_write(_fake_build, _RULE, force=True), 0)

    def test_undo_stops_on_drift_unless_forced(self):
        W.do_write(_fake_build, _RULE)
        edu, _mer = self.files()
        self.put(edu.replace(b"stat_mental      10,", b"stat_mental      2,", 1))
        self.assertEqual(W.do_undo(), 2)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["mor"], 2)
        self.assertEqual(W.do_undo(force=True), 0)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["mor"], 9)

    def test_write_and_undo_refuse_while_a_test_battle_is_applied(self):
        W.do_write(_fake_build, _RULE)
        open(W.BATTLE_MANIFEST, "w").write("{}")
        once = self.files()
        self.assertEqual(W.do_write(_fake_build, _RULE), 3)
        self.assertEqual(W.do_undo(), 3)
        self.assertEqual(self.files(), once)

    def test_write_block_names_the_battle_and_a_lost_baseline(self):
        """the tab's preview says why a write would stop (review 2026-12-09), not only drift"""
        self.assertEqual(W.write_block(None, BL.load(W.BASELINE)), "")
        W.do_write(_fake_build, _RULE)
        written = W._load_written()
        self.assertEqual(W.write_block(written, BL.load(W.BASELINE)), "")
        open(W.BATTLE_MANIFEST, "w").write("{}")
        self.assertIn("stat_battle.py --remove", W.write_block(written, BL.load(W.BASELINE)))
        os.remove(W.BATTLE_MANIFEST)
        os.remove(W.BASELINE)
        self.assertIn("baseline.json", W.write_block(written, BL.load(W.BASELINE)))

    def test_lost_baseline_stops_the_write(self):
        W.do_write(_fake_build, _RULE)
        os.remove(W.BASELINE)
        once = self.files()
        self.assertEqual(W.do_write(_fake_build, _RULE), 4)
        self.assertEqual(self.files(), once)

    def test_notes_are_saved(self):
        W.do_write(_fake_build, _RULE)
        self.assertIn("1 units list a model on several levels", open(W.NOTES, encoding="utf-8").read())

    def test_drift_stops_unless_forced(self):
        W.do_write(_fake_build, _RULE)
        edu, mer = self.files()
        with open(self.edu, "wb") as f:
            f.write(edu.replace(b"stat_mental      10,", b"stat_mental      2,", 1))
        self.assertNotEqual(W.do_write(_fake_build, _RULE), 0)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["mor"], 2)
        self.assertEqual(W.do_write(_fake_build, _RULE, force=True), 0)
        self.assertEqual(E.read_fields(self.files()[0])["A"]["mor"], 10)

    def test_unit_added_later_is_frozen_and_written(self):
        W.do_write(_fake_build, _RULE)
        edu, mer = self.files()
        c = (b"type             D\r\ndictionary       d\r\ncategory         infantry\r\n"
             b"soldier          c, 20, 0, 1\r\nattributes       sea_faring\r\nstat_health      1, 0\r\n"
             b"stat_pri         5, 2, no, 0, 0, melee, melee_blade, piercing, spear, 25, 1\r\n"
             b"stat_pri_armour  1, 1, 2, flesh\r\nstat_mental      3, normal, untrained\r\n"
             b"stat_cost        1, 100, 50, 10, 10, 100, 4, 20\r\n")
        with open(self.edu, "wb") as f:
            f.write(edu + c)
        self.assertEqual(W.do_write(_fake_build, _RULE), 0)
        self.assertIn("D", BL.load(W.BASELINE)["edu"])
        self.assertEqual(E.read_fields(self.files()[0])["D"]["mor"], 4)

    def test_backup_is_made(self):
        W.do_write(_fake_build, _RULE)
        backups = [n for n in os.listdir(self.d) if n.startswith("_backup_stat_write_")]
        self.assertEqual(len(backups), 1)
        self.assertEqual(sorted(os.listdir(os.path.join(self.d, backups[0]))), ["baseline.json", "descr_mercenaries.txt",
                                                                                "export_descr_unit.txt"])

    def test_undo_without_a_write_fails(self):
        self.assertNotEqual(W.do_undo(), 0)


from stat_generator import spot as SP


def _srow(t, home, atk=10, arm=5, mor=5, men=50, why_atk=None, name=None, **tags):
    tg = dict(social="soldier", kind="professional", level="professional", armour="chainmail", helmet="full",
              species="europeans", nation="X")
    tg.update(tags)
    s = _stats(pri_atk=atk, arm=arm, mor=mor, men=men, cost=500)
    s["why"] = {"pri_atk": why_atk or [("base", atk)], "arm": [("armour", arm)], "dfn": [("base", 3)],
                "mor": [("base", mor)], "pri_chg": [], "sec_atk": [], "shd": []}
    s["why_men"] = [("base", men)]
    return {"type": t, "name": name or t, "home": home, "tags": tg, "stats": s,
            "facts": dict(pri="spear", pri_missile="", sec="", sec_missile="", mount="none", cavalry=False),
            "runs": [{"idx": 0, "level": 0, "model": t.lower()}]}


def _values(rows):
    return {r["type"]: dict(men=r["stats"]["men"], mor=r["stats"]["mor"], arm=r["stats"]["arm"],
                            pri_atk=r["stats"]["pri_atk"]) for r in rows}


class TestSpot(unittest.TestCase):
    ROWS = [_srow("U1", "gondor"), _srow("U2", "dale"), _srow("U3", "rohan", atk=15), _srow("U4", "arnor"),
            _srow("U5", "dale", atk=12, why_atk=[("base", 10), ("nation Dale", 2)])]

    def test_unexplained_outlier_comes_first(self):
        text = SP.report(self.ROWS, _values(self.ROWS), _TB, vibes={}, chains={})
        sec = text.split("## Same role across factions")[1].split("\n## ")[0]
        self.assertIn("U3", sec)
        self.assertLess(sec.index("U3"), sec.index("U1"))
        self.assertIn("**U3**", sec)                          # flagged
        self.assertNotIn("**U5**", sec)                       # its +2 is explained by nation Dale

    def test_written_wrong_on_top(self):
        v = _values(self.ROWS)
        expected = {t: dict(f, training="trained", cost=300) for t, f in v.items()}
        v = {t: dict(f, training="trained", cost=300) for t, f in v.items()}
        v["U2"]["mor"] = 99
        v["U4"]["cost"] = 10                                 # every owned field is compared, prices too
        text = SP.report(self.ROWS, v, _TB, vibes={}, chains={}, expected=expected)
        top = text.split("## Written wrong")[1].split("\n## ")[0]
        self.assertIn("U2: mor", top)
        self.assertIn("U4: cost", top)
        self.assertNotIn("U1", top)
        self.assertIn("Dry run", SP.report(self.ROWS, None, _TB, vibes={}, chains={}))

    def test_cheaper_stronger_unit_in_a_role_is_named(self):
        rows = [_srow("Strong", "gondor", atk=20), _srow("Weak", "dale", atk=5)]
        rows[0]["price"], rows[1]["price"] = {"cost": 200}, {"cost": 600}
        sec = SP.report(rows, None, _TB, vibes={}, chains={}).split("## Prices within a role")[1].split("\n## ")[0]
        self.assertIn("Strong", sec)
        rows[0]["price"] = {"cost": 900}
        sec = SP.report(rows, None, _TB, vibes={}, chains={}).split("## Prices within a role")[1].split("\n## ")[0]
        self.assertIn("None", sec)

    def test_shared_names_are_named(self):
        rows = [_srow("T1", "gondor", name="Same"), _srow("T2", "dale", name="Same")]
        self.assertIn("Names shared by several units", SP.report(rows, None, _TB, vibes={}, chains={}))

    def test_unknown_vibe_unit_is_named(self):
        text = SP.report(self.ROWS, _values(self.ROWS), _TB,
                         vibes={"Line infantry": {"units": ["U1", "Nobody Here"], "judgement": "feels right"}}, chains={})
        self.assertIn("Nobody Here", text.split("## General vibes")[1])
        self.assertIn("feels right", text)

    def test_orc_ladder_counts_men(self):
        """user 2026-12-09: Tanarukk = hell level with more men (override.csv); same power per man, more men = above"""
        rows = [_srow("S", "uruks", atk=2, arm=0, men=110, nation="Snaga"),          # 5 x 110 = 550
                _srow("G", "goblins", atk=8, men=65, nation="Goblins"),               # 16 x 65 = 1040
                _srow("U", "uruks", atk=14, men=54, nation="Uruks"),                  # 22 x 54 = 1188
                _srow("T", "tanarukk", atk=14, men=86, nation="Tanarukk")]            # same power, more men
        text = SP.report(rows, _values(rows), _TB, vibes={}, chains={})
        self.assertIn("Orc ladder (power x men should rise step by step): holds", text)
        rows[3] = _srow("T", "tanarukk", atk=14, men=50, nation="Tanarukk")
        self.assertIn("**MISS**", SP.report(rows, _values(rows), _TB, vibes={}, chains={}).split("Orc ladder")[1][:60])

    def test_weaker_upgrade_is_flagged(self):
        rows = [_srow("Low", "gondor", atk=12), _srow("High", "gondor", atk=8)]
        text = SP.report(rows, _values(rows), _TB, vibes={}, chains={"Low": "High"})
        self.assertIn("**Low -> High**", text.split("## Upgrade chains")[1])


from stat_generator import preview as PV


class TestPreview(unittest.TestCase):
    """--preview-json (2026-12-09): everything a write would change, no file written"""

    def setUp(self):
        self.edu, self.mer = DATA + ODD, MERC.replace(b"Gondor Levy", b"A")
        self.base = BL.load(os.path.join(os.path.dirname(__file__), "no_such_baseline.json"))
        BL.freeze(self.base, E.read_fields(self.edu), MC.read_costs(self.mer), E.read_raw(self.edu))

    def make(self, rows=None, edu=None, written=None):
        edu = edu or self.edu
        return PV.make(rows or _fake_build(edu, self.base), self.base, _RULE, _TB, edu, self.mer, written)

    def test_lists_every_owned_change(self):
        p = self.make()
        by = {u["type"]: u["changes"] for u in p["units"]}
        self.assertEqual(by["A"]["mor"], [9, 10])
        self.assertEqual(by["B"]["speed"], [None, 1.1])
        self.assertEqual(by["C"]["ug_levels"], [[2, 3, 4, 5], [2, 3, 4, 7]])
        self.assertEqual(p["unit_count"], 3)
        self.assertGreater(p["mercs"]["count"], 0)
        self.assertEqual(json.loads(json.dumps(p)), p)          # plain JSON

    def test_after_a_write_nothing_moves(self):
        ch, mch, _n = W.changes(_fake_build(self.edu, self.base), self.base, _RULE, E.read_fields(self.edu))
        edu = E.write_fields(self.edu, ch)
        self.mer = MC.write_costs(self.mer, {k: v for k, v in mch.items() if k in MC.read_costs(self.mer)})
        p = self.make(edu=edu, written={"edu": ch, "mercs": mch})
        self.assertEqual((p["units"], p["mercs"]["count"], p["drift"]), ([], 0, []))

    def test_restores_show(self):
        ch, mch, _n = W.changes(_fake_build(self.edu, self.base), self.base, _RULE, E.read_fields(self.edu))
        edu = E.write_fields(self.edu, ch)
        p = self.make(rows=_fake_build(edu, self.base, skip=("A",)), edu=edu, written={"edu": ch, "mercs": {}})
        a = {u["type"]: u["changes"] for u in p["units"]}["A"]
        self.assertEqual(a["mor"], [10, 9])                     # back to the baseline

    def test_errors_and_reach(self):
        rows = _fake_build(self.edu, self.base)
        rows[0]["stats"], rows[0]["error"] = None, "nation 'Nobody' is not in nation.csv"
        p = self.make(rows=rows)
        self.assertEqual(p["errors"], [{"type": "A", "name": "A", "error": "nation 'Nobody' is not in nation.csv"}])
        self.assertNotIn("A", {u["type"] for u in p["units"]})
        self.assertEqual(p["reach"]["kind"]["professional"], 3)  # the fake rows' tags
        self.assertIn("checks", p)

    def test_table_units_count_each_unit_once(self):
        """the tab's sidebar count: a unit using two armour rows (one per level) is one unit of armour.csv"""
        rows = _fake_build(self.edu, self.base)
        rows[0]["tags"] = dict(rows[0]["tags"], **{"armour@0": "mail", "armour@1": "plate"})
        p = self.make(rows=rows)
        self.assertEqual(p["reach"]["armour"], {"mail": 1, "plate": 1})
        self.assertEqual(p["table_units"]["armour"], 1)
        self.assertEqual(p["table_units"]["kind"], 3)
