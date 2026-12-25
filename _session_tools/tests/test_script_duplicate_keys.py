"""A literal table with the same string key twice does not compile in Quirrel, and the game only says so when the module is
first needed (realm_words.nut, 2026-12-17: the world titles broke on turn 10). Checks one-key-per-line tables."""
import glob, os, re, unittest
SC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "script", "ss63"))


def duplicates(text):
    out, seen = [], {}
    for n, l in enumerate(text.splitlines(), 1):
        m = re.match(r'(\s*)(?:"([^"]+)"|(\w+))\s*(?::|=)\s', l)
        if m:
            k = (len(m[1].expandtabs(4)), m[2] or m[3])
            if k in seen and not re.match(r"\s*(let|local|return)\b", l):
                out.append((n, k[1], seen[k]))
            seen[k] = n
        ind = len(l) - len(l.lstrip())
        if l.strip() and re.search(r"[{}]", re.sub(r'"[^"]*"', "", l)):          # a table opens or ends: its inner keys start anew
            seen = {k: v for k, v in seen.items() if k[0] <= len(l[:ind].expandtabs(4))}
    return out


class TestDuplicateKeys(unittest.TestCase):
    def test_tables(self):
        bad = {}
        for p in glob.glob(SC + "/*.nut"):
            t = open(p, encoding="utf-8").read()
            d = [x for x in duplicates(t) if re.match(r'\s*"', t.splitlines()[x[0] - 1])]
            if d:
                bad[os.path.basename(p)] = d[:5]
        self.assertEqual(bad, {})

    def test_checker(self):
        self.assertEqual(duplicates('let a = {\n    "x" : 1\n    "y" : 2\n    "x" : 3\n}\n')[0][:2], (4, "x"))
        self.assertEqual(duplicates('let a = {\n    "x" : {\n        "k" : 1\n    }\n    "y" : {\n        "k" : 1\n    }\n}\n'), [])


if __name__ == "__main__":
    unittest.main()
