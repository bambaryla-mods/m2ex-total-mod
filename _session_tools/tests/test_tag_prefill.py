"""tag_prefill.py: the guess for every unit's tags that the unit viewer shows ticked (2026-12-07)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tag_prefill as P


def who(name, **kw):
    """(species, nation) guessed for a unit with this display name"""
    kw.setdefault("home", "europa")
    return P.people(name, **kw)[:2]


class TestPeople(unittest.TestCase):
    def test_commonwealth_school_is_the_nation(self):
        self.assertEqual(who("Pospolite Spearmen", home="commonwealth", school="polonus"), ("commonwealth", "Polish"))
        self.assertEqual(who("Keep Guard", home="commonwealth", school="burgher"), ("commonwealth", "Burgher"))

    def test_school_does_not_rename_another_peoples_unit(self):
        self.assertEqual(who("Elven Refugee Archers", home="elves", school="polonus"), ("elves", "Elves"))

    def test_legion_units_carry_their_school_in_the_name(self):
        self.assertEqual(who("Polonus Elite Legion Archers", home="commonwealth"), ("commonwealth", "Polish"))
        self.assertEqual(who("Burgensis Militia Legion Spearmen", home="commonwealth"), ("commonwealth", "Burgher"))
        self.assertEqual(who("Britonus Elite Legion Infantry", home="commonwealth"), ("commonwealth", "British"))
        self.assertEqual(who("Romanus Elite Legion Infantry", home="commonwealth"), ("commonwealth", "Roman"))

    def test_regional_unit_takes_its_nation(self):
        self.assertEqual(who("Aragonese Light Swords", home="europa", region="aragon", regional=True,
                             labels={"aragon": "Aragonese"}), ("europeans", "Aragonese"))
        self.assertEqual(who("Bohemian Pikes", home="commonwealth", region="bohemia", regional=True,
                             labels={"bohemia": "Bohemian"}), ("commonwealth", "Bohemian"))

    def test_orc_peoples_from_the_name(self):
        self.assertEqual(who("Ondonti Pale Orc Glaives", home="ondonti"), ("orcs", "Pale Orcs"))
        self.assertEqual(who("Ondonti Snow-Orc Raiders", home="ondonti"), ("orcs", "Snow Orcs"))
        self.assertEqual(who("Uruk Snaga Archers", home="uruks"), ("orcs", "Snaga"))
        self.assertEqual(who("Black Uruk Warg-Riders", home="uruks"), ("orcs", "Black Uruks"))
        self.assertEqual(who("Uruk Halberds", home="uruks"), ("orcs", "Uruks"))
        self.assertEqual(who("Orc Archers", home="uruks"), ("orcs", "Mordor Orcs"))
        self.assertEqual(who("Yrch Orc-Men Baneguard", home="yrch"), ("orcs", "Orc-Men"))
        self.assertEqual(who("Tanarukk Boyz", home="tanarukk"), ("orcs", "Tanarukk"))

    def test_orc_people_from_the_descriptions_when_the_name_has_none(self):
        self.assertEqual(who("Ondonti Blackshield Warriors", home="ondonti",
                             short="Brutal Snow-Orcs armed with crude blades."), ("orcs", "Snow Orcs"))
        self.assertEqual(who("Ondonti Blackshield Warriors", home="ondonti", short="Armoured orcs.",
                             long="Bred in the pits of Mount Gundabad, the Blackshields..."), ("orcs", "Gundabad Orcs"))
        self.assertEqual(P.people("Ondonti Blackshield Warriors", home="ondonti", short="Brutal Snow-Orcs.")[2],
                         "short description")

    def test_the_name_beats_the_descriptions(self):
        self.assertEqual(who("Ondonti Pale Orcs", home="ondonti", long="They rarely meet the Snow-Orcs. Snow-Orcs fear them."),
                         ("orcs", "Pale Orcs"))

    def test_the_short_description_beats_the_long_one(self):
        self.assertEqual(who("Deep Forge Reavers", home="ondonti", short="Snaga with picks.",
                             long="Gundabad's forges. Gundabad again."), ("orcs", "Snaga"))

    def test_long_description_takes_the_people_named_most(self):
        self.assertEqual(who("Deep Forge Reavers", home="ondonti",
                             long="Unlike the snow orcs, these come from Gundabad. Gundabad's forges arm them."),
                         ("orcs", "Gundabad Orcs"))

    def test_descriptions_never_change_the_species(self):
        self.assertEqual(who("Citadel Guard", home="gondor", long="They have fought the Uruk-hai and the Snaga of Mordor."),
                         ("eneidain", "Gondor"))

    def test_only_orc_descriptions_are_read_for_a_people(self):
        self.assertEqual(who("Eneidain Foot Soldiers (Levy)", home="eneidain",
                             short="Mixed company of mercenaries: Gondor Levy Swordsmen, Lebennin Swordsmen."),
                         ("eneidain", "Eneidain"))
        self.assertEqual(who("Saralainn Mercenaries", home="dunland", long="a fiefdom south west of old Cardolan"),
                         ("northmen", "Dunland"))

    def test_ondonti_remnant_of_the_commonwealth_are_men(self):
        # user 2026-12-07: the remnant is men (the Ondonti faction is orcs)
        self.assertEqual(who("Ondonti Remnant Infantry", home="commonwealth", region="ondonti_rem", regional=True,
                             labels={"ondonti_rem": "Ondonti"}), ("northmen", "Ondonti Remnant"))

    def test_rhudaur_counts_as_eneidain(self):
        # user 2026-12-07: northmen by blood, eneidain for the statistics
        self.assertEqual(who("Rhudaur Warriors", home="rhudaur"), ("eneidain", "Rhudaur"))
        self.assertEqual(who("Rhudaur Axemen", home="northmen"), ("eneidain", "Rhudaur"))
        self.assertEqual(who("Angmarim Infantry", home="dominion"), ("northmen", "Angmar"))

    def test_faction_default_when_no_text_names_a_people(self):
        self.assertEqual(who("Ondonti Warg Marauders", home="ondonti"), ("orcs", "Gundabad Orcs"))
        self.assertEqual(who("Crag Axemen", home="scros"), ("orcs", "Scros"))
        self.assertEqual(who("Mercenary Pikemen", home="europa"), ("europeans", "Europa"))
        self.assertEqual(who("Hell Guard", home="hell"), ("daemons", "Hell"))
        self.assertEqual(who("Goatmen Herd", home="forest"), ("beastmen", "Beastmen"))

    def test_a_people_in_the_name_beats_the_home_faction(self):
        self.assertEqual(who("Haradrim Archers", home="northmen"), ("easterlings", "Harad"))
        self.assertEqual(who("Dunland Horsemen", home="northmen"), ("northmen", "Dunland"))
        self.assertEqual(who("Swan Knights", home="eneidain"), ("eneidain", "Dol Amroth"))
        self.assertEqual(who("Moriquendi Shadows", home="thorns"), ("elves", "Moriquendi"))

    def test_fiefs_of_gondor(self):
        self.assertEqual(who("Axemen of Lossarnach", home="gondor", region="lebennin"), ("eneidain", "Lossarnach"))
        self.assertEqual(who("Lebennin Archers", home="gondor", region="lebennin"), ("eneidain", "Lebennin"))
        self.assertEqual(who("Gondor Infantry", home="gondor", region="gondor"), ("eneidain", "Gondor"))
        self.assertEqual(who("Master Rangers of Ithilien", home="gondor", region="gondor"), ("eneidain", "Ithilien"))

    def test_region_names_the_nation_when_the_name_does_not(self):
        self.assertEqual(who("Faolan Warriors", home="dunland", region="enedwaith"), ("northmen", "Enedwaith"))
        self.assertEqual(who("Thorn Riders", home="thorns", region="dorwinion"), ("northmen", "Thornland"))

    def test_words_inside_other_words_do_not_count(self):
        self.assertEqual(who("Harad Woodmanship Masters", home="harad"), ("easterlings", "Harad"))   # not "Woodman"
        self.assertEqual(who("Vale Guard", home="gondor"), ("eneidain", "Gondor"))        # not "Dale"

    def test_the_type_name_is_the_last_text_looked_at(self):
        self.assertEqual(who("Ondonti Arquebusiers", home="ondonti", type_="gun_snaga_arq"), ("orcs", "Snaga"))
        self.assertEqual(who("Gondor Cavalry Militia", home="eneidain", type_="Dol Amroth Knights"), ("eneidain", "Gondor"))


class TestArmour(unittest.TestCase):
    def test_share_is_the_rank_inside_the_faction(self):
        arm = {"a%d" % i: i for i in range(21)}
        sh = P.armour_shares(arm, {t: "gondor" for t in arm})
        self.assertEqual((sh["a0"], sh["a10"], sh["a20"]), (0.0, 0.5, 1.0))

    def test_same_armour_same_share(self):
        arm = {"a": 5, "b": 5, "c": 5, "d": 30, "e": 30, "f": 1, "g": 12, "h": 12, "i": 20}
        sh = P.armour_shares(arm, {t: "x" for t in arm})
        self.assertEqual((sh["a"], sh["d"], sh["g"]), (sh["b"], sh["e"], sh["h"]))
        self.assertEqual(sh["a"], sh["c"])

    def test_factions_are_ranked_apart(self):
        arm = {"low%d" % i: i for i in range(10)}
        arm.update({"high%d" % i: 50 + i for i in range(10)})
        sh = P.armour_shares(arm, {t: t[:3] for t in arm})
        self.assertEqual((sh["low0"], sh["high0"], sh["low9"], sh["high9"]), (0.0, 0.0, 1.0, 1.0))

    def test_a_handful_of_units_is_ranked_with_everyone(self):
        arm = {"big%d" % i: i * 3 for i in range(20)}
        arm.update({"lone": 57, "pair": 0})
        group = {t: "big" for t in arm}
        group.update({"lone": "tiny", "pair": "tiny"})
        sh = P.armour_shares(arm, group)
        self.assertGreater(sh["lone"], 0.94)
        self.assertEqual(sh["pair"], 0.0)

    def test_western_ladder(self):
        self.assertEqual([P.armour(x, 9) for x in (0.0, 0.2, 0.45, 0.7, 0.9, 1.0)],
                         ["none", "leather", "chainmail", "halfplate", "plate", "advplate"])

    def test_eastern_ladder_has_scale_and_lamellar(self):
        self.assertEqual([P.armour(x, 9, eastern=True) for x in (0.0, 0.2, 0.45, 0.6, 0.8, 1.0)],
                         ["none", "leather", "chainmail", "scaled", "lamellar", "plate"])

    def test_no_armour_number_is_no_armour(self):
        self.assertEqual(P.armour(0.9, 0), "none")

    def test_who_wears_the_eastern_ladder(self):
        self.assertTrue(P.eastern("easterlings", "Rhun"))
        self.assertTrue(P.eastern("europeans", "Tatar"))
        self.assertTrue(P.eastern("europeans", "Byzantine"))
        self.assertFalse(P.eastern("europeans", "French"))
        self.assertFalse(P.eastern("eneidain", "Gondor"))


class TestOtherTags(unittest.TestCase):
    def test_helmet_follows_the_armour(self):
        self.assertEqual([P.helmet(a) for a in ("none", "leather", "chainmail", "scaled", "lamellar", "halfplate",
                                                "plate", "advplate")],
                         ["none", "cap", "half", "half", "half", "full", "full", "advanced"])

    def test_social_from_tier(self):
        self.assertEqual(P.social("militia", "Town Watch"), "citizen")
        self.assertEqual(P.social("volunteer", "Volunteer Infantry"), "citizen")
        self.assertEqual(P.social("prof", "Gondor Infantry"), "soldier")
        self.assertEqual(P.social("elite", "Citadel Guard"), "soldier")
        self.assertEqual(P.social("elite", "Gondor Knights", cavalry=True), "noble")
        self.assertEqual(P.social("elite", "Dismounted Arnor Knights"), "noble")
        self.assertEqual(P.social("royal", "Fountain Guard"), "noble")

    def test_social_from_words_in_the_name(self):
        self.assertEqual(P.social("prof", "Mercenary Pikemen"), "sellsword")
        self.assertEqual(P.social("militia", "Rhudaur Thralls"), "slave")
        self.assertEqual(P.social("militia", "Levy Spearmen"), "peasant")
        self.assertEqual(P.social("militia", "Eriador Farmhand Pikemen"), "peasant")
        self.assertEqual(P.social("prof", "Eriador Ruffians"), "soldier")           # no "bravo" class any more

    def test_undead_are_slaves_whatever_the_tier(self):
        # as in the 2017 unit list: the skeletons are all "slave"
        self.assertEqual(P.social("militia", "Risen Peasants", species="undead"), "slave")
        self.assertEqual(P.social("elite", "Undead Black Knights", species="undead", cavalry=True), "slave")

    def test_orc_classes(self):
        # user 2026-12-08: "Snaga should be always slaves, but goblins should be professionals and their overseers /
        # big ones should be nation uruks and nobles, same ondonti similarly, snaga as slaves and pale orcs as the
        # elite"
        orc = lambda tier, name, nation, home: P.social(tier, name, species="orcs", nation=nation, home=home)
        self.assertEqual(orc("militia", "Goblin Snaga Band", "Snaga", "goblins"), "slave")
        self.assertEqual(orc("royal", "Crag Snaga Champions", "Snaga", "scros"), "slave")        # always
        self.assertEqual(orc("militia", "Orc Looters", "Mordor Orcs", "uruks"), "soldier")
        self.assertEqual(orc("prof", "Goblin Archers", "Goblins", "goblins"), "soldier")
        self.assertEqual(orc("elite", "Heavy Goblin Infantry", "Goblins", "goblins"), "soldier")
        self.assertEqual(orc("royal", "Goblin Mountain Spears", "Goblins", "goblins"), "noble")
        self.assertEqual(orc("prof", "Goblin Overseers", "Uruks", "goblins"), "noble")            # the big ones
        self.assertEqual(orc("prof", "Ondonti Pale Orcs", "Pale Orcs", "ondonti"), "noble")
        self.assertEqual(orc("prof", "Ondonti Snow-Orc Spears", "Snow Orcs", "ondonti"), "soldier")

    def test_in_the_uruks_own_faction_an_uruk_is_rank_and_file(self):
        self.assertEqual(P.social("prof", "Uruk Band", species="orcs", nation="Uruks", home="uruks"), "soldier")
        self.assertEqual(P.social("royal", "Uruk Chosen", species="orcs", nation="Uruks", home="uruks"), "noble")

    def test_monsters_are_slaves(self):
        self.assertEqual(P.social("royal", "Goblin Trolls", species="orcs"), "slave")
        self.assertEqual(P.social("elite", "Crag Mountain Trolls", species="dwarves"), "slave")
        self.assertEqual(P.social("royal", "Angmar Snow Trolls", species="northmen"), "slave")
        self.assertEqual(P.social("elite", "Harad Troll-man Hunters", species="easterlings"), "soldier")   # men

    def test_whose_militia_are_peasants(self):
        # the user's picks, 2026-12-08: Dale, Dunland, Anduin, Harad and Europa militia = peasants
        self.assertEqual(P.social("militia", "Dale Militia Spearmen", species="northmen"), "peasant")
        self.assertEqual(P.social("militia", "Haradrim Spearmen", species="easterlings"), "peasant")
        self.assertEqual(P.social("militia", "Town Crossbowmen", species="europeans", home="europa"), "peasant")
        self.assertEqual(P.social("militia", "Imperial Archers", species="europeans", home="imperium"), "citizen")
        self.assertEqual(P.social("militia", "Arnor Militia", species="eneidain"), "citizen")
        self.assertEqual(P.social("prof", "Dale Professional Axemen", species="northmen"), "soldier")

    def train(self, tier, name, species=""):
        return P.training_kind(tier, name, species), P.training_level(tier, name, species)

    def test_militia_of_eneidain_and_dwarves_are_trained(self):
        # the user's picks, 2026-12-08: Adunaim, Arnor, Dol Amroth militia and the dwarven ones = "professional" level
        self.assertEqual(self.train("militia", "Arnor Militia", "eneidain"), ("militia", "professional"))
        self.assertEqual(self.train("militia", "Altishar Travellers", "dwarves"), ("militia", "professional"))
        self.assertEqual(self.train("militia", "Dale Militia Spearmen", "northmen"), ("militia", "recruit"))
        self.assertEqual(self.train("militia", "Gondor Levy Swordsmen", "eneidain"), ("none", "none"))

    def test_undead_are_militia_of_various_levels(self):
        # user 2026-12-08: "all undead are slave with militia training of various levels. They're brainless,
        # reanimated golems after all."
        self.assertEqual(self.train("militia", "Risen Peasants", "undead"), ("militia", "recruit"))
        self.assertEqual(self.train("prof", "Undead Spears", "undead"), ("militia", "professional"))
        self.assertEqual(self.train("elite", "Undead Grave Guard", "undead"), ("militia", "veteran"))
        self.assertEqual(self.train("royal", "Undead Wight Guard", "undead"), ("militia", "elite"))

    def test_training_from_tier(self):
        self.assertEqual(self.train("volunteer", "Volunteer Infantry"), ("militia", "recruit"))
        self.assertEqual(self.train("militia", "Town Militia"), ("militia", "recruit"))
        self.assertEqual(self.train("prof", "Gondor Infantry"), ("professional", "professional"))
        self.assertEqual(self.train("elite", "Gondor Knights"), ("professional", "veteran"))
        self.assertEqual(self.train("royal", "Royal Knights"), ("oldguard", "elite"))

    def test_elite_guards_are_old_guard(self):
        self.assertEqual(self.train("elite", "Gondor Citadel Guard"), ("oldguard", "veteran"))
        self.assertEqual(self.train("elite", "Lossarnach Household Guard"), ("oldguard", "veteran"))
        self.assertEqual(self.train("prof", "Gondor City Guards"), ("professional", "professional"))
        self.assertEqual(self.train("militia", "Dale Militia Watchmen"), ("militia", "recruit"))

    def test_training_from_words_in_the_name(self):
        self.assertEqual(self.train("militia", "Levy Spearmen"), ("none", "none"))
        self.assertEqual(self.train("militia", "Rhudaur Thralls"), ("none", "none"))
        self.assertEqual(self.train("prof", "Gondor Veterans"), ("professional", "veteran"))
        self.assertEqual(self.train("militia", "Sejm Levy Veterans"), ("militia", "veteran"))
        self.assertEqual(self.train("prof", "Arnor Volunteers"), ("professional", "recruit"))

    def test_trolls_and_their_like_are_a_nation_of_their_own(self):
        # the user's picks, 2026-12-08: Goblin Trolls, Armored Trolls, Minotaurs, Daedroths = "Big Beast", species kept
        self.assertEqual(who("Uruk Mountain Trolls", home="uruks"), ("orcs", "Big Beast"))
        self.assertEqual(who("Minotaurs", home="forest"), ("beastmen", "Big Beast"))
        self.assertEqual(who("Harad Troll-man Champions", home="harad"), ("easterlings", "Big Dudes"))
        self.assertEqual(who("Uruk Troll-Slayers", home="uruks"), ("orcs", "Uruks"))

    def test_homeland_learned_from_the_filled_units(self):
        filled = [("gondor", "Gondor", "hills")] * 6 + [("gondor", "Gondor", "grasslands")] + \
                 [("gondor", "Lebennin", "riverside")] * 3
        learned = P.learn_homeland(filled)
        self.assertEqual(P.homeland("Gondor", "gondor", learned), "hills")            # most Gondor units
        self.assertEqual(P.homeland("Gondor", "eneidain", learned), "hills")          # the nation, whoever fields it
        self.assertEqual(P.homeland("Lebennin", "gondor", learned), "riverside")
        self.assertEqual(P.homeland("Pelargir", "gondor", learned), "coast")          # the table knows this nation
        self.assertEqual(P.homeland("Nobody Knows", "gondor", learned), "hills")      # 6 of the faction's 10

    def test_a_split_or_a_handful_teaches_nothing(self):
        learned = P.learn_homeland([("rohan", "Rohan", "hills")] * 2 + [("dale", "Dale", "hills")] * 3
                                   + [("dale", "Dale", "coast")] * 3)
        self.assertEqual(P.homeland("Rohan", "rohan", learned), "grasslands")         # two units are not enough
        self.assertEqual(P.homeland("Dale", "dale", learned), "riverside")            # half and half

    def test_orcs_and_beasts_live_where_their_faction_starts(self):
        # user 2026-12-08: "Goblins start in INDIA and that's grasslands. SCROS start in the mountains ... Ondonti
        # orcs start in the steppes" - our map, not Tolkien's: an orc people or a troll is at home where its faction is
        learned = P.learn_homeland([("goblins", "Uruks", "grasslands")] * 5 + [("goblins", "Snaga", "grasslands")] * 5)
        self.assertEqual(P.homeland("Uruks", "goblins", learned, by_faction=True), "grasslands")
        self.assertEqual(P.homeland("Uruks", "uruks", learned, by_faction=True), "forest")       # north-east America
        self.assertEqual(P.homeland("Snaga", "scros", learned, by_faction=True), "mountains")
        self.assertEqual(P.homeland("Gundabad Orcs", "ondonti", by_faction=True), "steppes")
        self.assertEqual(P.homeland("Pale Orcs", "ondonti", by_faction=True), "steppes")
        self.assertEqual(P.homeland("Yrch", "yrch", by_faction=True), "riverside")               # the Mississippi
        self.assertEqual(P.homeland("Big Beast", "duergar", by_faction=True), "mountains")
        self.assertEqual(P.homeland("Goblins", "goblins", by_faction=True), "grasslands")        # India

    def test_the_users_word_on_a_faction_beats_what_was_learned(self):
        # three Ondonti units were filled with my old "mountains" guess left unclicked: that is not the user's word
        learned = P.learn_homeland([("ondonti", "Gundabad Orcs", "mountains")] * 3)
        self.assertEqual(P.homeland("Gundabad Orcs", "ondonti", learned, by_faction=True), "steppes")
        self.assertEqual(P.homeland("Snaga", "scros", P.learn_homeland([("scros", "Snaga", "hills")] * 3),
                                    by_faction=True), "mountains")

    def test_homeland_by_nation_then_faction(self):
        self.assertEqual(P.homeland("Dol Amroth", "gondor"), "coast")
        self.assertEqual(P.homeland("Rohan", "rohan"), "grasslands")
        self.assertEqual(P.homeland("Nobody Knows", "norgebor"), "mountains")
        self.assertEqual(P.homeland("Tatar", "europa"), "steppes")
        self.assertEqual(P.homeland("Nobody Knows", "europa"), "rural")


RUNS = [{"idx": 0, "model": "Spearmen"}, {"idx": 2, "model": "spearmen_ug1"}]


class TestLooks(unittest.TestCase):
    """armour and helmet per armour-level model: from a model the user tagged, else from Claude's look at it"""

    def test_a_model_the_user_tagged(self):
        tags, unsure = P.looks(RUNS, {"spearmen": ("chainmail", "half")}, {})
        self.assertEqual((tags, unsure), ({"armour": "chainmail", "helmet": "half"}, []))

    def test_a_model_claude_looked_at(self):
        seen = {"spearmen": {"armour": "leather", "helmet": "cap"},
                "spearmen_ug1": {"armour": "scaled", "helmet": "half", "unsure": True}}
        tags, unsure = P.looks(RUNS, {}, seen)
        self.assertEqual(tags, {"armour": "leather", "helmet": "cap", "armour@2": "scaled", "helmet@2": "half"})
        self.assertEqual(unsure, ["armour@2", "helmet@2"])

    def test_the_users_tag_beats_claudes_look(self):
        tags, _ = P.looks(RUNS, {"spearmen": ("plate", "full")}, {"spearmen": {"armour": "leather", "helmet": "cap"}})
        self.assertEqual(tags, {"armour": "plate", "helmet": "full"})

    def test_an_upgrade_is_never_worse_than_the_level_before(self):
        # of the 258 upgrades the user filled, one went down: a lower reading of a later model is a misreading
        seen = {"spearmen": {"armour": "lamellar", "helmet": "full"},
                "spearmen_ug1": {"armour": "chainmail", "helmet": "half"}}
        tags, unsure = P.looks(RUNS, {}, seen)
        self.assertEqual(tags, {"armour": "lamellar", "helmet": "full", "armour@2": "halfplate", "helmet@2": "full"})
        self.assertEqual(unsure, ["armour@2", "helmet@2"])

    def test_an_upgrade_that_looks_the_same_steps_up_the_armour_ladder(self):
        # 224 of the 258 upgrades the user filled went up the armour ladder; helmets stayed as often as they rose
        seen = {"spearmen": {"armour": "chainmail", "helmet": "half"},
                "spearmen_ug1": {"armour": "chainmail", "helmet": "half"}}
        tags, unsure = P.looks(RUNS, {}, seen)
        self.assertEqual(tags, {"armour": "chainmail", "helmet": "half", "armour@2": "scaled", "helmet@2": "half"})
        self.assertEqual(unsure, ["armour@2", "helmet@2"])

    def test_an_upgrade_of_the_best_armour_stays_the_best(self):
        seen = {"spearmen": {"armour": "advplate", "helmet": "advanced"},
                "spearmen_ug1": {"armour": "advplate", "helmet": "advanced"}}
        tags, _ = P.looks(RUNS, {}, seen)
        self.assertEqual((tags["armour@2"], tags["helmet@2"]), ("advplate", "advanced"))

    def test_an_upgrade_that_looks_better_is_left_alone(self):
        seen = {"spearmen": {"armour": "leather", "helmet": "cap"},
                "spearmen_ug1": {"armour": "halfplate", "helmet": "full"}}
        self.assertEqual(P.looks(RUNS, {}, seen)[1], [])

    def test_the_users_tag_on_an_upgrade_is_never_lifted(self):
        tags, unsure = P.looks(RUNS, {"spearmen_ug1": ("chainmail", "half")},
                               {"spearmen": {"armour": "lamellar", "helmet": "full"}})
        self.assertEqual((tags["armour@2"], tags["helmet@2"], unsure), ("chainmail", "half", []))

    def test_a_model_nobody_looked_at_gets_nothing(self):
        self.assertEqual(P.looks(RUNS, {}, {}), ({}, []))

    def test_models_the_user_tagged(self):
        filled = [  # (runs, the unit's tags, the groups the user clicked)
            (RUNS, {"armour": "chainmail", "helmet": "half", "armour@2": "halfplate", "helmet@2": "full"}, {"armour"}),
            ([{"idx": 0, "model": "SPEARMEN"}], {"armour": "leather", "helmet": "half"}, set()),
            ([{"idx": 0, "model": "spearmen_ug1"}], {"armour": "plate", "helmet": "full"}, {"armour", "helmet"}),
        ]
        learned = P.learn_models(filled)
        self.assertEqual(learned["spearmen"], ("chainmail", "half"))        # a click beats an unclicked guess
        self.assertEqual(learned["spearmen_ug1"], ("plate", "full"))


class TestFreeze(unittest.TestCase):
    def test_a_unit_the_user_filled_keeps_the_guesses_it_was_filled_against(self):
        new = {"a": {"armour": "plate"}, "b": {"armour": "plate"}, "c": {"armour": "plate"}}
        old = {"a": {"armour": "leather"}, "b": {"armour": "leather"}}
        self.assertEqual(P.freeze(new, old, {"a", "c"}),
                         {"a": {"armour": "leather"}, "b": {"armour": "plate"}, "c": {"armour": "plate"}})


class TestRulings(unittest.TestCase):
    def test_the_units_of_rath_are_a_nation(self):
        # user 2026-12-08: "bows of rath are huge motherfuckers that should be noble/ elite and the rest are actually
        # snaga", then "let's call them Rath, you know as in * of Rath?" - whatever their descriptions say
        long = "Snaga archers follow them; the snaga fear the Bows of Rath, orcs of Moria."
        # ... and "Iron Axes, Iron Bersekrs and Iron Javelin Thrwoers will also be Rath"
        for name in ("Bows of Rath", "Swords of Rath", "Spears of Rath", "Iron Axes", "Iron Berserkers",
                     "Iron Javelin Throwers"):
            species, nation, _ = P.people(name, long=long, home="scros")
            self.assertEqual((species, nation), ("orcs", "Rath"), name)
            # the big ones of a faction are its nobles (as the goblins' Uruks and the Ondonti's Pale Orcs)
            self.assertEqual(P.social("elite", name, species="orcs", nation=nation, home="scros"), "noble")
        self.assertEqual(P.people("Crag Axemen", long=long, home="scros")[1], "Snaga")

    def test_rath_is_read_from_the_name_only(self):
        # every Scros description speaks "of Rath"; Crag Axemen and Crag Spearmen are Snaga (user 2026-12-08)
        long = "The snaga of Rath march with the spears of Rath and the lords of Rath."
        self.assertEqual(P.people("Crag Spearmen", long=long, home="scros")[1], "Snaga")

    def test_rath_warg_warriors_are_snaga(self):
        # user 2026-12-08: "Rath Warg Warriors are snaga"
        species, nation, _ = P.people("Rath Warg Warriors", long="Orcs of Moria on wargs.", home="scros")
        self.assertEqual((species, nation), ("orcs", "Snaga"))
        self.assertEqual(P.social("prof", "Rath Warg Warriors", species="orcs", nation=nation, home="scros"), "slave")
        self.assertEqual(P.people("Rhun Dragon-Wrath Guardians", home="rhun")[1], "Rhun")     # no "of Rath" in it

    def test_protectorate_light_medium_heavy(self):
        # user 2026-12-08: "for protectorates let's make it so LIGHT are peasant militia, medium are soldier
        # professional and heavy are noble professional"
        self.assertEqual(P.protectorate_weight("Serbian Light Spears"), ("peasant", "militia"))
        self.assertEqual(P.protectorate_weight("Serbian Medium Halberds"), ("soldier", "professional"))
        self.assertEqual(P.protectorate_weight("Byzantine Heavy Archers"), ("noble", "professional"))
        self.assertEqual(P.protectorate_weight("Volga Bulgar LIGHT Horse"), ("peasant", "militia"))
        self.assertIsNone(P.protectorate_weight("Scottish Pikes"))
        self.assertIsNone(P.protectorate_weight("Lightning Guard"))              # whole words only

    def test_crag_ravagers_are_snaga(self):
        # user 2026-12-08: "yes crag ravagers are snaga" (the type is me_blue_crag_goblin_dual, the model a goblin's)
        species, nation, _ = P.people("Crag Ravagers", home="scros")
        self.assertEqual((species, nation), ("orcs", "Snaga"))
        self.assertEqual(P.social("prof", "Crag Ravagers", species="orcs", nation=nation, home="scros"), "slave")

    def test_snaga_are_slaves_on_the_units_the_user_filled_too(self):
        # user 2026-12-08: "Snaga should be always slaves"; the user clicked nation Snaga on Crag Ravagers and the
        # frozen class stayed "soldier"
        orc = lambda nation, social: {"nation": nation, "social": social, "species": "orcs"}
        new = {"by rule": orc("Snaga", "slave"), "by pick": orc("Goblins", "soldier"), "other pick": orc("Snaga", "slave")}
        frozen = {"by rule": orc("Goblins", "soldier"), "by pick": orc("Goblins", "soldier"),
                  "other pick": orc("Scros", "soldier")}
        out = P.ruled(frozen, new, {}, picked={"by pick": {"nation": "Snaga"}, "other pick": {"nation": "Rath"}})
        self.assertEqual(out["by rule"], orc("Snaga", "slave"))            # the guess follows the ruling
        self.assertEqual(out["by pick"], orc("Goblins", "slave"))          # the pick shows Snaga: a slave
        self.assertEqual(out["other pick"], orc("Scros", "soldier"))       # picked as another people: left alone
        self.assertEqual(P.ruled(frozen, new, {})["by pick"], orc("Goblins", "soldier"))

    def test_every_troll_is_a_big_beast_on_the_units_the_user_filled_too(self):
        # user 2026-12-08: "All trolls are big beasts"; the Duergar and Angmar trolls were filled with the faction's
        # nation left unclicked
        new = {"crag trolls": {"nation": "Big Beast", "armour": "plate"}, "b": {"nation": "Dale", "armour": "plate"}}
        old = {"crag trolls": {"nation": "Duergar", "armour": "leather"}, "b": {"nation": "Rohan", "armour": "none"}}
        frozen = P.freeze(new, old, {"crag trolls", "b"})
        self.assertEqual(P.ruled(frozen, new, {"Crag Trolls": "monster", "B": "name"}),
                         {"crag trolls": {"nation": "Big Beast", "armour": "leather"},
                          "b": {"nation": "Rohan", "armour": "none"}})

    def test_an_orc_factions_home_reaches_the_units_the_user_filled_too(self):
        # user 2026-12-08: "Ondonti orcs start in the steppes"
        new = {"pale orcs": {"species": "orcs", "homeland": "steppes", "armour": "plate"},
               "uruk band": {"species": "orcs", "homeland": "forest", "armour": "plate"},
               "remnant": {"species": "northmen", "homeland": "steppes", "armour": "plate"}}
        old = {t: {"species": tags["species"], "homeland": "mountains", "armour": "none"} for t, tags in new.items()}
        out = P.ruled(P.freeze(new, old, set(new)), new, {},
                      {"pale orcs": "ondonti", "uruk band": "uruks", "remnant": "ondonti"})
        self.assertEqual([out[t]["homeland"] for t in ("pale orcs", "uruk band", "remnant")],
                         ["steppes", "mountains", "mountains"])       # the Uruks' home is my reading, not a ruling
        self.assertEqual(out["pale orcs"]["armour"], "none")

    def test_troll_men_are_not_trolls(self):
        new = {"war beasts": {"nation": "Big Dudes"}}
        frozen = P.freeze(new, {"war beasts": {"nation": "Harad"}}, {"war beasts"})
        self.assertEqual(P.ruled(frozen, new, {"War Beasts": "monster"}), {"war beasts": {"nation": "Harad"}})

    def test_regional_militia_class_from_what_they_wear(self):
        # a first guess for the user's manual pass: "some of them are very peasant-like, other are citizen-like and
        # other yet might be just weak soldiers"
        self.assertEqual([P.militia_by_armour(a) for a in ("none", "leather", "chainmail", "lamellar")],
                         ["peasant", "citizen", "soldier", "soldier"])


class TestLive(unittest.TestCase):
    """the guesses for the installed mod"""

    @classmethod
    def setUpClass(cls):
        cls.out = P.build_live()
        cls.units = cls.out["units"]

    def test_every_listed_unit_has_every_tag(self):
        self.assertGreater(len(self.units), 1900)
        for t, tags in self.units.items():
            self.assertEqual(sorted(g for g in tags if "@" not in g), sorted(P.GROUPS), t)
            self.assertTrue(all(tags.values()), (t, tags))
        self.assertEqual(self.out["source"], "SS6.3")

    def test_keys_are_lower_case_types(self):
        self.assertIn("gondor infantry", self.units)
        self.assertTrue(all(t == t.lower() for t in self.units))

    def test_units_marked_for_deletion_are_left_out(self):
        # the viewer's marks are emptied whenever a comment batch applies them (batch 5, 2026-12-08), so one live
        # unit is marked here on top of whatever is marked today
        from tier_rebalance import table as T
        real = T.load_marks
        self.assertIn("gondor infantry", self.units)
        T.load_marks = lambda: set(real()) | {"Gondor Infantry"}
        try:
            units = P.build_live()["units"]
        finally:
            T.load_marks = real
        self.assertNotIn("gondor infantry", units)
        self.assertFalse({m.lower() for m in real()} & set(self.units))

    def test_ships_are_left_out(self):
        self.assertNotIn("pirate ship", self.units)
        self.assertIn("gondor trebuchet", self.units)          # siege crews do get tags

    def test_known_units(self):
        g = self.units["gondor infantry"]
        self.assertEqual((g["species"], g["nation"]), ("eneidain", "Gondor"))
        p = self.units["me_pale_uruks"]
        self.assertEqual((p["species"], p["nation"]), ("orcs", "Pale Orcs"))
        o = self.units["ord_templar_knights"]
        self.assertEqual((o["species"], o["nation"], o["social"], o["kind"], o["level"]),
                         ("commonwealth", "Knightly Orders", "noble", "professional", "veteran"))

    def test_unsure_guesses_name_real_rows(self):
        for t, groups in self.out["unsure"].items():
            self.assertIn(t, self.units)
            self.assertTrue(groups and set(groups) <= set(self.units[t]), (t, groups))

    def test_every_value_is_one_the_viewer_offers(self):
        path = os.path.join(P.TOOLKIT, "unitlib", "marks.py")
        if not os.path.exists(path):
            self.skipTest("the unit viewer is not installed")
        if P.TOOLKIT not in sys.path:
            sys.path.insert(0, P.TOOLKIT)
        from unitlib import marks
        self.assertEqual([g for g, _l, _v in marks.TAG_GROUPS], list(P.GROUPS))
        for t, tags in self.units.items():
            for group, value in tags.items():
                self.assertEqual(marks.clean_tag(group, value), (group, value), t)

    def test_units_the_user_filled_keep_their_guesses(self):
        import json
        path = os.path.join(P.TOOLKIT, "config", "tags.json")
        if not (os.path.exists(path) and os.path.exists(P.OUT)):
            self.skipTest("no picks yet")
        with open(path, encoding="utf-8") as f:
            picked = {t["type"].lower() for t in json.load(f)["tags"]}
        with open(P.OUT, encoding="utf-8") as f:
            old = json.load(f)["units"]
        kept = picked & set(old) & set(self.units)          # (a unit marked for deletion since is left out)
        self.assertGreater(len(kept), 500)
        clicks = P._clicks()
        for t in kept:
            ruled = {"nation": "Big Beast"} if self.units[t]["nation"] == "Big Beast" else {}     # see TestRulings
            if self.units[t]["species"] == "orcs":
                ruled["homeland"] = self.units[t]["homeland"]
            if (clicks.get(t, {}).get("nation") or self.units[t]["nation"]) == "Snaga":            # always slaves
                ruled["social"] = "slave"
                if self.units[t]["nation"] == "Snaga":
                    ruled["nation"] = "Snaga"
            # a pick the user has set since the file was written, which the guess now repeats (Frostborn Bear Riders, 12-14)
            ruled.update({g: v for g, v in clicks.get(t, {}).items() if g in old[t] and self.units[t].get(g) == v})
            self.assertEqual({g: v for g, v in self.units[t].items() if g in old[t]}, dict(old[t], **ruled), t)
            self.assertNotIn(t, self.out["unsure"])

    def test_regional_europa_militia_want_a_manual_pass(self):
        # (the ones named Light / Medium / Heavy were settled by the user's ruling of 2026-12-08 and are not flagged)
        flagged = [t for t, groups in self.out["unsure"].items() if "social" in groups]
        self.assertGreater(len(flagged), 40)
        for t in flagged:
            self.assertNotRegex(t, r"\b(light|medium|heavy)\b", t)
            self.assertEqual((self.units[t]["species"], self.units[t]["kind"]), ("europeans", "militia"), t)
        self.assertEqual({self.units[t]["social"] for t in flagged}, {"peasant", "citizen", "soldier"})

    def test_protectorate_units_follow_their_weight(self):
        # user 2026-12-08: "for protectorates ... LIGHT are peasant militia, medium are soldier professional and
        # heavy are noble professional" (the regional nations' units, whoever fields them)
        want = {"serbian light spears": ("peasant", "militia"), "hungarian light spears": ("peasant", "militia"),
                "serbian medium halberds": ("soldier", "professional"),
                "serbian heavy lancers": ("noble", "professional"), "albanian heavy archers": ("noble", "professional")}
        for t, pair in want.items():
            self.assertEqual((self.units[t]["social"], self.units[t]["kind"]), pair, t)
            self.assertNotIn("social", self.out["unsure"].get(t, []), t)        # ruled: no manual pass
        # not protectorates: the Legion, the orders, the factions' own units
        self.assertEqual(self.units["northmen light cavalry"]["social"], "soldier")
        legion = [t for t in self.units if "legion light cavalry" in t]
        self.assertGreater(len(legion), 8)
        self.assertEqual({self.units[t]["social"] for t in legion}, {"citizen", "soldier", "noble"})

    def test_crag_ravagers_are_snaga_in_the_installed_mod(self):
        # user 2026-12-08: "yes crag ravagers are snaga"
        tags = self.units["me_blue_crag_goblin_dual"]
        self.assertEqual((tags["nation"], tags["social"]), ("Snaga", "slave"))

    def test_unfilled_snaga_are_slaves_and_unfilled_undead_militia(self):
        filled = set(P._clicks())
        for t, tags in self.units.items():
            if t in filled:
                continue
            if tags["nation"] == "Snaga":
                self.assertEqual(tags["social"], "slave", t)
            if tags["species"] == "undead":
                # user 2026-12-13: the risen have "no militia training", the undead elves' royal units are nobles
                ruled = {**dict.fromkeys(("orc_skeletons", "risen_elf_swords", "risen_elf_riders"), ("slave", "none")),
                         **dict.fromkeys(("qt_foot_knights", "brightwing_vindicators", "icebound_wraiths"), ("noble", "professional"))}
                self.assertEqual((tags["social"], tags["kind"]), ruled.get(t, ("slave", "militia")), t)

    def test_filled_units_carry_the_guess_of_every_upgrade_level(self):
        # the rows the user left unclicked on a unit they filled were accepted as shown: they are written down, so
        # a later change of the upgrade rule cannot move them
        self.assertEqual({g for g in self.units["sea-ward footmen"] if "@" in g}, {"armour@1", "helmet@1"})
        self.assertEqual({g for g in self.units["gondor infantry"] if "@" in g},
                         {"armour@1", "helmet@1", "armour@2", "helmet@2", "armour@3", "helmet@3"})


class TestHordeSplitTags(unittest.TestCase):
    def test_horde_split_table_beats_the_guesses_and_clears_unsure(self):
        out, unsure = P.horde_ruled({"bt_saurus": {"armour": "none"}, "gor herd": {"armour": "leather"}},
                                    {"bt_saurus": ["armour"], "gor herd": ["helmet"]})
        self.assertEqual(out["bt_saurus"]["armour"], "chainmail")
        self.assertEqual(out["gor herd"], {"armour": "leather"})
        self.assertNotIn("bt_saurus", unsure)
        self.assertEqual(unsure["gor herd"], ["helmet"])


if __name__ == "__main__":
    unittest.main()
