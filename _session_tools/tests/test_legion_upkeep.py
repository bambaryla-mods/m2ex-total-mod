"""King's Legion, Task 1 (docs/superpowers/plans/2026-12-03-kings-legion.md): the 108 legion units cost no upkeep
(stat_cost field 3), and no other EDU block changes."""
import os, re, unittest
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
BAK = os.path.join(MOD, "_backup_kings_legion_2026-12-03", "export_descr_unit.txt")
LEGION = re.compile(r"^(Polonus|Romanus|Britonus|Burgensis) (Militia|Professional|Elite) Legion "
                    r"(Spearmen|Halberdiers|Archers|Crossbowmen|Infantry|Handgunners|Mounted Skirmishers|Light Cavalry|Heavy Cavalry)$")


def blocks(path):
    t = open(path, "rb").read().decode("utf-8", errors="surrogateescape")
    out = {}
    for b in re.split(r"(?m)^(?=type\s)", t):
        m = re.match(r"type\s+(.+?)\s*$", b.split("\n", 1)[0])
        if m:
            out[m.group(1)] = b
    return out


def upkeep(block):
    m = re.search(r"(?m)^stat_cost\s+([^\r\n;]*)", block)
    return int(m.group(1).split(",")[2])


class TestLegionUpkeep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now = blocks(EDU)

    def test_legion_upkeep_zero(self):
        legion = [n for n in self.now if LEGION.match(n)]
        self.assertEqual(len(legion), 108)
        for n in legion:
            self.assertEqual(upkeep(self.now[n]), 0, n)

    @need("_backup_kings_legion_2026-12-03")
    def test_only_stat_cost_changed(self):
        self.old = blocks(BAK)
        self.assertEqual(sorted(self.now), sorted(self.old))
        for n, b in self.now.items():
            if not LEGION.match(n):
                self.assertEqual(b, self.old[n], n)
            else:
                strip = lambda s: re.sub(r"(?m)^stat_cost[^\r\n]*", "", s)
                self.assertEqual(strip(b), strip(self.old[n]), n)


if __name__ == "__main__":
    unittest.main()
