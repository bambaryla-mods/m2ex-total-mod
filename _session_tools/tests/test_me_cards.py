"""Unit cards of the Middle-earth imports (me_ / gun_ / '<type> me'), 2026-11-25 (user: 'there were some unit cards
missing on the imported units'): rebels (slave) look in ui/units/slave + ui/unit_info/slave, and a mercenary (pool unit or
mercenary_unit attribute) in ui/units/mercs + ui/unit_info/merc. Faction folders were complete; those two were not."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


def ls(rel):
    p = os.path.join(SD, *rel.split("/"))
    return {f.lower() for f in os.listdir(p)} if os.path.isdir(p) else set()


def imports():
    edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
    mercs = open(os.path.join(SD, "world", "maps", "campaign", "imperial_campaign", "descr_mercenaries.txt"), encoding="latin-1").read()
    pool = {m.strip() for m in re.findall(r"(?m)^\s*unit\s+([^,\r\n]+?)\s*,", mercs)}
    for b in re.split(r"\n(?=type\s)", edu):
        m = re.match(r"type\s+(.*?)\s*$", b.split("\n")[0])
        if not m or not (m.group(1).startswith(("me_", "gun_")) or m.group(1).endswith(" me")):
            continue
        g = lambda k: (re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b) or [0, ""])[1].strip()
        own = [x.strip() for x in g("ownership").split(",") if x.strip()]
        yield m.group(1), g("dictionary").split(";")[0].strip().lower(), own, \
            m.group(1) in pool or "mercenary_unit" in g("attributes")


class TestImportCards(unittest.TestCase):
    def test_rebel_cards(self):
        U, I = ls("ui/units/slave"), ls("ui/unit_info/slave")
        miss = [t for t, d, own, _ in imports() if "slave" in own and ("#" + d + ".tga" not in U or d + "_info.tga" not in I)]
        self.assertEqual(miss, [])

    def test_merc_cards(self):
        U, I = ls("ui/units/mercs"), ls("ui/unit_info/merc")
        miss = [t for t, d, _, merc in imports() if merc and ("#" + d + ".tga" not in U or d + "_info.tga" not in I)]
        self.assertEqual(miss, [])


if __name__ == "__main__":
    unittest.main()
