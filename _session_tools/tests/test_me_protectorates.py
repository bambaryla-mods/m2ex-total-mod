"""Plan 4b Tasks 2-5 (rev. 2): Commonwealth Middle-earth protectorates (me_build/me_protectorates.py)."""
import os, sys, re, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "me_build"), os.path.join(ST, "unit_models")]
SD = os.path.join(ST, "..", "data")
KEYS = ["rohan", "eriador", "dale", "erebor",
        "khazad_dum", "dorwinion", "enedwaith", "imladris", "lorien", "woodland", "anduin"]


def rd(p):
    return open(p, encoding="latin-1", newline="").read()


def block(edu, t):
    return re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % re.escape(t), edu).group(0)


class TestBuild(unittest.TestCase):
    """build() over the live text, in memory (nothing written)."""
    @classmethod
    def setUpClass(cls):
        import me_protectorates as mp, me_prot_roster as pr, cw_tiers
        cls.mp, cls.pr, cls.ct = mp, pr, cw_tiers
        cls.edu0, cls.edb0 = rd(os.path.join(SD, "export_descr_unit.txt")), rd(os.path.join(SD, "export_descr_buildings.txt"))
        man = mp.load_manifest()
        if man:                                   # live already applied: start from the reverted text
            cls.edu0, cls.edb0 = mp.revert(cls.edu0, cls.edb0, man)
        cls.R = mp.ours(pr.roster())          # the Foreign Legion nations are legion_nations.py's
        cls.B = mp.build(cls.edu0, cls.edb0, cls.R, None)

    def new_lines(self):
        return [l for l in self.B["edb"].split("\n") if re.search(r"hidden_resource prot_(%s)\b" % "|".join(KEYS), l)]

    def test_ownership_only_change(self):
        for u in self.R["units"]:
            a, b = block(self.edu0, u["type"]), block(self.B["edu"], u["type"])
            own_a = re.search(r"(?m)^ownership[ \t]+([^\r\n;]*)", a).group(1)
            own_b = re.search(r"(?m)^ownership[ \t]+([^\r\n;]*)", b).group(1)
            if "commonwealth" in own_a:                 # a later unit that was the Commonwealth's from the start
                self.assertEqual(b, a, u["type"])
                continue
            self.assertEqual([x.strip() for x in own_b.split(",")][-1], "commonwealth", u["type"])   # appended LAST
            self.assertEqual(b.replace(", commonwealth", "", 1), a, u["type"])

    def test_lines_gated(self):
        L = self.new_lines()
        tier = {u["type"]: u["tier"] for u in self.R["units"]}
        nat = {u["type"]: u["nation_id"] for u in self.R["units"]}
        seen = set()
        for l in L:
            name = re.search(r'recruit_pool\s+"([^"]+)"', l).group(1)
            seen.add(name)
            self.assertIn("factions { commonwealth, }", l)
            self.assertIn(f"hidden_resource prot_{nat[name]}", l)
            self.assertNotIn("hidden_resource school_", l)
            for g in self.ct.GATES[tier[name]]:
                self.assertIn(f"hidden_resource {g}", l, l)
            nums = re.search(r'"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+', l).groups()
            self.assertEqual(tuple(float(x) for x in nums), tuple(float(x) for x in self.ct.POOLS[tier[name]]), l)
        self.assertEqual(seen, set(tier))

    def test_artillery_prof(self):
        for u in self.R["units"]:
            if u["role"] == "artillery":
                self.assertEqual(u["tier"], "prof")

    def test_boon_runs_in_step(self):
        self.assertEqual(self.B["report"]["boon_mismatches"], 0)

    def test_hidden_resources(self):
        hr = re.search(r"(?m)^hidden_resources([^\r\n]*)", self.B["edb"]).group(1).split()
        for k in KEYS:
            self.assertEqual(hr.count(f"prot_{k}"), 1, k)
        self.assertNotIn("school_renaissance", hr)
        self.assertLessEqual(len(hr), 138)   # 135 after the regional batch, + bm_snow, bm_shore, bm_steppe (2026-12-13); 138 proven in game
        self.assertEqual(self.B["report"]["resources_total"], len(hr))

    def test_school_renaissance_unused(self):
        for p in ("world/maps/base/descr_regions.txt", "world/maps/campaign/imperial_campaign/descr_strat.txt",
                  "world/maps/campaign/imperial_campaign/campaign_script.txt"):
            self.assertNotIn("school_renaissance", rd(os.path.join(SD, p)), p)
        self.assertEqual(self.edb0.count("school_renaissance"), 1)
        sc = os.path.join(ST, "..", "script")
        for root, _, files in os.walk(sc):
            for f in files:
                if f.endswith(".nut"):
                    self.assertNotIn("school_renaissance", open(os.path.join(root, f), encoding="utf-8").read(), f)

    def test_rerun_idempotent_and_drops_stale(self):
        B2 = self.mp.build(self.B["edu"], self.B["edb"], self.R, self.B["manifest"])
        self.assertEqual(B2["edu"], self.B["edu"])
        self.assertEqual(B2["edb"], self.B["edb"])
        drop = self.R["units"][0]
        extra = dict(drop, type="me_clan_axemen", name="Clan Axemen", nation_id="enedwaith", tier="militia", role="sword")
        R3 = {"units": self.R["units"][1:] + [extra], "excluded": []}
        B3 = self.mp.build(self.B["edu"], self.B["edb"], R3, self.B["manifest"])
        self.assertNotIn(f'"{drop["type"]}"', "\n".join(l for l in B3["edb"].split("\n") if "hidden_resource prot_" in l))
        self.assertNotIn("commonwealth", re.search(r"(?m)^ownership[^\r\n]*", block(B3["edu"], drop["type"])).group(0))
        self.assertIn("commonwealth", re.search(r"(?m)^ownership[^\r\n]*", block(B3["edu"], "me_clan_axemen")).group(0))
        self.assertIn('"me_clan_axemen"', B3["edb"])

    def test_revert_roundtrip(self):
        self.assertEqual(self.mp.revert(self.B["edu"], self.B["edb"], self.B["manifest"]), (self.edu0, self.edb0))

    def test_other_factions_untouched(self):
        a = [l for l in self.edb0.split("\n") if "factions { commonwealth, }" not in l and not l.startswith("hidden_resources")]
        b = [l for l in self.B["edb"].split("\n") if "factions { commonwealth, }" not in l and not l.startswith("hidden_resources")]
        self.assertEqual(a, b)


class TestCrlf(unittest.TestCase):
    def test_own_edit_crlf(self):
        """final review 3: on a CRLF EDU the ownership edit silently did nothing"""
        import me_protectorates as mp
        e = "type             x\r\nownership        gondor, slave\r\nera 0\r\n"
        a = mp._own_edit(e, ["x"], True)
        self.assertIn("ownership        gondor, slave, commonwealth\r\n", a)
        self.assertEqual(mp._own_edit(a, ["x"], False), e)


class TestOwnershipSideEffects(unittest.TestCase):
    """rev. 2 A7: plan 2's live check / revert and the Arnor look-check ignore the protectorate's commonwealth token"""
    def test_guns_norm_ignores_cw_token(self):
        import guns_install as gi
        b = "type x\nownership        gondor, slave\nera 0\n"
        self.assertEqual(gi._norm(b.replace("slave", "slave, commonwealth")), gi._norm(b))

    def test_arnor_lookcheck_ignores_cw(self):
        t = open(os.path.join(HERE, "test_me_arnor_lookcheck.py"), encoding="utf-8").read()
        self.assertTrue('o != "commonwealth"' in t, "test_moved_to_eriador must ignore the protectorate's commonwealth")


class TestLivery(unittest.TestCase):
    """Task 3 (rev. 2 A2/A3): commonwealth texture rows, banner rows and cards, on the in-memory build."""
    @classmethod
    def setUpClass(cls):
        import me_protectorates as mp, me_prot_roster as pr
        from modeldb import parse
        cls.mp, cls.parse = mp, staticmethod(parse)
        edu0, edb0 = rd(os.path.join(SD, "export_descr_unit.txt")), rd(os.path.join(SD, "export_descr_buildings.txt"))
        cls.db0 = rd(os.path.join(SD, "unit_models", "battle_models.modeldb"))
        man = mp.load_manifest()
        if man:
            edu0, edb0 = mp.revert(edu0, edb0, man)
            cls.db0 = mp.revert_modeldb(cls.db0, man)
        cls.R = mp.ours(pr.roster())
        cls.edu = mp.build(edu0, edb0, cls.R, None)["edu"]
        cls.db1, cls.rows = mp.texture_rows(cls.R, cls.db0, cls.edu)
        cls.db2, cls.banners = mp.banner_rows(cls.R, cls.db1, cls.edu)

    def ents(self, t):
        E = {}
        for e in self.parse(t)[2]:
            E.setdefault(e["name"].lower(), e)
        return E

    def test_no_commonwealth_texture_gaps(self):
        self.assertTrue(self.mp.cw_gaps(self.db0, self.edu))          # the shared units lack rows before
        self.assertEqual(self.mp.cw_gaps(self.db2, self.edu), {})

    def test_rows_copy_people_livery(self):
        E = self.ents(self.db2)
        fac = {}
        for u in self.R["units"]:
            fac.setdefault(u["type"], u["faction"])
        for m, v in self.rows.items():
            src = v["src"]
            tex = {r[0].lower(): r for r in E[m]["tex"]}
            if src in tex:
                self.assertEqual(tex["commonwealth"][1:], tex[src][1:], m)

    def test_banner_rows_show_people(self):
        E = self.ents(self.db2)
        self.assertTrue(self.banners)
        for m in self.banners:
            f = m[len("banner_"):]
            att = {r[0].lower(): r for r in E[m]["att"]}
            self.assertEqual(att["commonwealth"][1:], att[f][1:], m)
        eu = {r[0].lower(): r for r in E["banner_europa"]["att"]}
        self.assertIn("att_hidden", eu["commonwealth"][1].lower())

    def test_cards_present(self):
        """every roster unit has its card and info picture in the commonwealth folders (live)"""
        copies, missing, conflicts = self.mp.card_copies(self.R)
        self.assertEqual(missing, [])
        self.assertEqual(conflicts, [])
        for u in self.R["units"]:
            for sub, name in (("units", "#%s.tga" % u["dic"]), ("unit_info", "%s_info.tga" % u["dic"])):
                self.assertTrue(self.mp._find(os.path.join(SD, "ui", sub, "commonwealth"), name), (u["type"], sub))

    def test_rerun_keeps_cards(self):
        """final review 1: a re-run planned its card copies before undoing the old ones -> 0 copies, cards deleted.
        Planned with the manifest's own cards treated as absent, the re-run copies every one of them again."""
        man = self.mp.load_manifest()
        if not man:
            self.skipTest("4b not applied")
        dics = {u["dic"].lower() for u in self.R["units"]}         # cards of units deleted or moved away since stay out
        owned = {p for p in set(man["cards_copied"]) | set(man["cards_replaced"])
                 if re.sub(r"^#|_info$", "", os.path.splitext(os.path.basename(p))[0].lower()) in dics}
        self.assertGreater(len(owned), 200)            # 249 since the one Eneidain nation (2026-12-18)
        copies, missing, conflicts = self.mp.card_copies(self.R, owned=owned)
        self.assertEqual({os.path.normcase(d) for _, d in copies} >= {os.path.normcase(p) for p in owned}, True)

    def test_rows_revert_roundtrip(self):
        man = {"rows_added": self.rows, "banner_rows": self.banners}
        self.assertEqual(self.mp.revert_modeldb(self.db2, man), self.db0)


class TestNationsData(unittest.TestCase):
    """Task 4: protectorate_data.nut gains the 17 Middle-earth peoples; the European part stays byte-identical."""
    @classmethod
    def setUpClass(cls):
        import protectorate_build as pb
        cls.pb = pb
        P = {"rosters": json.load(open(os.path.join(ST, "protectorate_rosters.json"), encoding="utf-8"))["nations"]}
        pb.INCLUDE_ME = True
        cls.text = pb.protectorate_data(P)
        pb.INCLUDE_ME = False
        cls.eu = pb.protectorate_data(P)
        pb.INCLUDE_ME = True
        cls.live = open(os.path.join(ST, "..", "script", "ss63", "protectorate_data.nut"), encoding="utf-8").read()

    def test_europe_part_kept(self):
        self.assertEqual(self.live, self.text)          # the live file is the generator's output (EU + ME)
        for l in self.eu.splitlines():
            self.assertIn(l, self.text.splitlines())

    def test_me_nations_in_data(self):
        for k in KEYS:
            self.assertRegex(self.text, r'(?m)^    %s = \{ label = "[^"]+", title = "[^"]+ Protectorate", res = "prot_%s"' % (k, k))
        rn = re.findall(r'(?m)^    \["([^"]+)"\] = "([^"]+)",', self.text)
        ids = [r for r, _ in rn]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(1 for _, n in rn if n in KEYS), 12)
        self.assertEqual(sum(1 for _, n in rn if n == "eneidain"), 7)

    def test_label_text(self):
        rn = dict(re.findall(r'(?m)^    \["([^"]+)"\] = "([^"]+)",', self.text))
        lab = dict(re.findall(r'(?m)^    (\w+) = \{ label = "([^"]+)"', self.text))
        self.assertEqual(lab[rn["Anorien"]], "Eneidain")
        self.assertEqual(lab[rn["Anfalas"]], "Eneidain")
        self.assertNotIn("Dorwinion", " ".join(lab.values()))


class TestChains(unittest.TestCase):
    """Task 5: upgrade chains inside each people, recruit groups, no ME unit in the CW bodyguard tree (live files)."""
    @classmethod
    def setUpClass(cls):
        import me_prot_roster as pr
        cls.R = pr.roster()
        sc = os.path.join(ST, "..", "script", "ss63")
        cls.upg = open(os.path.join(sc, "unit_upgrade_data.nut"), encoding="utf-8").read()
        cls.grp = open(os.path.join(sc, "recruit_groups.nut"), encoding="utf-8").read()
        cls.bg = open(os.path.join(sc, "bodyguard_lines.nut"), encoding="utf-8").read()

    def test_me_chains_inside_people(self):
        fam = dict(re.findall(r'(?m)^    "([^"]+)" : "(protectorate:[^"]+)"', self.upg))
        nxt = dict(re.findall(r'(?m)^    "([^"]+)" : "([^"]+)"$', self.upg.split("cost = {")[0]))
        for u in self.R["units"]:
            self.assertEqual(fam.get(u["type"]), "protectorate:" + u["nation_id"], u["type"])
            if u["type"] in nxt:
                self.assertEqual(fam.get(nxt[u["type"]]), fam[u["type"]], u["type"])

    def test_me_units_in_protectorate_group(self):
        for u in self.R["units"]:
            m = re.search(r'\["%s"\] = \[([^\]]*)\]' % re.escape(u["type"]), self.grp)
            self.assertTrue(m and '"native"' in m.group(1), u["type"])

    def test_no_me_unit_in_bodyguard_tree(self):
        """guard (passes without the feature too: the bodyguard families never read group native)"""
        for u in self.R["units"]:
            self.assertNotIn('"%s"' % u["type"], self.bg, u["type"])


class TestLive(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(os.path.join(ST, "me_build", "me_protectorates_manifest.json")), "4b not applied")
    def test_exclusive_live(self):
        """every CW line a protectorate province could meet is a prot line, except the ones meant for every province:
        refugees (counter-gated), the Battlereme, and the volunteers of the Keep (castle_keep.py drops their gate)"""
        import prot_exclusive as pe
        edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
        new, rep = pe.transform(edb)
        self.assertEqual(rep["removed"], 0)
        a, b = edb.split("\n"), new.split("\n")
        self.assertEqual(len(a), len(b))
        volunteers = {"Battlereme", "Crusader Sergeants", "LuchnikiC", "Merc Cuirassiers", "Outlaw Infantry", "Wolosi",
                      "bord spe", "carlsson cav", "carlsson inf"}
        odd = {re.search(r'"([^"]+)"', x).group(1) for x, y in zip(a, b) if x != y and "event_counter REFUGEE_" not in x}
        self.assertEqual(odd - volunteers, set())


if __name__ == "__main__":
    unittest.main()
