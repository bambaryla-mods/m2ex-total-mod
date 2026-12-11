"""ME plan 3, Task 3 (static): nothing acts on an arriver before it has arrived (util.arrived / util.waiting)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(os.path.join(HERE, "..", "..", "script", "ss63"))


def rd(name):
    return open(os.path.join(SCRIPT, name), encoding="utf-8").read()


def body(src, fn):
    """The text of `function fn(...) { ... }` (brace-matched)."""
    m = re.search(r"function %s\([^)]*\)\s*\{" % fn, src)
    assert m, fn
    i, depth = m.end(), 1
    while depth:
        depth += {"{": 1, "}": -1}.get(src[i], 0)
        i += 1
    return src[m.start():i]


class TestArrivedGuard(unittest.TestCase):
    def test_util_exports(self):
        u = rd("util.nut")
        self.assertRegex(u, r"function arrived\(f\)")
        self.assertRegex(u, r"function waiting\(name\)")
        self.assertIn('require("ss63.arrivals_data")', u)
        exports = u[u.rindex("return {"):]
        self.assertIn("arrived", exports)
        self.assertIn("waiting", exports)

    def test_expansion_aid(self):
        self.assertIn("U.arrived(f)", body(rd("expansion_aid.nut"), "aid"))

    def test_revival(self):
        src = rd("revival.nut")
        self.assertIn("U.waiting(", body(src, "onDestroyed"))
        self.assertIn("U.waiting(", body(src, "remember"))

    def test_tanarukk_fix(self):
        src = rd("tanarukk_fix.nut")
        fn = body(src, "apply")
        early = fn[fn.index("settlementCount == 0"):]
        early = early[:early.index("}")]
        self.assertNotIn("done = true", early)          # an absent Tanarukk must not mark the fix done
        self.assertRegex(src[src.rindex("return"):], r"return \{[^}]*apply")   # arrivals.nut re-triggers it

    def test_letters_world(self):
        self.assertIn("U.arrived(f)", body(rd("letters_world.nut"), "scanFactions"))

    def test_espionage(self):
        src = rd("espionage.nut")
        self.assertIn("U.waiting(", body(src, "rows"))
        self.assertRegex(src, r'let U = require\("ss63.util"\)')


if __name__ == "__main__":
    unittest.main()
