"""unitlib/tags.py: armour and helmet per armour-upgrade level, and the guess for a level nobody filled."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from unitlib import tags

A, B, C = ({"level": 0, "model": "base"}, {"level": 3, "model": "base_ug1"}, {"level": 4, "model": "base_ug2"})
RUNS = [{"idx": 0, "level": 0, "model": "base"}, {"idx": 1, "level": 3, "model": "base_ug1"},
        {"idx": 2, "level": 4, "model": "base_ug2"}]
BASE = {"armour": "chainmail", "helmet": "half", "social": "soldier"}


class TestLevelRuns(unittest.TestCase):
    def test_one_row_per_model_in_unit_file_order(self):
        self.assertEqual(tags.level_runs([A, B, C]), RUNS)

    def test_neighbouring_levels_on_one_model_are_one_row(self):
        levels = [A, {"level": 1, "model": "BASE"}, B, C]
        self.assertEqual([(r["idx"], r["level"], r["model"]) for r in tags.level_runs(levels)],
                         [(0, 0, "base"), (2, 3, "base_ug1"), (3, 4, "base_ug2")])

    def test_no_levels(self):
        self.assertEqual(tags.level_runs([]), [])

    def test_group_names(self):
        self.assertEqual(tags.level_group("armour", 0), "armour")
        self.assertEqual(tags.level_group("helmet", 2), "helmet@2")
        self.assertEqual(tags.split_group("helmet@2"), ("helmet", 2))
        self.assertEqual(tags.split_group("social"), ("social", 0))
        for bad in ("armour@0", "armour@x", "armour@-1", "armour@", "armour@2@3", "armour@64"):
            with self.assertRaises(ValueError, msg=bad):
                tags.split_group(bad)


class TestNextArmour(unittest.TestCase):
    def test_one_ladder_for_everyone(self):
        # the user's upgrade picks of 2026-12-08: from chainmail they went to scaled or lamellar, whoever the unit
        ladder = ["none", "leather", "chainmail", "scaled", "lamellar", "halfplate", "plate", "advplate"]
        self.assertEqual([tags.next_armour(a) for a in ladder], ladder[1:] + ["advplate"])

    def test_an_unknown_armour_stays(self):
        self.assertEqual(tags.next_armour("mithril"), "mithril")


class TestLevelGuesses(unittest.TestCase):
    def test_each_upgrade_is_one_step_better(self):
        self.assertEqual(tags.level_guesses(RUNS, {}, BASE),
                         {"armour@1": "scaled", "helmet@1": "half", "armour@2": "lamellar", "helmet@2": "full"})

    def test_the_users_base_pick_moves_the_upgrades(self):
        g = tags.level_guesses(RUNS, {"armour": "plate"}, BASE)
        self.assertEqual((g["armour@1"], g["helmet@1"], g["armour@2"]), ("advplate", "advanced", "advplate"))

    def test_a_pick_on_one_upgrade_moves_the_next(self):
        g = tags.level_guesses(RUNS, {"armour@1": "chainmail", "helmet@1": "half"}, BASE)
        self.assertEqual((g["armour@1"], g["armour@2"], g["helmet@2"]), ("scaled", "scaled", "half"))

    def test_a_level_that_was_looked_at_keeps_its_own_guess(self):
        base = dict(BASE, **{"armour@1": "scaled", "helmet@1": "none"})
        g = tags.level_guesses(RUNS, {}, base)
        self.assertEqual((g["armour@1"], g["helmet@1"]), ("scaled", "none"))
        self.assertEqual((g["armour@2"], g["helmet@2"]), ("lamellar", "full"))       # the next one steps on from it

    def test_a_looked_at_level_does_not_follow_the_base_pick(self):
        base = dict(BASE, **{"armour@1": "scaled", "helmet@1": "half"})
        g = tags.level_guesses(RUNS, {"armour": "plate", "helmet": "full"}, base)
        self.assertEqual((g["armour@1"], g["helmet@1"]), ("scaled", "half"))

    def test_a_helmet_never_gets_worse(self):
        g = tags.level_guesses(RUNS, {"helmet": "advanced"}, BASE)
        self.assertEqual((g["helmet@1"], g["helmet@2"]), ("advanced", "advanced"))

    def test_nothing_to_guess_from(self):
        self.assertEqual(tags.level_guesses(RUNS, {}, {}), {})
        self.assertEqual(tags.level_guesses(RUNS[:1], {}, BASE), {})

    def test_all_values_of_every_level(self):
        """what the stat tool will read: pick, else guess, for every level"""
        picks = {"armour": "leather", "helmet@2": "advanced", "social": "noble"}
        self.assertEqual(tags.effective(RUNS, picks, BASE),
                         {"armour": "leather", "helmet": "half", "social": "noble",
                          "armour@1": "chainmail", "helmet@1": "half", "armour@2": "scaled", "helmet@2": "advanced"})


def run(idx, model, level=None):
    return {"idx": idx, "level": idx if level is None else level, "model": model}


def pick(type_, group, value, saved="2026-12-08T10:00:00"):
    return {"source": "SS6.3", "type": type_, "name": type_.title(), "group": group, "value": value, "saved": saved}


class TestSharedGuesses(unittest.TestCase):
    """user 2026-12-08: "all hunters' order units share the same base model/textureset, they just differ in
    weapons ... So i end up setting up the same relations over and over": what the user picked on one unit is the
    guess on every unit with the same body."""
    RUNS = {"hunters gun": [run(0, "H_Gun")],
            "hunters halberd": [run(0, "h_halb"), run(1, "h_halb_upg")],
            "hunters guard": [run(0, "h_gun")],                       # the very same model as the gunners
            "second sons": [run(0, "sons"), run(2, "h_halb")],        # the shared body is their upgrade
            "militia": [run(0, "rags")]}
    TWIN = {"h_gun": "b1", "h_halb": "b1"}                            # model_twins.json: one body

    def shared(self, picks, runs=None):
        return tags.shared_guesses(runs or self.RUNS, picks, self.TWIN)

    def test_armour_and_helmet_follow_the_body(self):
        s = self.shared([pick("Hunters Gun", "armour", "halfplate"), pick("Hunters Gun", "helmet", "full")])
        self.assertEqual(s["hunters halberd"]["guess"], {"armour": "halfplate", "helmet": "full"})
        self.assertEqual(s["hunters halberd"]["from"], {"armour": "Hunters Gun", "helmet": "Hunters Gun"})
        self.assertEqual(s["hunters guard"]["guess"], {"armour": "halfplate", "helmet": "full"})
        self.assertNotIn("militia", s)
        self.assertNotIn("hunters gun", s)                            # its own picks are not guesses for itself

    def test_the_row_is_the_one_of_the_level_that_has_the_body(self):
        s = self.shared([pick("Hunters Gun", "armour", "plate")])
        self.assertEqual(s["second sons"]["guess"], {"armour@2": "plate"})
        s = self.shared([pick("Second Sons", "helmet@2", "full")])
        self.assertEqual(s["hunters gun"]["guess"], {"helmet": "full"})
        self.assertEqual(s["hunters halberd"]["guess"], {"helmet": "full"})       # not its upgrade: another body

    def test_a_pick_on_a_level_the_unit_no_longer_has_is_dropped(self):
        self.assertEqual(self.shared([pick("Hunters Gun", "armour@3", "plate")]), {})

    def test_the_same_model_beats_the_same_body(self):
        s = self.shared([pick("Hunters Halberd", "armour", "chainmail"), pick("Hunters Halberd", "helmet", "half"),
                         pick("Hunters Guard", "armour", "plate")])
        self.assertEqual(s["hunters gun"]["guess"], {"armour": "plate", "helmet": "half"})
        self.assertEqual(s["hunters gun"]["from"], {"armour": "Hunters Guard", "helmet": "Hunters Halberd"})

    def test_most_picks_win_and_the_latest_breaks_a_tie(self):
        runs = dict(self.RUNS, **{"a": [run(0, "h_gun")], "b": [run(0, "h_gun")], "c": [run(0, "h_gun")]})
        s = self.shared([pick("A", "armour", "scaled", "2026-12-08T09:00:00"),
                         pick("B", "armour", "lamellar", "2026-12-08T12:00:00"),
                         pick("C", "armour", "scaled", "2026-12-08T10:00:00")], runs)
        self.assertEqual((s["hunters gun"]["guess"]["armour"], s["hunters gun"]["from"]["armour"]), ("scaled", "C"))
        s = self.shared([pick("A", "armour", "scaled", "2026-12-08T09:00:00"),
                         pick("B", "armour", "lamellar", "2026-12-08T12:00:00")], runs)
        self.assertEqual((s["hunters gun"]["guess"]["armour"], s["hunters gun"]["from"]["armour"]), ("lamellar", "B"))

    def test_class_training_kind_homeland_and_nation_follow_the_first_body(self):
        s = self.shared([pick("Hunters Gun", g, v) for g, v in
                         (("social", "noble"), ("kind", "oldguard"), ("homeland", "forest"), ("nation", "Hunters"),
                          ("level", "veteran"), ("species", "commonwealth"))])
        want = {"social": "noble", "kind": "oldguard", "homeland": "forest", "nation": "Hunters"}
        self.assertEqual(s["hunters halberd"]["guess"], want)         # not the training level (gun crews differ
        self.assertEqual(s["hunters guard"]["guess"], want)           # from the infantry they share a body with)
        self.assertNotIn("second sons", s)                            # their first body is another one

    def test_a_row_the_unit_picked_itself_gets_no_guess(self):
        s = self.shared([pick("Hunters Gun", "armour", "plate"), pick("Hunters Gun", "social", "noble"),
                         pick("Hunters Halberd", "armour", "chainmail")])
        self.assertEqual(s["hunters halberd"]["guess"], {"social": "noble"})
        self.assertNotIn("hunters gun", s)                            # halberd picked no class; armour is its own

    def test_an_upgrade_with_the_same_body_follows_the_units_own_pick(self):
        # an armour upgrade that only swaps the weapon model: the same armour, not "one step better"
        runs = {"veterans": [run(0, "h_gun"), run(1, "h_halb")]}
        s = self.shared([pick("Veterans", "armour", "plate")], runs)
        self.assertEqual(s["veterans"], {"guess": {"armour@1": "plate"}, "from": {"armour@1": "Veterans"}})

    def test_other_sources_and_unknown_units_do_not_count(self):
        other = dict(pick("Hunters Gun", "armour", "plate"), source="FakeMod")
        self.assertEqual(tags.shared_guesses(self.RUNS, [other, pick("Gone Unit", "armour", "plate")], self.TWIN,
                                             source="SS6.3"), {})

    def test_without_a_twins_file_the_same_model_still_shares(self):
        s = tags.shared_guesses(self.RUNS, [pick("Hunters Gun", "armour", "plate")], {})
        self.assertEqual(sorted(s), ["hunters guard"])

    def test_the_stat_tool_reads_pick_then_shared_then_guess(self):
        picks = {"helmet": "cap"}
        shared = {"armour": "plate", "helmet": "full", "social": "noble"}
        self.assertEqual(tags.effective(RUNS, picks, BASE, shared),
                         {"armour": "plate", "helmet": "cap", "social": "noble",
                          "armour@1": "advplate", "helmet@1": "advanced", "armour@2": "advplate", "helmet@2": "advanced"})


if __name__ == "__main__":
    unittest.main()
