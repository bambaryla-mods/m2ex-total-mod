"""User 2026-11-25: Desert Uruk Camel-Riders get their own name and card (DaC gave them the Black Uruk Warg-Riders'
dictionary, so they showed that name and card)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
T, D = "me_desert_uruk_camel_riders", "me_desert_uruk_camel_riders"


class TestCamelRiders(unittest.TestCase):
    def test_own_dictionary_texts_cards(self):
        edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
        b = re.search(r"(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)" % T, edu).group(0)
        self.assertRegex(b, r"(?m)^dictionary\s+%s\s*$" % D)
        txt = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
        self.assertIn("{%s}Desert Uruk Camel-Riders" % D, txt)
        self.assertIn("{%s_descr}" % D, txt)
        self.assertIn("{%s_descr_short}" % D, txt)
        own = [x.strip() for x in re.search(r"(?m)^ownership\s+([^\r\n]*)", b).group(1).split(",") if x.strip()]
        for f in own:
            self.assertTrue(os.path.exists(os.path.join(SD, "ui", "units", f, "#%s.tga" % D)), f)
            self.assertTrue(os.path.exists(os.path.join(SD, "ui", "unit_info", f, "%s_info.tga" % D)), f)
        # the warg riders keep theirs
        w = re.search(r"(?ms)^type\s+me_black_uruk_warg_riders\s*$.*?(?=^type\s|\Z)", edu).group(0)
        self.assertRegex(w, r"(?m)^dictionary\s+me_black_uruk_wargs\s*$")


if __name__ == "__main__":
    unittest.main()
