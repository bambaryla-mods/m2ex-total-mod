"""The building file of the outposts (docs/superpowers/plans/2026-12-18-outposts.md, Task 1)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from outposts import art, edb, rules

NO = "not factions { commonwealth, }"
GATE = "not building_present_min_level outpost_open open_outpost"
SMITHS = ("blacksmith", "armourer", "heavy_armourer", "plate_armourer", "gothic_armourer")
POOL_0334_1 = re.compile(r'^\s*recruit_pool "([^"]+)"\s+0\s+0\.334\s+1\s+0\s+requires factions \{ commonwealth, \} and '
                         r'hidden_resource school_(\w+)\s*$')


def levels(text):
    """{level: (chain, requirement line, body lines)}"""
    out, chain, names, depth, cur = {}, None, [], 0, None
    for l in text.split("\n"):
        l = l.rstrip("\r")
        s = l.split(";")[0].strip()
        m = re.match(r"building\s+(\S+)", l)
        if m:
            chain, names, depth, cur = m[1], [], 0, None
        m = re.match(r"\s+levels\s+(.*)", l)
        if m and depth == 1:
            names = re.split(r"[,\s]+", m[1].strip())
        if names and depth == 2 and s and s.split()[0] in names:
            cur = s.split()[0]
            out[cur] = (chain, l, [])
            continue
        if s == "{":
            depth += 1
        elif s == "}":
            depth -= 1
        if cur and depth >= 3:
            out[cur][2].append(l)
    return out


def value(lv, key):
    for l in lv[2]:
        w = l.split()
        if w and w[0] == key:
            return w[1]


def income_bonus(lv):
    for l in lv[2]:
        m = re.match(r"\s*income_bonus bonus (-?\d+) requires factions \{ commonwealth, \}", l)
        if m:
            return int(m[1])


def pools(text, cw):
    return [l.strip() for l in text.split("\n") if l.strip().startswith("recruit_pool") and ("commonwealth" in l) == cw]


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = edb.remove_if_present(edb.read())
        cls.new, cls.man = edb.build(cls.src)
        cls.old_l, cls.new_l = levels(cls.src), levels(cls.new)

    def test_the_parser_sees_the_file(self):
        self.assertGreater(len(self.old_l), 240)

    def test_remove_gives_the_source_back(self):
        self.assertTrue(edb.remove(self.new, self.man) == self.src)

    def test_build_twice_changes_nothing(self):
        self.assertTrue(edb.build(edb.remove(self.new, self.man))[0] == self.new)

    def test_every_old_level_is_shut_out_of_open_outposts(self):
        for lvl in self.old_l:
            self.assertIn(GATE, self.new_l[lvl][1].split(";")[0], lvl)

    def test_artillery_only_in_the_foundry(self):
        guns = edb.siege_units()                    # every engine in the unit file, the protectorates' cannon too
        self.assertGreater(len(guns), 100)
        homes = {c for c, _, body in self.new_l.values() for l in body
                 if "commonwealth" in l and (m := re.search(r'recruit_pool\s+"([^"]+)"', l)) and m[1] in guns}
        self.assertEqual(homes, {"foundry_siege", "foundry_cannon"})

    def _cw(self, text, chain):     # royal_arsenal: we could never build it, so its lines only told on a captured one
        return [l for lvl, (c, _, body) in levels(text).items() if c == chain and lvl != "royal_arsenal" for l in body if "recruit_pool" in l and "commonwealth" in l]

    def test_foundry_keeps_the_city_lines(self):
        for old, new in (("siege", "foundry_siege"), ("cannon", "foundry_cannon")):
            strip = lambda ls: [" ".join(l.split()) for l in ls]
            nations = [l for l in strip(self._cw(self.new, new)) if "hidden_resource prot_" in l]
            self.assertEqual([l for l in strip(self._cw(self.new, new)) if l not in nations], strip(self._cw(self.src, old)))
            if new == "foundry_siege":              # a protectorate's own cannon moved here from the Keep, level for level
                keep = [l for l in strip(self._cw(self.src, "castle_keep")) if re.search(r'"([^"]+)"', l)[1] in edb.siege_units()]
                self.assertEqual((len(nations), nations), (36, keep))      # + Lindon cannon, Altishar mortar (2026-12-23)

    def test_no_gun_is_lost_with_the_royal_arsenal(self):
        name = lambda l: re.search(r'"([^"]+)"', l)[1]
        all_ours = {name(l) for c, _, b in self.old_l.values() if c in edb.GUNS for l in b if edb.ours(l)}
        self.assertEqual(all_ours, {name(l) for c in ("siege", "cannon") for l in self._cw(self.src, c)})

    def test_artillery_buildings_closed_to_us(self):
        for lvl, (c, head, _) in self.new_l.items():
            if c in ("siege", "castle_siege", "cannon", "castle_cannon"):
                self.assertIn(NO, head, lvl)

    def test_city_smith_stops_after_the_first_for_us(self):
        self.assertNotIn(NO, self.new_l["leather_tanner"][1])
        for lvl in SMITHS:
            self.assertIn(NO, self.new_l[lvl][1].split(";")[0])

    def test_captured_smith_gives_us_the_first_level_only(self):
        first = ["        armour 1 requires factions { commonwealth, }", "        armour 2 requires factions { commonwealth, }"]
        for lvl in SMITHS:
            self.assertEqual([l.rstrip("\r") for l in self.new_l[lvl][2] if l.rstrip("\r") in first], first, lvl)
            self.new_l[lvl] = (*self.new_l[lvl][:2], [l.rstrip("\r") for l in self.new_l[lvl][2]])
            for l in self.new_l[lvl][2]:
                if l.split()[:1] == ["armour"]:
                    if l in first:
                        continue
                    self.assertTrue(l.rstrip().endswith(NO), l)
                    self.assertNotIn(" commonwealth,", l.replace(NO, ""))

    def test_castle_smith_stays_ours(self):
        for lvl in SMITHS:
            self.assertNotIn(NO, self.new_l["c_" + lvl][1])

    def test_other_factions_lines_untouched(self):
        self.assertEqual(pools(self.new, False), pools(self.src, False))

    def test_upkeep(self):
        want = dict(village=None, foundry=None, inn=None, manor=None, monastery=None, muster=None)
        for kind, gold in want.items():
            self.assertEqual(income_bonus(self.new_l[f"outpost_{kind}_site"]), gold, kind)

        keep = ("keep_motte", "keep_wooden", "keep_castle", "keep_fortress", "keep_citadel")
        self.assertEqual([income_bonus(self.old_l[l]) for l in keep], [-200, -300, -400, -600, -800])
        self.assertEqual([income_bonus(self.new_l[l]) for l in keep], [-70, -100, -130, -200, -270])

    def test_village_logging_camp(self):
        chain, head, body = self.new_l["v_logging"]
        self.assertEqual(chain, "village_logging")
        self.assertTrue(head.rstrip().endswith("requires factions { commonwealth, } and building_present_min_level outpost_village outpost_village_site"))
        self.assertEqual([value(self.new_l["v_logging"], k) for k in ("cost", "construction")], ["600", "2"])
        self.assertIn("construction_cost_bonus_wooden bonus 5", [l.strip() for l in body])
        self.assertEqual([l.strip() for l in body if "income_bonus" in l], ["income_bonus bonus 100 requires factions { commonwealth, }"])
        self.assertIn("100 florins a turn", art.texts(art.read())["v_logging"][1])

    def test_mines_ask_for_ore_and_a_village(self):
        self.assertRegex(self.new, r"(?m)^hidden_resources [^\r\n]* village_ore\r?$")
        for lvl in ("v_mines_1", "v_mines_2"):
            self.assertEqual(self.new_l[lvl][1].split(" requires ")[1].strip(), "factions { commonwealth, } and hidden_resource village_ore "
                             "and building_present_min_level outpost_village outpost_village_site")     # no "or": it lets towns past

    def test_recruits_follow_the_school_only(self):
        for kind, schools in rules.RECRUITS.items():
            body = self.new_l[f"outpost_{kind}_site"][2]
            got = {(m[1], m[2]) for l in body if (m := POOL_0334_1.match(l))}
            self.assertEqual(got, {(u, s) for s, us in schools.items() for u in us}, kind)
            self.assertEqual(len(got), sum("recruit_pool" in l for l in body))
        self.assertEqual([len(rules.RECRUITS["village"][s]) for s in ("polonus", "romanus", "britonus", "burgher")], [6, 5, 5, 5])

    def test_places_that_train_have_slots(self):
        for kind, n in dict(village=1, inn=1, manor=1, foundry=4, monastery=4, muster=4).items():
            self.assertEqual(value(self.new_l[f"outpost_{kind}_site"], "recruitment_slots"), str(n), kind)

    def test_open_levels_can_be_built_at_village_size(self):
        for lvl in set(self.new_l) - set(self.old_l):
            chain, head, _ = self.new_l[lvl]
            if chain.startswith("fortress_"):
                self.assertIn("castle requires factions { commonwealth, }", head)
                self.assertEqual(re.findall(r"ESC_\w+", head), re.findall(r"ESC_\w+", self.old_l["c_" + lvl[3:]][1].split(";")[0]))
                self.assertTrue(head.rstrip().endswith("building_present_min_level castle_keep keep_motte"), head)
                continue
            self.assertIn(" city requires ", head)
            self.assertEqual(value(self.new_l[lvl], "settlement_min"), "village", lvl)
            if not chain.startswith("outpost_"):
                self.assertTrue(re.search(r"and building_present_min_level outpost_(\w+) outpost_\1_site$", head.rstrip()), head)

    def test_costs_copied(self):
        for new, old in (("v_farms_4", "farms+3"), ("f_siege_works", "siege_works"), ("i_pleasure_palace", "pleasure_palace"),
                         ("t_temple", "polish_temple"), ("fs_gothic_armourer", "c_gothic_armourer")):
            for key in ("cost", "construction"):
                self.assertEqual(value(self.new_l[new], key), value(self.old_l[old], key), (new, key))
        self.assertEqual([value(self.new_l[l], "cost") for l in ("m_hamlet", "m_manor", "m_palace_complex")], ["1000", "4000", "10000"])

    def test_upgrades_lead_to_levels_that_exist(self):
        for lvl in set(self.new_l) - set(self.old_l):
            b = [x.strip() for x in self.new_l[lvl][2]]
            for u in b[b.index("upgrades") + 2:b.index("}", b.index("upgrades"))]:
                self.assertEqual(self.new_l[u][0], self.new_l[lvl][0], (lvl, u))

    def test_keep_prices(self):
        ks = ("keep_wooden", "keep_castle", "keep_fortress", "keep_citadel")
        self.assertEqual([value(self.new_l[l], "cost") for l in ks], ["1500", "3500", "7000", "12000"])
        self.assertEqual([value(self.new_l[l], "construction") for l in ks], ["3", "4", "5", "6"])
        for l in ks:
            self.assertIn("requires factions { commonwealth, } and building_present_min_level castle_keep keep_motte", self.new_l[l][1])
        self.assertIn("ss63_keep_never", self.new_l["keep_motte"][1])

    def test_chain_count_below_the_engine_limit(self):
        self.assertLess(self.new.count("\nbuilding "), 128)

    def test_every_new_level_has_text_and_pictures(self):
        for lvl in set(self.new_l) - set(self.old_l):
            for culture in art.CULTURES:
                self.assertIn((lvl, culture), art.text_keys())
            self.assertTrue(os.path.exists(art.source_picture(lvl)), lvl)


class Texts(unittest.TestCase):
    def test_install_and_strip_round_trip(self):
        plain = art.strip(art.read())
        self.assertTrue(art.strip(art.with_ours(plain)) == plain)
        self.assertIn("{outpost_village_site_northern_european}Village\r\n", art.with_ours(plain))

    def test_no_untranslated_text(self):
        for lvl, row in art.texts(art.read()).items():
            self.assertFalse(any("DO NOT TRANSLATE" in x or not x for x in row), lvl)


class Trap(unittest.TestCase):
    """A tool that edits our lines while they are installed must not lose its work, or ours, in silence."""
    def test_edited_block_and_returned_lines_are_refused(self):
        src = edb.remove_if_present(edb.read())
        new, man = edb.build(src)
        edb.check_untouched(new, man)
        with self.assertRaisesRegex(AssertionError, "--remove"):
            edb.check_untouched(new.replace('recruit_pool "Roman legion"  0   0.334', 'recruit_pool "Roman legion"  0   0.5'), man)
        lines = new.split("\n")
        at = edb.scan(lines)[("siege", "ballista_range")][1] - 1
        lines.insert(at, man["taken"][0][3])
        with self.assertRaisesRegex(AssertionError, "--remove"):
            edb.check_untouched("\n".join(lines), man)


class Live(unittest.TestCase):
    def test_installed_file_is_current(self):
        t = edb.read()
        if edb.START not in t:
            self.skipTest("not installed")
        self.assertTrue(edb.build(edb.remove_if_present(t))[0] == t)


if __name__ == "__main__":
    unittest.main()
