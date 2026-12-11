import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))

from unitlib import server  # noqa: E402


class Prune(unittest.TestCase):
    def test_prunes_oldest_to_low_water(self):
        d = Path(tempfile.mkdtemp(prefix="prune_"))
        now = time.time()
        for i in range(10):
            p = d / "sub" / f"f{i}.png"
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(b"x" * 100)
            os.utime(p, (now - 1000 + i, now - 1000 + i))      # f0 oldest
        removed = server.prune_cache(d, high=900, low=500)
        left = sorted(p.name for p in d.rglob("*.png"))
        self.assertEqual(left, [f"f{i}.png" for i in range(5, 10)])
        self.assertEqual(removed, 5)

    def test_under_high_water_untouched(self):
        d = Path(tempfile.mkdtemp(prefix="prune_"))
        (d / "a.png").write_bytes(b"x" * 100)
        self.assertEqual(server.prune_cache(d, high=900, low=500), 0)
        self.assertTrue((d / "a.png").exists())


if __name__ == "__main__":
    unittest.main()
