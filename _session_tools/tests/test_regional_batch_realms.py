"""Regional batch Task 5: the Italian/Adriatic realm restructure (checked on the real, applied SS6.3 data)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
NUT = os.path.join(SS, "script", "ss63")
rd = lambda p, e="utf-8": open(p, encoding=e, newline="").read()

EXPECT = {
    "Milano": {"Milan", "Ajaccio"}, "Emilia-Romagna": {"Venice", "Aquileia"}, "Tuscany": {"Bologna", "Florence"},
    "Liguria": {"Genoa", "Pisa", "Bastia"}, "Lazio": {"Rome", "Ancona", "Rimini"}, "Dalmatia": {"Zagreb", "Zara"},
    "Bosnia": {"Bobovac", "Ragusa"}, "Bavaria": {"Munich", "Augsburg", "Staufen", "Regensburg"},
}
IDS = {"Milano": "Milan", "Emilia-Romagna": "Venice", "Tuscany": "Florence", "Liguria": "Genoa", "Lazio": "Rome",
       "Dalmatia": "Zagreb", "Bosnia": "Bobovac", "Bavaria": "Munich"}


class TestRealms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from regional_batch import realms
        cls.r = realms
        t = rd(os.path.join(NUT, "realm_data.nut"))
        cls.rows = {m.group(2): (m.group(1), {p.replace("_Province", "") for p in re.findall(r'"([^"]+)"', m.group(3))})
                    for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]*)\] \}', t)}
        cls.rd_text = t

    def test_realms_after(self):
        for name, provs in EXPECT.items():
            self.assertIn(name, self.rows)
            self.assertEqual(self.rows[name][1], provs, name)
            self.assertEqual(self.rows[name][0], IDS[name], name)
        for gone in ("Lombardy", "Corsica", "Swabia"):
            self.assertNotIn(gone, self.rows)
        allp = [p for _, ps in self.rows.values() for p in ps]
        self.assertEqual(len(allp), len(set(allp)))

    def test_dubrovnik(self):
        self.assertRegex(rd(os.path.join(NUT, "settlement_text_data.nut")), r'"Ragusa" : "Dubrovnik"')
        names = rd(os.path.join(SS, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), "utf-16")
        self.assertRegex(names, r"\{Ragusa\}Dubrovnik")
        self.assertRegex(self.rd_text, r'"Ragusa" : "Dubrownik"')

    def test_ragusa_province_label(self):
        """final review minor 2026-11-29: the province label still read 'Dalmatia' (now Croatia's realm) though Ragusa
        belongs to Bosnia; province labels of single towns use the town name (Zara_Province = Zara)"""
        from regional_batch import realms
        t = "{Ragusa}Ragusa\r\n{Ragusa_Province}Dalmatia\r\n{Zara_Province}Zara\r\n"
        self.assertEqual(realms.rename_ragusa(t), "{Ragusa}Dubrovnik\r\n{Ragusa_Province}Dubrovnik\r\n{Zara_Province}Zara\r\n")
        names = rd(os.path.join(SS, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), "utf-16")
        self.assertRegex(names, r"\{Ragusa_Province\}Dubrovnik")
        from regional_batch.apply import load_manifest
        h = load_manifest(SS)["realms"]["hash"]
        rel = os.path.relpath(realms.NAMES_TXT, SS)
        self.assertEqual(h[rel], realms.md5(realms.NAMES_TXT))           # remove stays possible

    def test_polish_words_genitives(self):
        for name, pl in (("Milano", "Mediolan"), ("Emilia-Romagna", "Emilia-Romania"), ("Tuscany", "Toskania"),
                         ("Bavaria", "Bawaria")):
            self.assertRegex(self.rd_text, r'"%s" : "%s"' % (re.escape(name), re.escape(pl)))
            self.assertRegex(rd(os.path.join(NUT, "realm_words.nut")), r'"%s" : "' % re.escape(name))
            self.assertRegex(rd(os.path.join(NUT, "region_genitive.nut")), r'"%s" : "' % re.escape(name))
            self.assertRegex(rd(os.path.join(NUT, "unit_name_data.nut")), r'"%s" : "' % re.escape(name))

    def test_old_ancillaries_kept(self):
        bk = os.path.join(SS, "data", "_backup_regional_batch_2026-11-28", "realms", "export_descr_ancillaries.txt")
        old = set(re.findall(r"(?im)^ancillary\s+(\S+)", rd(bk, "latin-1")))
        now = set(re.findall(r"(?im)^ancillary\s+(\S+)", rd(os.path.join(SS, "data", "export_descr_ancillaries.txt"), "latin-1")))
        self.assertFalse(old - now, sorted(old - now)[:5])
        self.assertIn("region_Florence", now)

    def test_remove_is_possible(self):
        plan = self.r.remove_plan(SS)
        self.assertTrue(plan["ok"], plan["problems"])
        self.assertGreaterEqual(len(plan["files"]), 8)


if __name__ == "__main__":
    unittest.main()
