"""Tests for horde_split (docs/superpowers/plans/2026-12-11-horde-split.md). Run from _session_tools:
python -m unittest tests.test_horde_split"""
import os, re, sys, unittest, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from horde_split import common as C
from horde_split import areas as A

SPEC_COUNTS = {"forest": 76, "ratswarm": 91, "ratclans": 45, "marshkin": 21, "lizards": 26, "saurians": 27,
               "undead": 53, "ironbound": 43, "marshknights": 29, "drowned": 25, "cairndead": 16, "deadelves": 10}


class AreasTest(unittest.TestCase):
    def test_twelve_factions_cover_every_evil_province_once(self):
        a = A.load()
        self.assertEqual(len(a), 462)
        self.assertEqual(set(a.values()), set(C.FACTIONS))

    def test_counts_match_the_spec_table(self):
        c = collections.Counter(A.load().values())
        for f, n in SPEC_COUNTS.items():
            self.assertLessEqual(abs(c[f] - n), 3, f)

    def test_kind_matches_the_old_owner(self):
        old = A.old_owner()
        for prov, f in A.load().items():
            self.assertEqual(C.FACTIONS[f]["template"], old[prov], prov)


class FactionTableTest(unittest.TestCase):
    def test_hordes_are_the_seven_small_ones(self):
        self.assertEqual({f for f, v in C.FACTIONS.items() if v["horde"]},
                         {"marshkin", "lizards", "saurians", "marshknights", "drowned", "cairndead", "deadelves"})

    def test_shown_names_avoid_borrowed_words(self):
        for f, v in C.FACTIONS.items():
            for w in C.BANNED_WORDS:
                self.assertNotIn(w.lower(), v["name"].lower(), f)


from horde_split import factions as F


class FactionsAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig = F.original_texts()
        cls.out = F.plan(cls.orig)

    def test_every_new_id_lands_in_every_faction_file(self):
        for k, t in self.out.items():
            if k == "ex":
                continue
            for f in C.NEW:
                if re.search(r"\b%s\b" % C.FACTIONS[f]["template"], self.orig[k]):
                    self.assertRegex(t, r"\b%s\b" % f, f"{k}: {f}")

    def test_plan_is_idempotent(self):
        again = F.plan(self.out)
        for k in self.out:
            self.assertEqual(again[k], self.out[k], k)

    def test_remove_gives_back_the_original_text(self):
        back = F.unplan(self.out)
        for k in self.orig:
            self.assertEqual(back[k], self.orig[k], k)

    def test_no_horde_lines_in_landed_factions(self):
        smf = self.out["smf"]
        for f in C.NEW:
            self.assertNotIn("horde_min_units", F.smf_block(smf, f), f)

    def test_dead_factions_get_the_undead_prebattle_speeches(self):
        # review M7: the speech blocks keyed on the enemy faction existed only for undead
        pre = self.out["pre"]
        for rel in ("Hates", "Neutral"):
            n = len(re.findall(r"(?m)^[ \t]*relationship %s undead\s*$" % rel, pre))
            self.assertGreater(n, 0)
            for f in C.NEW:
                if C.FACTIONS[f]["kind"] == "dead":
                    self.assertEqual(len(re.findall(r"(?m)^[ \t]*relationship %s %s\s*$" % (rel, f), pre)), n, f)

    GOAT = ("Bray-Shaman", "Beastlord", "Warherd", "Crowfather", "Shadowgave", "Gor is", "Beastmen")

    def _goat_lines(self, exp):
        out = []
        for f in ("ratswarm", "ratclans", "marshkin", "lizards", "saurians"):
            for m in re.finditer(r"(?m)^\{(?:EMT_)?%s(?:_[^}]*)?\}([^\r\n]*)" % f.upper(), exp):
                out += [m.group(0) for w in self.GOAT if w in m.group(1)]
        return out

    def test_new_beasts_carry_no_goat_titles(self):
        self.assertEqual(self._goat_lines(self.out["exp"]), [])

    def test_plan_retitles_the_live_text(self):
        live = {k: C.rd(p) for k, p in F.FILES.items()}
        self.assertEqual(self._goat_lines(F.plan(live)["exp"]), [])

    def test_shown_name_key_is_the_new_name(self):
        exp = self.out["exp"]
        self.assertIn("{RATSWARM}Gnawing Swarm", exp)
        self.assertIn("{UNDEAD}Dead Kings of the Sands", exp)
        self.assertIn("{FOREST}Forest Herds", exp)


from horde_split import strat as S


class StratAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig = S.original_text()
        cls.out = S.plan(cls.orig)

    def test_unplan_of_the_live_file_has_one_leader_and_one_heir_each(self):
        back = S.unplan(U.C.rd(S.PATH))
        for t in ("forest", "undead"):
            chars = S.characters(back, t)
            self.assertEqual(sum(", leader," in c for c in chars), 1, t)
            self.assertEqual(sum(", heir," in c for c in chars), 1, t)

    def test_unplan_puts_every_character_back_as_it_was(self):
        back = S.unplan(U.C.rd(S.PATH))
        for t in ("forest", "undead"):
            items = lambda txt: [[l.rstrip("\r") for l in it[1] if l.strip()] for it in S._faction_items(txt, t)
                                 if it[0] in ("character", "gencharacter")]
            was, now = items(self.orig), items(back)
            self.assertGreater(len(was), 1, t)
            self.assertEqual(now, was, t)

    def test_every_evil_region_sits_in_its_new_faction(self):
        own = S.region_owners(self.out)
        for prov, f in A.load().items():
            self.assertEqual(own[prov], f, prov)

    def test_living_regions_untouched(self):
        a, b = S.region_owners(self.orig), S.region_owners(self.out)
        for prov, f in a.items():
            if f not in ("forest", "undead"):
                self.assertEqual(b[prov], f, prov)

    def test_each_faction_has_one_leader_and_one_heir(self):
        for f in C.FACTIONS:
            chars = S.characters(self.out, f)
            self.assertEqual(sum(1 for c in chars if ", leader," in c), 1, f)
            self.assertEqual(sum(1 for c in chars if ", heir," in c), 1, f)

    def test_relatives_name_only_their_own_faction(self):
        for f in C.FACTIONS:
            names = {c.split("\t")[1].split(",")[0].strip() for c in S.characters(self.out, f)}
            names |= set(S.records(self.out, f))
            for rel in S.relatives(self.out, f):
                for n in rel:
                    self.assertIn(n, names, f"{f}: {rel}")

    def test_heir_is_the_leaders_child(self):
        # the engine refuses an heir outside the family tree ("set as faction heir but is not in the family tree")
        for text in (self.out, S.plan(C.rd(S.PATH))):
            for f in C.FACTIONS:
                chars = S.characters(text, f)
                lead = next(c for c in chars if ", leader," in c)
                heir = next(c for c in chars if ", heir," in c)
                ln, hn = (c.split("\t")[1].split(",")[0].strip() for c in (lead, heir))
                self.assertTrue(any(r[0] == ln and hn in r[2:] for r in S.relatives(text, f)), f"{f}: {ln} / {hn}")
                age = lambda c: int(re.search(r"age (\d+)", c).group(1))
                self.assertGreaterEqual(age(lead) - age(heir), 15, f)   # the original forest pair is 45/30

    def test_no_two_armies_in_one_settlement(self):
        # engine: "trying to place an army into an already garrisoned settlement"
        for text in (self.out, S.plan(C.rd(S.PATH))):
            for f in C.FACTIONS:
                towns = {S.settlement_tile(S._region(it)) for it in S._faction_items(text, f) if it[0] == "settlement"}
                at = [tuple(int(v) for v in re.search(r"x (\d+), y (\d+)", c).groups()) for c in S.characters(text, f)]
                inside = [t for t in at if t in towns]
                self.assertEqual(len(inside), len(set(inside)), f)

    def test_unplan_drops_the_generated_family(self):
        back = S.unplan(self.out)
        self.assertNotIn(S.GEN, back)

    def test_new_factions_are_nonplayable(self):
        lst = S.nonplayable(self.out)
        for f in C.NEW:
            self.assertIn(f, lst)

    def test_plan_is_idempotent(self):
        self.assertEqual(S.plan(self.out), self.out)

    def test_unplan_gives_back_the_old_owners(self):
        back = S.unplan(self.out)
        self.assertEqual(S.region_owners(back), S.region_owners(self.orig))
        self.assertNotIn("faction\tratswarm", back)


from horde_split import units as U


class UnitsAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edu0, cls.edb0 = U._orig(U.EDU), U._orig(U.EDB)
        cls.edu, cls.edb = U.plan_edu(cls.edu0), U.plan_edb(cls.edb0)

    def test_round_trip_edu(self):
        self.assertEqual(U.unplan_edu(self.edu), self.edu0)

    def test_round_trip_edb(self):
        self.assertEqual(U.unplan_edb(self.edb), self.edb0)

    def test_family_units_belong_to_their_family_only(self):
        own = U.edu_owners(self.edu)
        self.assertEqual([x for x in own["bt_clanrats"] if x in C.FACTIONS], ["ratclans"])
        self.assertEqual([x for x in own["Wreck Men o Bones"] if x in C.FACTIONS], ["drowned"])
        self.assertNotIn("undead", own["Vampire skeleton"])
        self.assertIn("deadelves", own["Vampire skeleton"])

    def test_every_new_faction_owns_a_general_unit(self):
        own = U.edu_owners(self.edu)
        for f in C.NEW:
            g = U.GENERAL[f]
            self.assertIn(f, own[g], f)
            blk = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(g), self.edu).group(0)
            self.assertRegex(blk, r"(?m)^attributes[^\r\n]*general_unit", g)

    def test_recruit_lines_follow_the_family(self):
        lines = [l for l in self.edb.splitlines() if 'recruit_pool "bt_clanrats"' in l]
        self.assertTrue(lines)
        for l in lines:
            self.assertIn("factions { ratclans, }", l)
        for l in [l for l in self.edb.splitlines() if 'recruit_pool "Vampire skeleton"' in l]:
            self.assertIn("factions { marshknights, cairndead, deadelves, }", l)

    def test_bodyguard_only_owners_get_no_recruit_line(self):
        for l in [l for l in self.edb.splitlines() if 'recruit_pool "bt_warlords_guard"' in l]:
            self.assertNotIn("ratswarm", l)


from horde_split import kin as K


class KinDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = K.build()

    def test_roster_units_are_owned_by_their_faction(self):
        own = U.edu_owners(C.rd(U.EDU))
        for f, roles in self.d["roster"].items():
            for role, units in roles.items():
                for u in units:
                    self.assertIn(f, own[u], f"{f}/{role}: {u}")

    def test_every_faction_can_field_infantry(self):
        for f in C.FACTIONS:
            r = self.d["roster"][f]
            self.assertTrue(r["line"] or r["militia"], f)

    def test_every_owned_evil_unit_has_a_role(self):
        for f in C.FACTIONS:
            for u in self.d["owns"][f]:
                self.assertIn(u, self.d["role"], u)

    def test_kinds_and_hordes(self):
        self.assertEqual(self.d["kind"]["drowned"], "dead")
        self.assertEqual(self.d["kind"]["lizards"], "beast")
        self.assertEqual(sorted(self.d["hordes"]), sorted(C.HORDES))

    def test_nut_text_is_written_for_every_faction(self):
        txt = K.render(self.d)
        for f in C.FACTIONS:
            self.assertIn(f"{f} = ", txt)

    def test_elite_role_comes_from_the_level_tag(self):
        # the barrow elites are tagged level elite; the stat generator's EDU training word must not flatten them
        for t in ("hs_barrow_elite_swords", "Tomb Ushabti", "Warrior of chaos of Nurgl"):
            self.assertEqual(self.d["role"][t], "elite", t)

    def test_removed_data_keeps_the_two_old_factions(self):
        # evil_kin.nut requires the data file: a remove must leave a pre-split file, not delete it
        txt = K.removed_text()
        self.assertIn('forest = "beast"', txt)
        self.assertIn('undead = "dead"', txt)
        for f in C.NEW:
            self.assertNotIn(f"{f} = ", txt, f)
        self.assertIn("HORDES = {}", txt)

    def test_beast_leader_names_fit_the_family(self):
        # evil_marches names its warband leaders from LEADER; only the forest herds have Wargors and Doombulls
        for f, (small, big) in self.d["leader"].items():
            if f == "forest":
                self.assertEqual((small, big), ("Wargor", "Doombull"))
            else:
                self.assertFalse({"Wargor", "Doombull"} & {small, big}, f)
        self.assertEqual(sorted(self.d["leader"]), sorted(f for f, v in C.FACTIONS.items() if v["kind"] == "beast"))
        self.assertIn('ratswarm = ["', K.render(self.d))

    def test_installed_file_matches_the_build(self):
        with open(K.OUT, "rb") as fh:
            self.assertEqual(fh.read().decode("latin-1"), K.render(self.d))


class DeadHomesTest(unittest.TestCase):
    """dead_homes.nut (2026-12-14): the dead of European provinces are fixed, not the nearest domain"""
    def setUp(self):
        src = C.rd(os.path.join(C.SS, "script", "ss63", "dead_homes.nut"))
        self.homes = {f: re.findall(r'"([^"]+)"', body) for f, body in re.findall(r"(?ms)^    (\w+) = \[(.*?)\]", src)}

    def test_provinces_exist_once(self):
        regions = set(re.findall(r"(?m)^(\S+_Province)", C.rd(os.path.join(C.SD, "world", "maps", "base", "descr_regions.txt"))))
        names = [p + "_Province" for ps in self.homes.values() for p in ps]
        self.assertEqual([], [p for p in names if p not in regions])
        self.assertEqual(len(names), len(set(names)))

    def test_factions_are_dead(self):
        self.assertEqual({"cairndead", "marshknights"}, set(self.homes))
        self.assertLessEqual(set(self.homes), set(C.DEAD))
        self.assertIn("Krakow", self.homes["cairndead"])


if __name__ == "__main__":
    unittest.main()


from horde_split import newunits as NU


class NewUnitsAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edu0, cls.edb0, cls.txt0, cls.mdb0 = (U.C.rd(NU.EDU), U.C.rd(NU.EDB), U.C.rd(NU.TXT), U.C.rd(NU.MODELDB))
        cls.edu0, cls.edb0, cls.txt0, cls.mdb0 = (NU.unplan_edu(cls.edu0), NU.unplan_edb(cls.edb0),
                                                  NU.unplan_text(cls.txt0), NU.unplan_modeldb(cls.mdb0))
        cls.edu, cls.edb = NU.plan_edu(cls.edu0), NU.plan_edb(cls.edb0)
        cls.txt, cls.mdb = NU.plan_text(cls.txt0), NU.plan_modeldb(cls.mdb0)

    def block(self, t):
        return re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(t), self.edu).group(0)

    def test_the_barrow_elite_recruits_where_the_draugr_do(self):
        # review M4: Warrior of chaos of Nurgl had no recruit line at all
        nurgle = re.findall(r'(?m)^[ \t]*recruit_pool "%s"[^\r\n]*' % re.escape(NU.NURGLE), self.edb)
        draugr = re.findall(r'(?m)^[ \t]*recruit_pool "tw_draugr"[^\r\n]*', self.edb)
        self.assertEqual(len(nurgle), len(draugr))
        self.assertTrue(nurgle)
        self.assertNotIn(NU.NURGLE, NU.unplan_edb(self.edb))

    def test_new_units_are_not_mercenaries(self):
        # the Nurgle body's mercenary_unit sent the game to ui/units/mercs for a card (placeholder, seen 2026-12-12)
        for t in NU.UNITS:
            self.assertNotRegex(self.block(t), r"(?m)^attributes[^\r\n]*mercenary_unit", t)

    def test_reapply_keeps_the_generated_stats(self):
        live = U.C.rd(NU.EDU)
        # the units always go to the end of the file, so only their place may differ (other units came after them since)
        # and the men's mass, which infantry_mass.py (2026-12-15) sets afterwards
        mass = lambda b: re.sub(r"(?m)^(soldier\s+[^,\n]+,\s*\d+,\s*\d+,\s*)[\d.]+", r"\1M", b.strip().replace("\r\n", "\n"))
        order = lambda t: sorted(mass(b) for b in re.split(r"(?m)^(?=type[ \t])", t))
        self.assertEqual(order(NU.plan_edu(live)), order(live))

    def test_reapply_keeps_a_changed_stat(self):
        t = next(iter(NU.UNITS))
        b = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(t), self.edu).group(0)
        b2 = re.sub(r"(?m)^(stat_health\s+)\d+", r"\g<1>7", b, count=1)
        self.assertNotEqual(b, b2)
        out = NU.plan_edu(self.edu.replace(b, b2))
        self.assertIn(b2, out)

    def test_fourteen_units_each_owned_by_its_family(self):
        self.assertEqual(len(NU.UNITS), 14)
        own = U.edu_owners(self.edu)
        for t in NU.UNITS:
            self.assertEqual([x for x in own[t] if x in C.FACTIONS], U.FAMILY[t], t)

    def test_soldier_and_upgrades_show_the_new_model(self):
        for t, u in NU.UNITS.items():
            b = self.block(t)
            self.assertRegex(b, r"(?m)^soldier\s+%s," % re.escape(u["model"]), t)
            for m in re.search(r"(?m)^armour_ug_models\s+([^\r\n]*)", b).group(1).split(","):
                self.assertEqual(m.strip(), u["model"], t)

    def test_weapon_facts_follow_the_model(self):
        sound = lambda t: [x.strip() for x in re.search(r"(?m)^stat_pri\s+([^\r\n]*)", self.block(t)).group(1).split(",")][8]
        self.assertEqual(sound("hs_marsh_sword_spears"), "spear")
        self.assertEqual(sound("hs_barrow_axes"), "axe")
        self.assertEqual(sound("hs_barrow_elite_swords"), "sword")
        self.assertRegex(self.block("hs_barrow_elite_xbows"), r"(?m)^stat_pri\s+[^\r\n]*bolt")
        self.assertRegex(self.block("hs_marsh_lumber_bows"), r"(?m)^stat_pri\s+[^\r\n]*arrow")
        self.assertRegex(self.block("hs_deadelf_riders"), r"(?m)^category\s+cavalry")

    def test_shieldless_models_have_no_shield(self):
        shield = lambda t: int(re.search(r"(?m)^stat_pri_armour\s+([^\r\n]*)", self.block(t)).group(1).split(",")[2])
        for t in ("hs_marsh_lumber_swords", "hs_marsh_lumber_spears", "hs_marsh_lumber_bows", "hs_marsh_sword_axes",
                  "hs_marsh_sword_bows", "hs_barrow_elite_xbows"):
            self.assertEqual(shield(t), 0, t)
        self.assertGreater(shield("hs_marsh_sword_spears"), 0)

    def test_no_general_unit_flag_on_new_units(self):
        for t in NU.UNITS:
            self.assertNotRegex(self.block(t), r"(?m)^attributes[^\r\n]*general_unit", t)

    def test_recruited_where_the_twin_is(self):
        for t, u in NU.UNITS.items():
            mine = [l for l in self.edb.splitlines() if f'recruit_pool "{t}"' in l]
            twin = [l for l in self.edb.splitlines() if f'recruit_pool "{u["twin"]}"' in l]
            self.assertTrue(twin, u["twin"])
            self.assertEqual(len(mine), len(twin), t)

    def test_names_are_ours(self):
        for t, u in NU.UNITS.items():
            for w in C.BANNED_WORDS:
                self.assertNotIn(w.lower(), (u["name"] + u["desc"] + u["short"]).lower(), t)
            self.assertIn("{%s}%s" % (t, u["name"]), self.txt)

    def test_models_stay_drawn_as_far_as_the_model_they_come_from(self):
        """2026-12-12, user: "lod is broken on all marsh guys" - only the source's first distance (11 m) was kept, the
        sprite took over behind it"""
        import json
        from horde_split.newunits import parse
        D = {e["name"].lower(): e for e in parse(self.mdb)[2]}
        src = {m["name"]: m["src_entry"] for m in json.loads(U.C.rd(NU.BUILT))}
        for t, u in NU.UNITS.items():
            base = D[src.get(u["model"], NU.RIDER_SRC).lower()]
            self.assertEqual(max(d for _, d in D[u["model"].lower()]["lods"]), max(d for _, d in base["lods"]), t)

    def test_bows_follow_the_left_hand(self):
        """2026-12-12, user: "marsh kin bows are not attached to proper bone" - bone numbers were copied from a mesh
        with another bone list (20 = bowoffset there, weapon01 = the right-hand weapon here)"""
        sys.path.insert(0, os.path.join(C.SD, "..", "_session_tools", "unit_models"))
        from m2mesh import Mesh
        import numpy as np
        for n in ("hs_marsh_lumber_bows", "hs_marsh_sword_bows"):
            m = Mesh(os.path.join(os.path.dirname(NU.BUILT), n + "_lod0.mesh"))
            B, W = m.bone_idx(), np.frombuffer(m.array(1), "<f4").reshape(-1, 2)
            for g in (g for g in m.groups if g.cat == "primaryactive0"):
                vs = sorted({i for tr in g.tris for i in tr})
                self.assertEqual({int(b) for b in B[vs, 2]}, {16}, (n, g.name))
                self.assertTrue((W[vs, 0] == 1).all(), (n, g.name))

    def test_modeldb_gets_each_model_once(self):
        from horde_split.newunits import parse
        c0, _, e0 = parse(self.mdb0)
        c1, _, e1 = parse(self.mdb)
        self.assertEqual(c1, c0 + 14)
        names = [e["name"] for e in e1]
        for u in NU.UNITS.values():
            self.assertEqual(names.count(u["model"]), 1, u["model"])

    def test_round_trips(self):
        self.assertEqual(NU.unplan_edu(self.edu), self.edu0)
        self.assertEqual(NU.unplan_edb(self.edb), self.edb0)
        self.assertEqual(NU.unplan_text(self.txt), self.txt0)
        self.assertEqual(NU.unplan_modeldb(self.mdb), self.mdb0)

    def test_plans_are_idempotent(self):
        self.assertEqual(NU.plan_edu(self.edu), self.edu)
        self.assertEqual(NU.plan_edb(self.edb), self.edb)
        self.assertEqual(NU.plan_text(self.txt), self.txt)
        self.assertEqual(NU.plan_modeldb(self.mdb), self.mdb)


class CardsAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from horde_split import cards as K
        cls.K = K
        cls.edu = U.C.rd(U.EDU)
        cls.pairs, cls.missing = K.plan(cls.edu)

    def test_every_owned_unit_gets_both_cards_in_each_new_folder(self):
        own = U.edu_owners(self.edu)
        dsts = {os.path.relpath(d, C.SD).replace("\\", "/").lower() for _, d in self.pairs}
        for f in C.NEW:
            for t, owners in own.items():
                if f not in owners:
                    continue
                d = self.K.dictionary(self.edu, t).lower()
                self.assertIn(f"ui/units/{f}/#{d}.tga", dsts, (f, t))
                self.assertIn(f"ui/unit_info/{f}/{d}_info.tga", dsts, (f, t))

    def test_agent_cards_come_along(self):
        dsts = {os.path.relpath(d, C.SD).replace("\\", "/").lower() for _, d in self.pairs}
        for f in C.NEW:
            self.assertIn(f"ui/units/{f}/diplomat.tga", dsts, f)

    def test_sources_exist_and_nothing_missing(self):
        self.assertEqual(self.missing, [])
        for s, _ in self.pairs:
            self.assertTrue(os.path.exists(s), s)

    def test_only_new_folders_are_written(self):
        for _, d in self.pairs:
            parts = os.path.relpath(d, C.SD).replace("\\", "/").split("/")
            self.assertEqual(parts[0], "ui")
            self.assertIn(parts[2], C.NEW, d)


from horde_split import names as NM

FOREIGN = ["Old World", "Lustria", "Naggaroth", "Harkon", "Nehekhara", "Tomb King", "Beastmen", "Bestigor",
           "Lizardmen", "Old Ones", "Necromancer", "Drakenhof", "Khaine", "Morr", "Under-Empire", "Stormvermin",
           "Moulder", "Gors", "Ungor"]


class NamesAreaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = NM.unplan(U.C.rd(NM.TXT))
        cls.txt = NM.plan(cls.base)
        cls.edu = U.C.rd(U.EDU)

    def val(self, key, text=None):
        m = re.findall(r"(?m)^\{%s\}([^\r\n]*)" % re.escape(key), text or self.txt)
        self.assertEqual(len(m), 1, key)
        return m[0]

    def test_family_texts_are_ours(self):
        for t in U.FAMILY:
            d = re.search(r"(?m)^dictionary\s+(\S+)", NU._block(self.edu, t)).group(1)
            s = " ".join(" ".join(re.findall(r"(?m)^\{%s\}([^\r\n]*)" % re.escape(k), self.txt))
                         for k in (d, d + "_descr", d + "_descr_short"))
            self.assertTrue(self.val(d), t)
            for w in C.BANNED_WORDS + FOREIGN:
                self.assertNotRegex(s, r"(?i)\b%s" % re.escape(w), (t, w))

    def test_stat_lines_are_kept(self):
        for d, v in NM.load().items():
            if "lore" not in v:
                continue
            old, new = self.val(d + "_descr", self.base), self.val(d + "_descr")
            i = old.find("\\n\\n")
            if i >= 0:
                self.assertTrue(new.startswith(old[:i] + "\\n\\n"), d)
            self.assertTrue(new.endswith(v["lore"]), d)

    def test_round_trip_and_idempotent(self):
        self.assertEqual(NM.unplan(self.txt), self.base)
        self.assertEqual(NM.plan(self.txt), self.txt)


from horde_split import look_battle as LB


class LookBattleTest(unittest.TestCase):
    def test_every_army_owns_its_units(self):
        own = U.edu_owners(U.C.rd(U.EDU))
        for name, sides in LB.BATTLES.items():
            for side in LB.by_owner(sides):
                for fac, units in side:
                    units = LB.flat(units)
                    self.assertLessEqual(len(units), 20, (name, fac))
                    for t in units:
                        self.assertIn(fac, own[t], (name, t))

    def test_descr_lists_each_army_once_with_its_deployment(self):
        d = LB.descr("HS_Look_01", LB.by_owner(LB.BATTLES["HS_Look_01"]))
        facs = re.findall(r"(?m)^faction\t(\S+)", d)
        self.assertEqual(len(facs), len(re.findall(r"(?m)^army\t", d)))
        self.assertEqual(len(facs), len(set(facs)))
        self.assertEqual(d.count("deployment_area_point"), 4 * len(facs))
        for t in NU.UNITS:
            self.assertIn("\t" + t + "\t", d)


class FightBattlesTest(unittest.TestCase):
    """real match-ups of the new units (user, 2026-12-12): battle lines, not the catalogue blocks of HS_Look_01"""

    def fights(self):
        return {n: LB.by_owner(s) for n, s in LB.BATTLES.items() if n != "HS_Look_01"}

    def test_four_fights_field_every_new_unit(self):
        f = self.fights()
        self.assertEqual(len(f), 4)
        fielded = {t for sides in f.values() for side in sides for _, cols in side for col in cols for t in col}
        # the four Drowned Lords left the Barrow Dead on 2026-12-13, after these fights
        self.assertEqual(set(NU.UNITS) - fielded, set(NU.SEA[1:]))

    def test_general_is_unit_zero_and_every_unit_has_its_own_spot(self):
        for name, sides in self.fights().items():
            d = LB.descr(name, sides)
            for (fac, cols), army in zip([a for s in sides for a in s], re.split(r"(?m)^army\t(?=\w+, 0)", d)[1:]):
                pos = re.findall(r"(?m)^unit\t\t\t(\d+), (\S+), (\S+),", army)
                n = sum(map(len, cols))
                self.assertEqual([int(p[0]) for p in pos], list(range(n)), (name, fac))
                self.assertEqual(len({p[1:] for p in pos}), n, (name, fac))
                self.assertLessEqual(n, 20)
            first = re.findall(r"(?m)^army\r?\nunit\t\t(.+?)\t", d)
            self.assertEqual(first, [cols[-1][0] for s in sides for _, cols in s], name)

    def test_units_stand_inside_their_deployment_area(self):
        for name, sides in self.fights().items():
            for army in re.split(r"(?m)^army\t(?=\w+, 0)", LB.descr(name, sides))[1:]:
                area = [tuple(map(float, p)) for p in re.findall(r"deployment_area_point\t(\S+), (\S+)", army)]
                xs, ys = zip(*area)
                for x, y in re.findall(r"(?m)^unit\t\t\t\d+, (\S+), (\S+),", army):
                    self.assertTrue(min(xs) < float(x) < max(xs) and min(ys) < float(y) < max(ys), (name, x, y))


from horde_split import tags as TG

RULED_ARMOUR = {"ironbound": "plate", "saurians": "chainmail", "ratswarm": "leather", "ratclans": "scaled"}


class TagsAreaTest(unittest.TestCase):
    def setUp(self):
        self.table = TG.table()

    def test_every_new_unit_and_every_untagged_family_unit_is_listed(self):
        for t in NU.UNITS:
            self.assertIn(t, self.table)

    def test_armour_rulings(self):
        T = self.table
        for t in ("tw_draugr", "tw_draugr_spearmen", "tw_draugr_archers", "hs_barrow_axes"):
            self.assertEqual(T[t]["armour"], "chainmail", t)
        for t in ("Warrior of chaos of Nurgl", "hs_barrow_elite_xbows", "hs_barrow_elite_swords"):
            self.assertEqual(T[t]["armour"], "advplate", t)
        for t in ("tw_argonian_lumbermen", "hs_marsh_lumber_bows"):
            self.assertEqual(T[t]["armour"], "none", t)
        for t in ("tw_argonian_swordsmen", "hs_marsh_sword_axes", "bt_dryads"):
            self.assertEqual(T[t]["armour"], "scaled", t)
        for t in ("hs_skink_spears", "hs_skink_warriors", "bt_skink_cohort"):
            self.assertEqual(T[t]["armour"], "leather", t)
        for t in ("bt_druchii_nobles", "hs_deadelf_riders", "bt_high_elf_spears"):
            self.assertEqual((T[t]["armour"], T[t]["helmet"]), ("plate", "full"), t)
        for t, v in T.items():
            fam = U.FAMILY[t][0]
            if fam in RULED_ARMOUR and v["nation"] != "Big Beast" and t != "bt_stegadon":   # stegadon crew = lizardlings
                self.assertEqual(v["armour"], RULED_ARMOUR[fam], t)

    def test_species_and_undead_rules(self):
        for t, v in self.table.items():
            dead = U.FAMILY[t][0] in C.DEAD
            self.assertEqual(v["species"], "undead" if dead else "beastmen", t)
            self.assertEqual(sorted(v), sorted(TG.GROUPS), t)
            if dead:
                self.assertEqual((v["social"], v["kind"]), ("slave", "militia"), t)

    def test_big_creatures_are_big_beasts(self):
        for t in ("bt_crypt_horrors", "bt_tree_kin", "bt_rat_ogres", "bt_kroxigors"):
            self.assertEqual(self.table[t]["nation"], "Big Beast", t)

    def test_ruled_overrides_guesses_and_drops_level_rows(self):
        units = {"bt_saurus": {"armour": "none", "armour@1": "plate", "helmet@1": "full", "social": "x"},
                 "other": {"armour": "none"}}
        out = TG.ruled(units)
        self.assertEqual(out["bt_saurus"], self.table["bt_saurus"])
        self.assertEqual(out["other"], {"armour": "none"})
        self.assertIn("hs_skink_spears", out)


from horde_split import traits as TR

SAMPLE = "\r\n".join([
    ";------------------------------------------",
    "Trigger HateBeasts",
    " WhenToTest PostBattle",
    "",
    " Condition IsGeneral",
    "       and GeneralFoughtFaction forest",
    "       and not GeneralFoughtFaction undead",
    "",
    " Affects HatesKievan_Rus 1 Chance 50",
    "",
    ";------------------------------------------",
    "Trigger BeastsGone",
    " WhenToTest CharacterTurnEnd",
    "",
    " Condition Trait VendettaKievan_Rus = 1",
    "       and I_NumberOfSettlements forest = 0",
    "",
    " Affects VendettaKievan_Rus -1 Chance 100",
    "",
    ";------------------------------------------",
    "Trait FearsKievan_Rus",
    " Level Nervous",
    "   Effect Combat_V_Faction_FOREST -1 ",
    ""])


class TraitsAreaTest(unittest.TestCase):
    def test_a_one_of_condition_clones_the_trigger_per_member(self):
        out = TR.plan(SAMPLE)
        for o in ("ratswarm", "ratclans", "marshkin", "lizards", "saurians"):
            self.assertIn("Trigger HateBeasts_hs_" + o + "\r\n", out)
            self.assertIn("and GeneralFoughtFaction " + o + "\r\n", out)
        self.assertEqual(out.count("Trigger HateBeasts"), 6)

    def test_an_all_of_condition_gets_a_line_per_member(self):
        out = TR.plan(SAMPLE)
        clone = out.split("Trigger HateBeasts_hs_ratswarm")[1].split(TR.CLOSE)[0]
        for o in ("ironbound", "marshknights", "drowned", "cairndead", "deadelves"):
            self.assertIn("and not GeneralFoughtFaction " + o, clone)
        for o in ("ratswarm", "ratclans", "marshkin", "lizards", "saurians"):
            self.assertIn("and I_NumberOfSettlements " + o + " = 0", out)
        self.assertEqual(out.count("Trigger BeastsGone"), 1)

    def test_faction_effects_reach_every_member(self):
        out = TR.plan(SAMPLE)
        for o in ("RATSWARM", "RATCLANS", "MARSHKIN", "LIZARDS", "SAURIANS"):
            self.assertIn("   Effect Combat_V_Faction_%s -1 " % o, out)

    def test_round_trip_and_idempotent_on_the_real_files(self):
        self.assertEqual(TR.unplan(TR.plan(SAMPLE)), SAMPLE)
        for p in TR.FILES:
            base = TR.unplan(U.C.rd(p))
            new = TR.plan(base)
            self.assertEqual(TR.unplan(new), base)
            self.assertEqual(TR.plan(new), new)

    def test_every_member_is_named_as_often_as_its_template(self):
        new = TR.plan(TR.unplan(U.C.rd(TR.FILES[0])))
        n = lambda f: len(re.findall(r"\bGeneralFoughtFaction\s+%s\b" % f, new))
        for f in C.BEASTS:
            self.assertEqual(n(f), n("forest"), f)
        for f in C.DEAD:
            self.assertEqual(n(f), n("undead"), f)


from horde_split import texts as TX


class TextsAreaTest(unittest.TestCase):
    def test_no_forest_hordes_left_and_round_trip(self):
        for f in TX.load():
            p = os.path.join(C.SD, "text", f)
            base = TX.unplan(f, U.C.rd(p))
            new = TX.plan(f, base)
            self.assertNotRegex(new, r"(?i)forest hordes?\b")
            self.assertEqual(TX.plan(f, new), new)
            self.assertEqual(TX.unplan(f, new), base)

    def _planned(self, f):
        return TX.plan(f, U.C.rd(os.path.join(C.SD, "text", f)))

    def test_no_beastmen_left_in_shown_text(self):
        # review M1: the forest's own lines say Beastfolk, lines meant for every beast say the Beast Hordes
        for f in ("expanded.txt", "menu_english.txt", "export_vnvs.txt", "religions.txt"):
            self.assertNotRegex(self._planned(f), r"(?m)^\{[^}]*\}[^\r\n]*Beastm[ae]n", f)

    def test_the_undead_faction_shows_as_the_dead_kings(self):
        self.assertIn("{UI_FACTION_UNDEAD}DEAD KINGS", self._planned("menu_english.txt"))
        self.assertIn("{IMPERIAL_CAMPAIGN_UNDEAD_TITLE}The Dead Kings of the Sands",
                      self._planned("campaign_descriptions.txt"))

    def test_the_forest_faction_is_the_forest_herds(self):
        p = os.path.join(C.SD, "text", "menu_english.txt")
        self.assertIn("{UI_FACTION_FOREST}FOREST HERDS", TX.plan("menu_english.txt", U.C.rd(p)))


from horde_split import cscript as CS


class CampaignScriptAreaTest(unittest.TestCase):
    """the scripted spawns of the old undead (campaign_script spawn_army) go to the dead domain whose land they
    stand on, else the nearest one, with units that faction owns."""
    @classmethod
    def setUpClass(cls):
        cls.orig = CS.original_text()
        cls.out = CS.plan(cls.orig)

    def test_every_dark_spawn_lands_on_its_kind_with_owned_units(self):
        n = 0
        for fac, x, y, units in CS.spawns(self.out):
            if fac in C.FACTIONS:
                n += 1
                self.assertEqual(fac, CS.faction_at(x, y, C.FACTIONS[fac]["kind"]), (x, y))
                bad = [u for u in units if U.owners(u) is not None and fac not in U.owners(u)]
                self.assertEqual(bad, [], (fac, x, y))
        self.assertEqual(n, sum(1 for f, *_ in CS.spawns(self.orig) if f in C.FACTIONS))

    def test_living_spawns_untouched(self):
        a = [s for s in CS.spawns(self.orig) if s[0] not in C.FACTIONS]
        b = [s for s in CS.spawns(self.out) if s[0] not in C.FACTIONS]
        self.assertEqual(a, b)

    def test_new_factions_get_their_templates_economy(self):
        # treasury caps/bailouts (monitor_event PreFactionTurnStart FactionType X) and the AI kings purse
        count = lambda t, f: len(re.findall(rf"(?m)^monitor_event PreFactionTurnStart FactionType {f}\s*$", t))
        for f in C.NEW:
            tpl = C.FACTIONS[f]["template"]
            self.assertEqual(count(self.out, f), count(self.orig, tpl), f)
            self.assertRegex(self.out, rf"(?m)^\s*increment_kings_purse {f} \d+")

    def test_round_trip(self):
        self.assertEqual(CS.plan(self.out), self.out)
        self.assertEqual(CS.unplan(self.out), self.orig)


class DeadPeaceAiTest(unittest.TestCase):
    """review I1: a dead domain's AI label must settle every other dead domain before its catch-all war entries"""
    def test_dead_labels_leave_the_dead_at_peace(self):
        import gen_ai_db_ex as G
        out = G.build()
        for a in C.DEAD:
            lab = re.search(r'<faction_ai_label name="%s">(.*?)</faction_ai_label>' % a, out, re.S).group(1)
            inv = lab[lab.index("<invasion_decisions>"):]
            ents = re.findall(r"<decision_entry>(.*?)</decision_entry>", inv, re.S)
            for t in C.DEAD:
                if t == a:
                    continue
                # the first terminal entry that can match target t
                first = next(e for e in ents if 'continue="false"' in e and
                             (f'target_faction="{t}"' in e or "target_faction" not in e))
                self.assertIn('at_war="false"', first, (a, t))
                self.assertIn('invade="invade_none"', first, (a, t))


class RemoveNeedsBackupTest(unittest.TestCase):
    """an area that restores from the pre-split backup must refuse to remove without it, not silently do nothing"""

    def setUp(self):
        import tempfile
        self.keep, C.BACKUP = C.BACKUP, tempfile.mkdtemp()

    def tearDown(self):
        os.rmdir(C.BACKUP)
        C.BACKUP = self.keep

    def test_names(self):
        with self.assertRaises(FileNotFoundError):
            NM.unplan(C.rd(NM.TXT))

    def test_texts(self):
        with self.assertRaises(FileNotFoundError):
            TX.unplan("menu_english.txt", C.rd(os.path.join(TX.TEXT, "menu_english.txt")))

    def test_cscript(self):
        with self.assertRaises(FileNotFoundError):
            CS.unplan(C.rd(CS.PATH))


class RemoveFollowUpsTest(unittest.TestCase):
    def test_remove_names_the_generators_to_rerun(self):
        from horde_split import apply as AP
        for tool in ("gen_ai_db_ex.py --apply", "apply_attitudes.py --apply", "gen_region_map_colours.py"):
            self.assertIn(tool, AP.AFTER_REMOVE)


from horde_split import mercs as MC


class MercPoolsTest(unittest.TestCase):
    """review M3: a pool's dead mercenaries are one family's - the one the land decides (cscript.faction_at)"""

    @classmethod
    def setUpClass(cls):
        cls.orig = MC.original_text()
        cls.out = MC.plan(cls.orig)

    def pools(self, text):
        for m in re.finditer(r"(?ms)^pool\s+(\S+)\s*$(.*?)(?=^pool\s|\Z)", text):
            yield m.group(1), re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp\b[^\r\n]*;undead", m.group(2))

    def test_each_pool_offers_one_dead_family(self):
        n = 0
        for pool, units in self.pools(self.out):
            n += 1
            self.assertTrue(units, pool)
            fams = set.intersection(*[set(U.FAMILY[u]) for u in units])
            self.assertTrue(fams, f"{pool}: {units}")
        self.assertGreater(n, 200)

    def test_europe_sells_its_own_dead(self):
        """user 2026-12-14: Tomb units were for hire in Poland"""
        pools = dict(self.pools(self.out))
        homes = MC.dead_homes()
        seen = 0
        for pool, units in pools.items():
            f = homes.get(pool.split("__")[-1])
            if f:
                seen += 1
                self.assertEqual([], [u for u in units if f not in U.FAMILY[u]], pool)
        self.assertGreater(seen, 100)
        self.assertNotIn("Tomb Guard", pools["Poland_EastEU__Krakow_Province"])
        for pool, units in pools.items():
            barrow = "Undead Skeleton Warriors" in units and "Undead Zombies" not in units
            self.assertEqual([1 if barrow else 0] * 3, [units.count(u) for u in MC.ADDED["cairndead"]], pool)

    def test_script_units_are_in_their_pool_once(self):
        """merc_pools.nut finds its entries by unit name"""
        data = C.rd(os.path.join(C.SS, "script", "ss63", "merc_pool_data.nut"))
        rows = re.findall(r'pool = "([^"]+)", idx = \d+, unit = "([^"]+)"', data)
        pools = {m.group(1): re.findall(r"(?m)^\s*unit\s+(.+?)\s+exp\b", m.group(0)) for m in MC.POOL.finditer(self.out)}
        self.assertGreater(len(rows), 3000)
        self.assertEqual([], [r for r in rows if pools[r[0]].count(r[1]) != 1][:5])

    def test_only_undead_lines_change(self):
        strip = lambda t: [l for l in t.splitlines() if ";undead" not in l]
        self.assertEqual(strip(self.out), strip(self.orig))

    def test_plan_is_idempotent_and_unplan_restores(self):
        self.assertEqual(MC.plan(self.out), self.out)
        self.assertEqual(MC.unplan(self.out), self.orig)

    def test_prices_written_since_the_split_stay(self):
        """2026-12-12: the stat generator writes these prices; a re-run must not bring the backup's back"""
        line = next(l for l in self.out.splitlines(True) if ";undead" in l)
        dear = re.sub(r"\bcost \d+", "cost 77777", line)
        live = self.out.replace(line, dear, 1)
        self.assertNotEqual(live, self.out)
        self.assertEqual(MC.plan(live), live)
        self.assertIn(dear, MC.unplan(live))


class LiveTreeTest(unittest.TestCase):
    """review M8: the installed tree is what the areas produce, and evil_kin.translate always finds a unit"""

    def test_every_area_dry_run_is_unchanged(self):
        import importlib
        from horde_split import apply as AP
        busy = re.compile(r"would (rewrite|write)|would change (?!\[\])|would copy [1-9]|would set [1-9]")
        for a in AP.ORDER:
            msg = importlib.import_module(f"horde_split.{a}").apply(True)
            self.assertNotRegex(msg, busy, msg)

    def test_translate_finds_a_unit_for_every_role(self):
        # FALLBACK as evil_kin.nut writes it: each non-siege role of every faction resolves to a non-empty roster list
        src = C.rd(os.path.join(C.SS, "script", "ss63", "evil_kin.nut"))
        body = re.search(r"(?s)let FALLBACK = \{(.*?)\n\}", src).group(1)
        fall = {k: re.findall(r'"(\w+)"', v) for k, v in re.findall(r"(\w+) = \[([^\]]*)\]", body)}
        for role in K.ROLES:                       # FALLBACK[role] on a missing key is a script error
            self.assertIn(role, fall, role)
        roster = K.build()["roster"]
        for f, r in roster.items():
            for role in K.ROLES:
                if role == "siege":
                    continue
                chain = fall[role]
                self.assertTrue(any(r[c] for c in chain), f"{f}: {role} via {chain}")
