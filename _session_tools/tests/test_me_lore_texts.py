"""ME plan 5 Task 3 (rev. 2): live player texts match Part G (me_build/me_lore_texts.py)."""
import os, re, sys, shutil, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.abspath(os.path.join(HERE, ".."))
sys.path[:0] = [ST, os.path.join(ST, "me_build")]
TXT = os.path.join(ST, "..", "data", "text")
FILES = ["historic_events.txt", "export_units.txt", "expanded.txt", "export_vnvs.txt", "export_ancillaries.txt",
         "campaign_descriptions.txt"]
BANNED = [r"Afrimerica", r"Amazon", r"Olinda", r"Pernambuco", r"\bNatal\b", r"Cuban", r"second expeditionary",
          r"serve the Ondonti", r"Elven exile"]


def entries(name):
    t = open(os.path.join(TXT, name), encoding="utf-16").read()
    return {m.group(1): m.group(2) for m in re.finditer(r"(?m)^\{([^}]+)\}([^\r\n]*)", t)}


class TestLoreTexts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.E = {f: entries(f) for f in FILES}

    def test_no_stale_text(self):
        bad = []
        for f, E in self.E.items():
            for k, v in E.items():
                if f == "export_ancillaries.txt" and k.startswith("region_"):
                    continue                      # region titles of removed provinces: never shown
                for w in BANNED:
                    if re.search(w, v, re.I):
                        bad.append((f, k, w))
        self.assertEqual(bad, [])

    def test_ondonti_pure_orcs(self):
        v = self.E["campaign_descriptions.txt"]["IMPERIAL_CAMPAIGN_ONDONTI_DESCR"]
        self.assertNotIn("Rhudaur", v)

    def test_galadhrim_not_noldor(self):
        he = self.E["historic_events.txt"]
        for k in ("GALADHRIM_KING_EVENT_BODY", "GALADHRIM_KING_EVENT_TITLE", "GALADHRIM_REGENT_EVENT_BODY"):
            self.assertNotIn("Noldor", he[k], k)
        self.assertIn("Galadhrim", he["GALADHRIM_KING_EVENT_BODY"])
        self.assertNotIn("Noldor", he["ARNOR_REGENT_EVENT_BODY"])
        for k, v in self.E["export_vnvs.txt"].items():
            if k.endswith(("_Denmark", "_Denmark_desc", "_Denmark_effects_desc")) or k == "Blood_Galadhrim":
                self.assertNotIn("Noldor", v, k)
        an = self.E["export_ancillaries.txt"]
        for k in [k for k in an if k.startswith(("lorien_", "crown_galadhrim", "arrows_lorien", "shield_lorien", "banner_lorien"))]:
            self.assertNotIn("Noldor", an[k], k)
        cd = self.E["campaign_descriptions.txt"]
        for k in ("IMPERIAL_CAMPAIGN_GALADHRIM_TITLE", "IMPERIAL_CAMPAIGN_GALADHRIM_DESCR", "IMPERIAL_CAMPAIGN_ELDAR_DESCR",
                  "IMPERIAL_CAMPAIGN_ARNOR_DESCR", "IMPERIAL_CAMPAIGN_SILVAN_DESCR"):
            self.assertNotIn("Noldor", cd[k], k)

    def test_unit_names_follow_their_people(self):
        """user 2026-11-25: 'Galadhrim have their names as galadhrim, noldor as noldor' (shown names): no unit outside the Noldor faction
        (noldor) is NAMED Noldor/Ñoldor"""
        edu = open(os.path.join(TXT, "..", "export_descr_unit.txt"), encoding="latin-1").read()
        home = {}
        for b in re.split(r"\r?\n(?=type\s)", edu):
            d = re.search(r"(?m)^dictionary\s+([^;\s]+)", b)
            o = re.search(r"(?m)^ownership\s+([^\r\n;]*)", b)
            if d and o:
                home.setdefault(d.group(1).lower(), o.group(1).split(",")[0].strip())
        bad = [(k, v) for k, v in self.E["export_units.txt"].items()
               if not k.lower().endswith(("_descr", "_descr_short")) and re.search(r"[NÑ]oldor", v)
               and home.get(k.lower(), "noldor") != "noldor"]
        self.assertEqual(bad, [])

    def test_imperium_lands_in_mesopotamia(self):
        # Judea until the faction moves gave them Baghdad, Basra and Mosul (2026-12-18, surge_texts.py)
        for t in (self.E["historic_events.txt"]["ESC_IMPERIUM_BODY"],
                  self.E["campaign_descriptions.txt"]["IMPERIAL_CAMPAIGN_IMPERIUM_DESCR"]):
            self.assertIn("Mesopotamia", t)
            self.assertNotIn("Judea", t)

    def test_revert_roundtrip(self):
        import me_lore_texts as ml
        d = tempfile.mkdtemp()
        try:
            for f in FILES:
                shutil.copy2(os.path.join(TXT, f), d)
            if os.path.exists(ml.MANIFEST):             # start from the texts as they were before the apply
                shutil.copy2(ml.MANIFEST, os.path.join(d, "live.json"))
                ml.revert(text_dir=d, manifest=os.path.join(d, "live.json"))
            before = {f: open(os.path.join(d, f), "rb").read() for f in FILES}
            man = ml.apply(False, text_dir=d, manifest=os.path.join(d, "m.json"))
            self.assertGreater(sum(len(v) for v in man.values()), 40)
            ml.revert(text_dir=d, manifest=os.path.join(d, "m.json"))
            for f in FILES:
                self.assertEqual(open(os.path.join(d, f), "rb").read(), before[f], f)
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
