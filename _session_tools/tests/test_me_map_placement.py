"""Factions placed on the world map, checked on the LIVE descr_strat. Since 2026-12-18 the placement is the faction moves
(map/world_sat/faction_moves.py -> ws_stage/faction_moves.json): every moved faction holds its home realm region, the land
it left went to the horde/undead family factions, the arrivers (and the Hell Host) start without land."""
import os, re, sys, unittest
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join("..", "map"), "..", os.path.join("..", "me_build"), os.path.join("..", "unit_models"),
          os.path.join("..", "map", "world_sat")):
    sys.path.insert(0, os.path.join(HERE, p))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
BASE = os.path.join(SS, "data", "world", "maps", "base")
LANDLESS = {"hell", "tanarukk", "europa", "imperium"}           # dormant at start; Rhudaur holds Hudson Bay since 2026-12-18


def province_at():
    """(x, game_y) -> province, from map_regions.tga and the descr_regions colours (settlement pixels: see tiles)"""
    reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB")).astype(int) @ (65536, 256, 1)
    L = [l.split(";")[0].rstrip() for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")]
    col = {}
    for i, l in enumerate(L):
        if re.match(r"\w+_Province$", l):
            for m in L[i + 1:i + 8]:
                q = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", m)
                if q:
                    col[int(q[1]) * 65536 + int(q[2]) * 256 + int(q[3])] = l
                    break
    H = reg.shape[0]
    return lambda x, y: col.get(int(reg[H - 1 - y, x]))


class TestPlacement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import place_factions as pf
        import faction_moves as fm
        cls.pf, cls.fm = pf, fm
        cls.moves = fm.load()
        text = pf.rd(pf.STRAT)
        cls.sections = pf.sections(text)
        own, _ = fm.owners(text)                                   # settlement blocks only
        cls.owner = {s + "_Province": f for s, f in own.items()}
        cls.tiles = pf.settlement_tiles()

    def owned(self, fac):
        """the faction's provinces in section order (capital first)"""
        return [p for p in re.findall(r"(?m)^\s*region\s+(\S+)", self.sections[fac]) if self.owner.get(p) == fac]

    def test_holdings(self):
        self.assertEqual(sorted(self.moves["moved"]), sorted(self.fm.HOMES))
        for fac, home in self.moves["home"].items():
            self.assertEqual(sorted(self.owned(fac)), sorted(p + "_Province" for p in home), fac)
            self.assertEqual(self.owned(fac)[0], self.moves["capital"][fac] + "_Province", fac)   # capital first

    def test_leftover(self):
        """every settlement the moves hand over (vacated land -> family factions, homes) has that owner"""
        self.assertTrue(self.moves["owner"])
        bad = [(s, f, self.owner.get(s + "_Province")) for s, f in self.moves["owner"].items()
               if self.owner.get(s + "_Province") != f]
        self.assertEqual(bad[:5], [], len(bad))

    def test_alive_at_start(self):
        landed = sorted(f for f in self.sections if f != "slave" and f not in LANDLESS)
        self.assertIn("rhudaur", landed)
        for fac in landed:
            s = self.sections[fac]
            self.assertTrue(self.owned(fac), fac)
            self.assertRegex(s, r"(?m)^character\t[^\r\n]*named character, male, leader,", fac)
            self.assertRegex(s, r"(?m)^character\t[^\r\n]*named character, male, heir,", fac)
            self.assertNotRegex(s, r"(?m)^dead_until_resurrected", fac)
        for fac in sorted(LANDLESS):
            self.assertRegex(self.sections[fac], r"(?m)^dead_until_resurrected", fac)
            self.assertEqual(self.owned(fac), [], fac)

    def test_characters_in_own_settlements(self):
        """a moved faction's characters (admirals aside) stand on its own land: in its settlements or its provinces"""
        at = province_at()
        sett = {xy: p for p, xy in self.tiles.items()}
        bad = []
        for fac in self.moves["moved"]:
            for m in re.finditer(r"(?m)^character\t([^\r\n]*)x (\d+), y (\d+)", self.sections[fac]):
                if "admiral" in m.group(1):
                    continue
                xy = (int(m.group(2)), int(m.group(3)))
                p = sett.get(xy) or at(*xy)
                if self.owner.get(p) != fac:
                    bad.append((fac, m.group(1)[:30], xy, p))
        self.assertEqual(bad, [])

    def test_army_units_owned(self):
        """the moved factions field their own units; a unit the faction already fielded before the moves is not
        the moves' doing (Arnor's and Gondor's Rhovanion troops)"""
        import look_battles as lb
        own = lb.ownership()
        pre = self.pf.sections(self.pf.rd(self.fm.SNAP))
        units = lambda s: {t.strip() for t in re.findall(r"(?m)^unit\t+(.+?)\t+exp", s)}
        for fac in self.moves["moved"]:
            for t in sorted(units(self.sections[fac]) - units(pre.get(fac, ""))):        # the two realms of 2026-12-18 are new
                self.assertIn(fac, own.get(t, []), (fac, t))

    def test_adunaim_surge_home(self):
        """The turn-280 Adunaim surge spawns on passable land of the Adunaim's provinces."""
        xy = self.pf.adunaim_surge_coords()
        self.assertTrue(xy)
        land = self.pf.passable_tiles(self.owned("adunaim"))
        self.assertEqual([p for p in xy if p not in land], [])


if __name__ == "__main__":
    unittest.main()
