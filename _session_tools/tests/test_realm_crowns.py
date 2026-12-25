"""Dominion ranks, Task 3 (docs/superpowers/plans/2026-12-02-realm-dominions.md): the 5 dominion crowns in the SS63 REALMS
block of export_descr_ancillaries.txt and their texts. They sit at the END of the block (spec: appended, so no held
ancillary shifts its saved index)."""
import os, re, unittest
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
EDA = os.path.join(MOD, "data", "export_descr_ancillaries.txt")
TXT = os.path.join(MOD, "data", "text", "export_ancillaries.txt")
BAK = os.path.join(MOD, "_backup_dominions_2026-12-02")

NEW = ["cw_crown_dominus", "cw_crown_caesar", "cw_crown_imperator", "cw_crown_augustus", "cw_crown_mundi"]
EFFECTS = {"Authority": [4, 5, 6, 7, 8], "Influence": [3, 4, 4, 5, 6], "Law": [2, 3, 3, 4, 5]}
NAMES = ["Dominion Seal", "Caesar's Laurel", "Imperial Diadem", "Augustan Regalia", "Regalia of the World"]
END = ";--- SS63 REALMS END"


def read(p):
    return open(p, "rb").read().decode("utf-8", errors="surrogateescape")


def blocks(t):
    """name -> block text, in file order"""
    out = {}
    for m in re.finditer(r"(?ms)^Ancillary (\S+)\r\n(.*?)(?=^;-{10}|^Ancillary |\Z)", t):
        out[m.group(1)] = m.group(2)
    return out


def effects(b):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"(?m)^ Effect (\w+) (-?\d+)", b)}


class TestRealmCrowns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = read(EDA)
        cls.b = blocks(cls.t)

    def test_new_crowns_present(self):
        pos = [self.t.find(f"\r\nAncillary {n}\r\n") for n in NEW]
        self.assertTrue(all(p > 0 for p in pos), dict(zip(NEW, pos)))
        self.assertEqual(pos, sorted(pos))
        self.assertGreater(pos[0], self.t.index("\r\nAncillary cw_crown_intermare\r\n"))
        self.assertLess(pos[-1], self.t.index(END))
        for n in NEW:
            self.assertIn(" Type realm_rank\r\n Transferable 0\r\n Image crown_poland.tga\r\n", self.b[n], n)
            self.assertIn(f" Description {n}_desc\r\n EffectsDescription {n}_effects_desc\r\n", self.b[n], n)

    def test_effects_climb(self):
        base = effects(self.b["cw_crown_intermare"])
        for i, n in enumerate(NEW):
            e = effects(self.b[n])
            self.assertEqual(e, {k: v[i] for k, v in EFFECTS.items()}, n)
            for k, v in base.items():
                self.assertGreaterEqual(e[k], v, (n, k))

    def test_texts(self):
        t = open(TXT, "rb").read().decode("utf-16")
        keys = dict(re.findall(r"(?m)^\{([^}]+)\}\t([^\r\n]*)", t))
        for n, disp in zip(NEW, NAMES):
            self.assertEqual(keys.get(n), disp, n)
            self.assertTrue(keys.get(n + "_desc"), n)
            self.assertIn("Authority", keys.get(n + "_effects_desc", ""), n)
        self.assertEqual(len(re.findall(r"(?m)^\{cw_crown_dominus\}", t)), 1)

    @need("_backup_dominions_2026-12-02")
    def test_existing_unchanged(self):
        old = read(os.path.join(BAK, "export_descr_ancillaries.txt"))
        cut = self.t.index("\r\nAncillary cw_crown_dominus\r\n")
        oend = old.index(END)
        self.assertEqual(self.t[:cut], old[:old.rfind("\r\n", 0, oend)])
        self.assertEqual(self.t[self.t.index(END):], old[oend:])


if __name__ == "__main__":
    unittest.main()
