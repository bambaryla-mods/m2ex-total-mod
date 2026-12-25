"""ME plan 3, Task 5: identity of the new factions (me_build/faction_identity.py), checked on the live files."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
FLAGGED = ["lindon", "noldor", "scros", "duergar", "anduin", "rhudaur"]        # the user's flags
BANNERED = FLAGGED + ["variags"]                                                # own battle banner atlas
TEMPLATE = {"lindon": "egypt", "noldor": "denmark", "scros": "france", "duergar": "moors", "anduin": "scotland",
            "rhudaur": "teutonic_order", "variags": "venice"}


def factions():
    t = open(os.path.join(SD, "descr_sm_factions.txt"), encoding="latin-1").read()
    out = {}
    for m in re.finditer(r"(?m)^faction\s+(\w+)[^\n]*\n(.*?)(?=^;;;;|\Z)", t, re.S):
        g = lambda k, b=m.group(2): (re.search(r"(?m)^%s\s+(.*?)\s*$" % k, b) or [0, ""])[1]
        out[m.group(1)] = {k: g(k) for k in ("symbol", "loading_logo", "standard_index")}
    return out


class TestIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = factions()
        cls.xml = open(os.path.join(SD, "descr_banners_new.xml"), encoding="latin-1").read()

    def test_symbol_models(self):
        for fac in FLAGGED:
            sym = self.f[fac]["symbol"]
            self.assertEqual(sym.lower(), f"models_strat/symbol_{fac}.cas", fac)
            cas = open(os.path.join(SD, sym), "rb").read()
            tex = {"noldor": "eregion"}.get(fac, fac)     # the Noldor were 'eregion' until 2026-12-04; the picture kept its name
            self.assertIn(f"textures\\#banner_symbol_{tex}.tga".encode(), cas)
            self.assertTrue(os.path.getsize(os.path.join(SD, "models_strat", "textures", f"#banner_symbol_{tex}.tga.dds")) > 128)

    def test_loading_logos(self):
        from PIL import Image
        for fac in FLAGGED:
            logo = self.f[fac]["loading_logo"]
            self.assertEqual(logo, f"loading_screen/symbols/symbol128_{fac}.tga", fac)
            self.assertEqual(Image.open(os.path.join(SD, logo)).size, (128, 128))

    def test_standard_index_unique(self):
        idx = {f: int(v["standard_index"]) for f, v in self.f.items()}
        for fac in FLAGGED:
            others = [f for f, i in idx.items() if i == idx[fac] and f != fac]
            self.assertEqual(others, [], fac)
            self.assertLessEqual(idx[fac], 39, fac)

    def test_army_flag_cells(self):
        from PIL import Image
        for fac in FLAGGED:
            i = int(self.f[fac]["standard_index"])
            sheet = os.path.join(SD, "banners", "symbols%d.tga.dds" % (i // 4 + 1))
            im = Image.open(sheet).convert("RGBA")
            w, h = im.size
            k = i % 4
            cell = im.crop(((k % 2) * w // 2, (k // 2) * h // 2, (k % 2 + 1) * w // 2, (k // 2 + 1) * h // 2))
            self.assertGreater(cell.getchannel("A").getextrema()[1], 0, fac)

    def test_banner_textures(self):
        import texio
        for fac in BANNERED:
            for kind in ("faction_banner_%s", "faction_banner_%s_trans", "royal_banner_%s"):
                p = os.path.join(SD, "banners", "textures", (kind % fac) + ".texture")
                tpl = os.path.join(SD, "banners", "textures", (kind % TEMPLATE[fac]) + ".texture")
                self.assertTrue(os.path.exists(p), p)
                im, _ = texio.load(p)
                self.assertEqual((im.size[0] % 4, im.size[1] % 4), (0, 0), p)
                if os.path.exists(tpl):
                    self.assertNotEqual(open(p, "rb").read(), open(tpl, "rb").read(), p)

    def test_anduin_whole_shield(self):
        """user 2026-11-25: Anduin's symbol is its coat of arms itself (no shield-in-a-shield), without the crown"""
        from PIL import Image
        import faction_symbols as FS
        self.assertIn("anduin", FS.WHOLE)
        self.assertGreaterEqual(FS.FLAGS["anduin"][1][1], 150)                # the crop starts below the crown
        for rel in ("menu/symbols/fe_buttons_48/symbol48_anduin.tga", "ui/faction_symbols/anduin.tga"):
            im = Image.open(os.path.join(SD, *rel.split("/"))).convert("RGBA")
            w, h = im.size
            self.assertEqual(im.getpixel((1, 1))[3], 0, rel)                  # outside the shield: transparent
            self.assertEqual(im.getpixel((w // 2, h // 2))[3], 255, rel)      # the shield itself: opaque

    def test_xml_entries(self):
        for block in ("main_spear", "main_infantry", "main_cavalry", "main_missile"):
            b = re.search(r'<Banner Name="%s".*?</Banner>' % block, self.xml, re.S).group(0)
            for fac in BANNERED:
                self.assertRegex(b, r'(?i)Faction="%s" DiffuseMap="banners\\textures\\faction_banner_%s\.texture"' % (fac, fac),
                                 (block, fac))
            self.assertRegex(b, r'Faction="Dunland"', block)
        royal = re.search(r"<RoyalBanner.*?</RoyalBanner>", self.xml, re.S).group(0)
        for fac in BANNERED:
            self.assertRegex(royal, r'(?i)Faction="%s"[^>]*royal_banner_%s\.texture' % (fac, fac), fac)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
