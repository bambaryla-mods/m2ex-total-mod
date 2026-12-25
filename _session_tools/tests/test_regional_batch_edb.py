"""Regional batch Task 8: recruitment - EDB lines, resources, nation data, castles (plan 2026-11-28, Task 8).
The real SS6.3 files are checked AFTER `python -m regional_batch.apply --edb --apply`; the text transforms are checked
on their own (pure functions)."""
import os, re, sys, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models"), os.path.join(HERE, "..", "me_build")]
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
rd = lambda p, e="latin-1": open(p, encoding=e, newline="").read()
NEW = ["bohemia", "austria", "bavaria", "romania", "vlach", "albania", "bosnia", "croatia", "genoa", "florence",
       "naples", "papal", "karaman", "tatars"]


# the user's comment batches of 2026-12-02..08 deleted three of the 164 units and moved ten to another tier
DELETED_SINCE = {"Croatian Heavy Lancers", "Neapolitan Heavy Handgunners", "Papal Heavy Swords"}
RETIERED = {"Bohemian Light Spears": "prof", "Bohemian Medium Spears": "militia", "Bohemian Medium Horse": "elite",
            "Bohemian Heavy Lancers": "prof", "Austrian Light Two-Handers": "elite", "Bavarian Medium Swords": "elite",
            "Bavarian Medium Billmen": "elite", "Romanian Heavy Archers": "prof", "Papal Light Swords": "prof",
            "Papal Heavy Handgunners": "militia"}


def keep_levels(edb):
    """recruit lines inside the castle_keep chain -> list of (level, line)"""
    out, lvl, inside = [], None, False
    for l in edb.splitlines():
        if l.startswith("building castle_keep"):
            inside = True
        elif inside and re.match(r"^building\s", l):
            inside = False
        if inside:
            m = re.match(r"^\s*(keep_\w+)", l)
            if m:
                lvl = m.group(1)
            if "recruit_pool" in l:
                out.append((lvl, l))
    return out


class TestEdbTransforms(unittest.TestCase):
    def test_declare_and_undeclare(self):
        from regional_batch import edb
        t = "x\r\nhidden_resources a b prot_x\r\ny\r\n"
        t2 = edb.declare(t, ["prot_bohemia", "prot_x"])
        self.assertIn("hidden_resources a b prot_x prot_bohemia\r\n", t2)
        self.assertEqual(edb.undeclare(t2, ["prot_bohemia"]), t)

    def test_strip_lines_only_ours(self):
        from regional_batch import edb
        t = ('a\r\n        recruit_pool "Bohemian Light Spears" 1 0.2 2 0 requires factions { commonwealth, }\r\n'
             '        recruit_pool "Bohemian Light Spears Extra" 1 0.2 2 0 requires x\r\nb\r\n')
        self.assertEqual(edb.strip_lines(t, ["Bohemian Light Spears"]),
                         'a\r\n        recruit_pool "Bohemian Light Spears Extra" 1 0.2 2 0 requires x\r\nb\r\n')

    def test_store_edit_retire_and_retier(self):
        from regional_batch import edb
        store = [{"unit": "Sicilian Light Halberds", "tier": "militia", "cond": "c and hidden_resource cw_mil", "ini": 2.0,
                  "gain": 0.5, "max": 4.0, "xp": 0, "chain": "barracks"},
                 {"unit": "Aragonese Archers", "tier": "prof", "ini": 1.0, "gain": 0.25, "max": 2.0, "xp": 0, "chain": "barracks",
                  "cond": "factions { commonwealth, } and hidden_resource prot_aragon and hidden_resource region_full and hidden_resource region_noncap"},
                 {"unit": "Other", "tier": "prof", "cond": "z", "ini": 1, "gain": 1, "max": 1, "xp": 0, "chain": "b"}]
        new, saved = edb.store_edit(store, retire=["Sicilian Light Halberds"], elite=["Aragonese Archers"], ours=[])
        self.assertEqual([r["unit"] for r in new], ["Aragonese Archers", "Other"])
        a = new[0]
        self.assertEqual(a["tier"], "elite")
        self.assertIn("hidden_resource region_cap", a["cond"])
        self.assertNotIn("region_noncap", a["cond"])
        self.assertEqual((a["ini"], a["gain"], a["max"]), (1, 0.1, 1))
        self.assertEqual(edb.store_restore(new, saved), store)

    def test_stale_keep_records_dropped(self):
        """2026-11-29: after a unit rename (Croatian Mounted Archers -> Arquebusiers) the Keep store still offered the
        old type; a recruit line for a type the EDU does not have is always wrong (load crash) - dropped on apply"""
        from regional_batch import edb
        store = [{"unit": "Gone Unit", "tier": "prof"}, {"unit": "Kept Unit", "tier": "prof"}]
        t = ('a\r\n        recruit_pool "Gone Unit"  1 0.2 2 0 requires x\r\n'
             '        recruit_pool "Kept Unit"  1 0.2 2 0 requires x\r\nb\r\n')
        new_store, new_t, gone = edb.drop_stale(store, t, {"Kept Unit", "Other"})
        self.assertEqual([r["unit"] for r in new_store], ["Kept Unit"])
        self.assertNotIn("Gone Unit", new_t)
        self.assertIn("Kept Unit", new_t)
        self.assertEqual(gone, ["Gone Unit"])

    def test_rosters_follow_the_realm_restructure(self):
        from regional_batch import edb
        R = {"Venice": {"id": "venice", "regions": ["Dalmatia"]}, "HRE": {"id": "hre", "regions": ["Franconia", "Swabia"]},
             "Kipchaks": {"id": "kipchaks", "regions": ["Wild Fields", "Crimea"]}, "Milan": {"id": "milan", "regions": ["Lombardy"]},
             "Denmark": {"id": "denmark", "regions": ["Denmark"]}}
        new, saved = edb.rosters_edit(R)
        self.assertEqual(new["Venice"]["regions"], ["Emilia-Romagna"])
        self.assertEqual(new["HRE"]["regions"], ["Franconia"])
        self.assertEqual(new["Kipchaks"]["regions"], ["Wild Fields"])
        self.assertEqual(new["Milan"]["regions"], ["Milano"])
        self.assertEqual(new["Denmark"]["regions"], ["Denmark"])
        self.assertEqual(edb.rosters_restore(new, saved), R)


class TestEdbTextRoundTrip(unittest.TestCase):
    """final review minor 2026-11-29: no apply-twice / remove round trip for the EDB text (done in memory on the live
    EDB, before castle_keep moves the lines)"""
    @need("CRPFR")
    def test_apply_twice_and_remove(self):
        import me_protectorates as mp
        from regional_batch import edb
        rows = edb.unit_rows()
        types = [r["type"] for r in rows]
        live = rd(os.path.join(SD, "export_descr_buildings.txt"))
        e0 = edb.undeclare(edb.strip_lines(live, types), edb.NEW_RES)
        edu = rd(os.path.join(SD, "export_descr_unit.txt"))
        f = lambda t: mp._add_lines(edb.declare(edb.strip_lines(t, types), edb.NEW_RES), edu, {"units": rows})[0]
        e1 = f(e0)
        self.assertNotEqual(e1, e0)
        self.assertEqual(f(e1), e1)                                       # apply twice = apply once
        self.assertEqual(edb.undeclare(edb.strip_lines(e1, types), edb.NEW_RES), e0)   # remove undoes apply


class TestTransaction(unittest.TestCase):
    """final review minor 2026-11-29: edb.apply wrote the EDB, nut, rosters and store before the chain; a failing chain
    step left them half-done. Every file the step (and its chain) writes is put back on any failure."""
    def test_failure_restores_every_file(self):
        import tempfile, shutil
        from regional_batch import edb
        d = tempfile.mkdtemp()
        try:
            a, b, c = (os.path.join(d, n) for n in ("a.txt", "b.txt", "new.txt"))
            open(a, "wb").write(b"A\r\n"); open(b, "wb").write(b"B")
            def step():
                open(a, "wb").write(b"changed"); open(c, "wb").write(b"created"); os.remove(b)
                raise RuntimeError("chain step failed")
            with self.assertRaises(RuntimeError):
                edb.transaction([a, b, c], step)
            self.assertEqual(open(a, "rb").read(), b"A\r\n")
            self.assertEqual(open(b, "rb").read(), b"B")
            self.assertFalse(os.path.exists(c))
            self.assertEqual(edb.transaction([a], lambda: open(a, "wb").write(b"ok") and "done"), "done")
            self.assertEqual(open(a, "rb").read(), b"ok")
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestFullRollback(unittest.TestCase):
    def test_rosters_the_realms_area_must_finish(self):
        """final review 2026-11-29: a full --remove runs edb before realms; Milan's 'Lombardy' and HRE's 'Swabia' cannot
        be restored while the realms area is applied, and were then lost. They are parked and realms.remove finishes."""
        from regional_batch import edb, realms
        R = {"Venice": {"id": "venice", "regions": ["Dalmatia"]}, "HRE": {"id": "hre", "regions": ["Franconia", "Swabia"]},
             "Milan": {"id": "milan", "regions": ["Lombardy"]}, "Kipchaks": {"id": "kipchaks", "regions": ["Wild Fields", "Crimea"]}}
        new, saved = edb.rosters_edit(R)
        known_now = {"Dalmatia", "Franconia", "Wild Fields", "Crimea", "Milano", "Bavaria", "Emilia-Romagna"}
        now, pending = edb.split_restore(new, saved, known_now)
        self.assertEqual(sorted(pending), ["HRE", "Milan"])
        self.assertEqual(now["Venice"]["regions"], ["Dalmatia"])
        self.assertEqual(now["Milan"]["regions"], ["Milano"])
        self.assertEqual(realms.finish_rosters(now, pending), R)

    def test_reapply_takes_the_pending_originals_back(self):
        """edb remove + apply (a unit renamed, 2026-11-29): the fresh apply must own the parked originals again,
        else the next remove would never restore Milan/HRE"""
        from regional_batch import edb
        R = {"HRE": {"id": "hre", "regions": ["Franconia", "Swabia"]}, "Milan": {"id": "milan", "regions": ["Lombardy"]},
             "Venice": {"id": "venice", "regions": ["Dalmatia"]}}
        new, saved = edb.rosters_edit(R)
        now, pending = edb.split_restore(new, saved, {"Dalmatia", "Franconia", "Milano", "Emilia-Romagna"})
        again, saved2 = edb.rosters_edit(now)
        full = edb.merge_pending(saved2, pending)
        self.assertEqual(edb.rosters_restore(again, full), R)


class TestGeneratorFollowsManifest(unittest.TestCase):
    def test_include_rb_follows_the_edb_manifest(self):
        """final review 2026-11-29: INCLUDE_RB was hard-coded True, so any later protectorate_data regeneration (ME,
        TESTWUP, Poland tools) brought the 14 nations back after edb.remove"""
        import tempfile, protectorate_build as pb
        R = json.load(open(os.path.join(HERE, "..", "protectorate_rosters.json"), encoding="utf-8"))["nations"]
        d = tempfile.mkdtemp()
        old = (pb.INCLUDE_RB, pb.RB_MANIFEST)
        try:
            pb.INCLUDE_RB, pb.RB_MANIFEST = None, os.path.join(d, "manifest.json")
            self.assertNotIn("bohemia = {", pb.protectorate_data({"rosters": R}))
            json.dump({"edb": {"types": []}}, open(pb.RB_MANIFEST, "w"))
            self.assertIn("bohemia = {", pb.protectorate_data({"rosters": R}))
        finally:
            pb.INCLUDE_RB, pb.RB_MANIFEST = old


class TestEdbApplied(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch.apply import load_manifest
        cls.M = load_manifest(SS)
        if not cls.M.get("edb"):
            raise unittest.SkipTest("edb area not applied")
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
        cls.keep = keep_levels(cls.edb)
        edu = rd(os.path.join(SD, "export_descr_unit.txt"))
        have = set(re.findall(r"(?m)^type[ \t]+(.+?)[ \t]*(?:;.*)?\r?$", edu))
        cls.types = [t for t in cls.M["units"]["types"] if t not in DELETED_SINCE]
        assert not set(cls.types) - have, sorted(set(cls.types) - have)
        cls.nut = rd(os.path.join(SS, "script", "ss63", "protectorate_data.nut"), "utf-8")
        cls.cdata = rd(os.path.join(SS, "script", "ss63", "castle_data.nut"), "utf-8")

    def test_lines_per_unit(self):
        mu = self.M["units"]
        tiers = dict(mu["tiers"], **RETIERED)
        first = {"militia": "keep_motte", "prof": "keep_castle", "elite": "keep_citadel"}
        for t in self.types:
            mine = [(lv, l) for lv, l in self.keep if f'"{t}"' in l]
            self.assertTrue(mine, t)
            nid = mu["nations"][t]
            for lv, l in mine:
                self.assertIn("factions { commonwealth, }", l, t)
                self.assertIn(f"hidden_resource prot_{nid}", l, t)
                self.assertIn("hidden_resource region_full", l, t)
            self.assertEqual(mine[0][0], first[tiers[t]], t)
            outside = [l for l in self.edb.splitlines() if f'recruit_pool "{t}"' in l]
            self.assertEqual(len(outside), len(mine), t)              # nothing left outside the Keep

    def test_resources_declared(self):
        names = re.search(r"(?m)^hidden_resources\s+([^\r\n]*)", self.edb).group(1).split()
        self.assertEqual(len(names), len(set(names)))
        for n in NEW:
            self.assertIn(f"prot_{n}", names)

    def test_region_nation_map(self):
        rn = dict(re.findall(r'\["([^"]+)"\] = "([^"]+)"', self.nut))
        self.assertEqual(len(re.findall(r'\["([^"]+)"\] = ', self.nut)), len(rn))      # one nation per region
        for rid, nid in (("Prague", "bohemia"), ("Vienna", "austria"), ("Munich", "bavaria"), ("Baia", "romania"),
                         ("Brasov", "vlach"), ("Durazzo", "albania"), ("Bobovac", "bosnia"), ("Zagreb", "croatia"),
                         ("Genoa", "genoa"), ("Florence", "florence"), ("Naples", "naples"), ("Rome", "papal"),
                         ("Iconium", "karaman"), ("Caffa", "tatars"), ("Venice", "venice"), ("Frankfurt", "hre"),
                         ("Oleshe", "kipchaks"), ("Milan", "milan")):
            self.assertEqual(rn.get(rid), nid, rid)
        for n in NEW:
            self.assertRegex(self.nut, r'(?m)^\s+%s = \{ label = "[^"]+", title = "[^"]+", res = "prot_%s"' % (n, n))

    def test_castle_sites(self):
        for prov in ("Prague", "Vienna", "Munich", "Baia", "Brasov", "Durazzo", "Bobovac", "Zagreb", "Genoa", "Florence",
                     "Naples", "Rome", "Iconium", "Caffa", "Venice"):
            m = re.search(r'"%s_Province" : \{[^\n]*site = (null|\[\d+, \d+\])' % prov, self.cdata)
            self.assertTrue(m, prov)
            self.assertNotEqual(m.group(1), "null", prov)

    def test_sicily_retired_and_aragonese_archers_elite(self):
        self.assertFalse([l for l in self.edb.splitlines() if 'recruit_pool "Sicilian Light Halberds"' in l])
        ar = [(lv, l) for lv, l in self.keep if '"Aragonese Archers"' in l]
        self.assertTrue(ar)
        self.assertEqual(ar[0][0], "keep_citadel")
        # castle_keep normalises the tier gates away (the Keep level carries the tier); the pool is the tier rebalance's
        # elite one (2026-12-07)
        self.assertRegex(ar[0][1], r'"Aragonese Archers"\s+1\s+0\.085\s+2\s')

    def test_research_groups_list_new_units(self):
        """final review minor 2026-11-29: gen_research_data was not in the chain, so research_groups.nut (school research
        proposals) never listed the 164 new units"""
        t = rd(os.path.join(SS, "script", "ss63", "research_groups.nut"), "utf-8")
        missing = [ty for ty in self.types if f'"{ty}"' not in t]
        self.assertFalse(missing[:5], len(missing))

    def test_orders_untouched(self):
        self.assertIn("order_montesa", self.edb)


if __name__ == "__main__":
    unittest.main()
