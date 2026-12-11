import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK))
GAME = TK.parent.parent

from unittransfer import config, gamepack  # noqa: E402


class ExtractRace(unittest.TestCase):
    """The viewer asks for the same base-game file from many threads at once."""

    def test_parallel_extract_same_file(self):
        if gamepack.find_in_packs("ui/units/egypt/#baghlah.tga", GAME) is None:
            raise unittest.SkipTest("base game packs not found")
        cache = Path(tempfile.mkdtemp(prefix="gp_race_"))
        errors, paths = [], []
        barrier = threading.Barrier(16)

        def worker():
            barrier.wait()
            try:
                paths.append(gamepack.extract("ui/units/egypt/#baghlah.tga", GAME))
            except Exception as e:  # the bug: .part rename collisions between threads
                errors.append(e)
        with mock.patch.object(config, "cache_dir", lambda name: cache / name):
            for _round in range(5):
                for p in cache.rglob("*.tga"):
                    p.unlink()
                ts = [threading.Thread(target=worker) for _ in range(16)]
                for t in ts:
                    t.start()
                for t in ts:
                    t.join()
                barrier.reset()
        self.assertEqual(errors, [])
        self.assertTrue(all(p is not None and p.is_file() for p in paths))


if __name__ == "__main__":
    unittest.main()
