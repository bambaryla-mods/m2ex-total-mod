"""small copies of a relief map with alpha 0 must keep their colour"""
import os, sys, tempfile, unittest
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import fix_mips as F, texio


class FixMips(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = os.path.join(tmp.name, "n.texture")
        texio.save(p, Image.new("RGBA", (64, 32), (128, 128, 255, 0)), b"\0" * 48)
        with open(p, "rb") as f:
            self.b = f.read()
        self.d = F.Dds(self.b)

    def test_texio_and_check(self):
        d = self.d
        self.assertEqual(d.n, 7)
        for k in range(d.n):
            self.assertLessEqual(abs(np.asarray(d.level(k))[..., :3].astype(int) - (128, 128, 255)).max(), 8, k)
        self.assertEqual(F.badness(d, F.good(d)), 0)

    def test_finds_black_copies(self):
        d = self.d
        black = d.encode(Image.new("RGBA", (32, 16), (0, 0, 0, 0)))
        d = F.Dds(self.b[:d.at[1]] + black + self.b[d.at[2]:])
        self.assertEqual(F.badness(d, F.good(d)), 1)


if __name__ == "__main__":
    unittest.main()
