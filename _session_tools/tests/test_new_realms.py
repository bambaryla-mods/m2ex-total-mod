"""The Republic of Numeriil, the Crown of Sudmerigo, the one Eneidain nation and the new symbols (2026-12-18), on the live files.
Spec docs/superpowers/specs/2026-12-18-numeriil-sudmerigo-design.md"""
import glob, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, "..")); SD = os.path.abspath(os.path.join(ST, "..", "data")); SC = os.path.join(SD, "..", "script", "ss63")
sys.path[:0] = [ST, os.path.join(ST, "map", "world_sat"), os.path.join(ST, "unit_models")]
from new_realms import recruit as RC, symbols as SY, units as U
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
REALMS = {"numeriil": ("Louisville", "Indianapolis", "SunWatch"), "sudmerigo": ("Olinda", "Potengi", "Mucuripe", "Opara")}


def rd(*p, enc="latin-1"):
    with open(os.path.join(*p), encoding=enc) as f:
        return f.read()


class TestUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edu = {U.typ(b): b for b in U.blocks(rd(SD, "export_descr_unit.txt"))[1]}
        cls.edb = rd(SD, "export_descr_buildings.txt")
        cls.who = {}
        for u, f in re.findall(r'(?m)^[^;\n]*recruit_pool\s+"([^"]+)"[^\n]*?factions\s*\{([^}]*)\}', cls.edb):
            cls.who.setdefault(u, set()).update(x.strip() for x in f.split(",") if x.strip())

    def own(self, t):
        return {x.strip() for x in U.get(self.edu[t], "ownership").split(",")}

    def test_rosters(self):
        """a full set per tier: the user's lists of 2026-12-18"""
        count = {f: len(list(U.units(f))) for f in U.ROSTER}
        self.assertEqual(count, {"numeriil": 22, "sudmerigo": 26})
        for f in U.ROSTER:
            for u in U.units(f):
                legion = {"commonwealth"} if u["typ"] in U.legion_units() else set()     # Foreign Legion picks (2026-12-23)
                self.assertEqual(self.own(u["typ"]), {f, "slave"} | legion, u["typ"])
                self.assertEqual(self.who.get(u["typ"]), {f} | legion, u["typ"])

    def test_names(self):
        txt = rd(SD, "text", "export_units.txt", enc="utf-16")
        name = lambda t: re.search(r"(?m)^\{%s\}(.*)" % re.escape(U.get(self.edu[t], "dictionary").split(";")[0].strip()), txt)[1].strip()
        for f, sets in (("numeriil", ("Numeriilic Militia", "Numeriilic Soldiers", "Republican Guard")), ("sudmerigo", ("Cascadian", "Ondonti"))):
            got = [name(u["typ"]) for u in U.units(f)]
            for w in sets:
                self.assertGreaterEqual(sum(w in g for g in got), 6, (w, got))
        everything = " ".join(name(u["typ"]) for f in U.ROSTER for u in U.units(f)) + " ".join(name(t) for t in U.ENEIDAIN_UNITS)
        for w in ("Sejm Levy", "Yrch Stomper", "Refugee Eneidain"):
            self.assertNotIn(w, everything)

    def test_units_are_settled(self):
        """a second run of units.py changes no unit (it once reset the lancers' attack)"""
        t = U.C.rd(U.C.EDU); known = {e["name"].lower() for e in U.modeldb.parse(U.C.rd(U.C.MDB))[2]}
        # by unit, not by place: a run puts these units last, later batches may stand behind them (2026-12-24)
        blocks = lambda x: sorted(b.strip() for b in re.split(r"(?m)^(?=type\s)", x))
        self.assertEqual(blocks(U.edu(t, {f: b for f, b in U.BEARERS.items() if b in known})), blocks(t))

    def test_roles(self):
        """the user's lists, role by role (army sort: 0 heavy cavalry, 1 light, 3 spear, 4 pike, 5 halberd, 6 one hand, 7 two hands, 8 bow, 9 crossbow)"""
        s = dict(re.findall(r'\["([^"]+)"\] = (\d+)', rd(SC, "army_sort_data.nut", enc="utf-8")))
        def roles(f, tier): return {int(s[u["typ"]]) for u in U.ROSTER[f][tier]}
        for tier in ("militia", "professional", "elite"):
            r = roles("numeriil", tier)
            self.assertLessEqual({0, 1, 5, 8, 9}, r, tier); self.assertTrue(r & {3, 4} and 6 in r, (tier, r))
        self.assertLessEqual({0, 1, 5, 6, 8, 9}, roles("sudmerigo", "militia")); self.assertLessEqual({0, 1, 3, 5, 6, 8, 9}, roles("sudmerigo", "elite"))
        pro = {u["typ"] for u in U.ROSTER["sudmerigo"]["professional"]}
        self.assertEqual(pro, {"sud_elf_spearmen", "sud_elf_archers", "tw_orc_ref_berserkers", "tw_orc_ref_halberdiers", "tw_orc_ref_crossbowmen",
                               "sud_elf_cavalry", "sud_orc_cavalry", "dwf_ref_warriors", "dwf_ref_axemen"})      # the spec's nine, b.i to b.ix
        self.assertLessEqual({"doomforge_overseers", "moltenfist_harbingers"}, {u["typ"] for u in U.ROSTER["sudmerigo"]["elite"]})

    def test_pictures(self):
        for f in U.ROSTER:
            for u in U.units(f):
                d = U.get(self.edu[u["typ"]], "dictionary").split(";")[0].strip()
                self.assertTrue(os.path.exists(f"{SD}/ui/units/{f}/#{d}.tga"), d)
                self.assertTrue(os.path.exists(f"{SD}/ui/unit_info/{f}/{d}_info.tga"), d)

    def test_dropped_units_left_no_trace(self):
        pat = re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(map(re.escape, U.DROPPED)))
        files = [f"{SD}/export_descr_unit.txt", f"{SD}/export_descr_buildings.txt", f"{SD}/descr_mercenaries.txt", f"{CAMP}/descr_strat.txt",
                 f"{CAMP}/campaign_script.txt", *glob.glob(SC + "/*.nut")]
        for p in files:
            if os.path.exists(p):
                self.assertIsNone(pat.search(rd(p)), p)

    def test_recruit_is_settled(self):
        t = rd(SD, "export_descr_buildings.txt")
        self.assertEqual(RC.edb(t, RC.unit_class(rd(SD, "export_descr_unit.txt")))[0], t)

    def test_commonwealth_lost_them(self):
        for n in RC.GONE:
            self.assertNotRegex(self.edb, rf"prot_{n}\b")
        for t in U.ENEIDAIN_UNITS:
            self.assertEqual((self.own(t), self.who[t]), ({"commonwealth"}, {"commonwealth"}), t)
        lines = [l for l in self.edb.splitlines() if "hidden_resource prot_eneidain" in l]
        self.assertEqual({re.search(r'"([^"]+)"', l)[1] for l in lines}, set(U.ENEIDAIN_UNITS))
        self.assertNotIn("REFUGEE_", self.edb)

    def test_bodyguards(self):
        for f, t in (("numeriil", "num_lancers_bg"), ("sudmerigo", "sud_knights_bg")):
            self.assertIn("general_unit", U.get(self.edu[t], "attributes")); self.assertEqual(self.own(t), {f})
            self.assertNotIn(t, self.who)


class TestRealms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strat = rd(CAMP, "descr_strat.txt")
        cls.sec = {m[1]: m[0] for m in re.finditer(r"(?ms)^faction\t(\w+),.*?(?=^faction\t|^faction_stand|\Z)", cls.strat)}

    def test_homes_and_courts(self):
        own = {t: [x.strip() for x in re.search(r"(?m)^ownership\s+([^;\n]*)", b)[1].split(",")]
               for b in re.split(r"(?m)^(?=type\s)", rd(SD, "export_descr_unit.txt"))[1:] for t in [re.match(r"type\s+(.*)", b)[1].strip()]}
        for f, towns in REALMS.items():
            s = self.sec[f]
            self.assertEqual(sorted(re.findall(r"(?m)^\tregion (\w+)_Province", s)), sorted(towns))
            self.assertEqual((s.count(", leader,"), s.count(", heir,")), (1, 1), f)
            units = [u.strip() for u in re.findall(r"(?m)^unit\t+(.+?)\t+exp", s)]
            self.assertGreater(len(units), 15)
            self.assertEqual([u for u in units if f not in own[u]], [])
            self.assertIn(f, re.search(r"(?ms)^nonplayable\n(.*?)^end", self.strat)[1].split())

    def test_named_wherever_the_anduin_vale_is(self):
        """Anduin was the template: every faction table that has its row has theirs"""
        for p in ("descr_sm_factions.txt", "descr_names.txt", "descr_character.txt", "descr_model_strat.txt", "descr_faction_standing.txt", "descr_lbc_db.txt",
                  "descr_sounds_accents.txt", "descr_sounds_db.xml", "descr_offmap_models.txt", "descr_movies_tracks.xml", "descr_campaign_ai_db_ex.xml"):
            t = rd(SD, p)
            for f in REALMS:
                self.assertRegex(t, rf"\b{f}\b", p)
        music = rd(SD, "world", "maps", "base", "descr_sounds_music_types.txt")      # a map rebuild dropped them once
        self.assertRegex(music, r"(?m)^factions .*\banduin sudmerigo numeriil\b")

    def test_wars(self):
        rel = lambda a: re.search(rf"(?m)^faction_relationships \t{a}, at_war_with \t(.*)$", self.strat)[1].split(", ")
        for f in REALMS:
            self.assertIn("lizards", rel(f)); self.assertIn("undead", rel(f))
            self.assertNotIn("commonwealth", rel(f))

    def test_never_shuffled(self):
        d = rd(SC, "start_shuffle_data.nut", enc="utf-8")
        for f in REALMS:
            self.assertNotRegex(re.search(r"(?s)(?:groups|GROUPS).*?\n\s*\]\n", d)[0], rf'"{f}"')

    def test_scripts_know_them(self):
        for p in ("letters_data.nut", "court.nut", "realm_data.nut", "region_map_colours.nut"):
            for f in REALMS:
                self.assertRegex(rd(SC, p, enc="utf-8"), rf"\b{f}\b", p)


class TestSymbols(unittest.TestCase):
    def test_own_flag_cell_each(self):
        idx = {}
        for b in re.split(r"(?m)^(?=faction\s)", rd(SD, "descr_sm_factions.txt"))[1:]:
            m = re.search(r"standard_index\s+(\d+)", b)
            idx.setdefault(m[1], set()).add(re.match(r"faction\s+(\w+)", b)[1])
        self.assertEqual(sorted(map(sorted, (v for v in idx.values() if len(v) > 1))), [["forest", "ratclans"], ["rhun", "variags"]])   # as before
        for f, (_file, _cell, i, _c, _t) in SY.T.items():
            self.assertEqual(idx[str(i)], {f})

    def test_flag_emblem_is_the_users(self):
        """each flag cell still shows the emblem of the user's symbolsN.tga (both reduced to 32 x 32 grey on the same ground)"""
        import numpy as np
        from PIL import Image, ImageFilter
        def small(im):
            g = Image.new("RGBA", im.size, (90, 90, 90, 255)); g.alpha_composite(im)
            return np.asarray(g.convert("L").resize((32, 32), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1)), float)
        docs = os.path.join(SD, "..", "docs", "factionsymbols")
        cells = {(n, r, c): Image.open(f"{docs}/symbols{n}.tga").convert("RGBA").crop((c * 64, r * 64, c * 64 + 64, r * 64 + 64))
                 for n in {v[1][0] for v in SY.T.values()} for r in (0, 1) for c in (0, 1)}
        crop = lambda im: im.crop(im.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox() or (0, 0, 64, 64))
        for f, (_i, cell, i, _c, _t) in SY.T.items():
            sh = Image.open(f"{SD}/banners/symbols{i // 4 + 1}.tga").convert("RGBA"); w = sh.width // 2; r, c = divmod(i % 4, 2)
            mine = small(crop(sh.crop((c * w, r * w, c * w + w, r * w + w))))
            best = min(cells, key=lambda k: abs(small(crop(cells[k])) - mine).mean())
            self.assertEqual(best, cell, f)

    def test_every_symbol_file(self):
        for f in SY.T:
            for p in (f"menu/symbols/fe_buttons_48/symbol48_{f}.tga", f"menu/symbols/fe_buttons_24/symbol24_{f}.tga", f"models_strat/symbol_{f}.cas"):
                self.assertTrue(os.path.exists(f"{SD}/{p}"), p)


class TestSejmMuster(unittest.TestCase):
    """the rules run in game (script/dev/legion_live_hooks.nut, sejmTask); here: the old levy is gone"""
    def test_no_levy_left(self):
        for p in glob.glob(SC + "/*.nut"):
            t = rd(p, enc="utf-8")
            if not p.endswith(("army_sort_data.nut", "castle_data.nut", "start_garrison_data.nut", "recruit_groups.nut",
                                   "invasion_rosters.nut")):   # generated: the Numeriil recruit the patrolmen themselves
                self.assertNotIn("tw_sejm_levy", t, p)
        self.assertNotIn("raiseLevy", rd(SC, "sejm.nut", enc="utf-8"))
        self.assertIn("Sejm Muster", rd(SC, "sejm_data.nut", enc="utf-8"))


if __name__ == "__main__":
    unittest.main()
