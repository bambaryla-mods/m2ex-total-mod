"""script/ss63/village_names.nut: the hand-edited small places that name the outposts (2026-12-21)."""
import collections, os, re, unittest

SC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "script", "ss63")


def nut(n):
    with open(os.path.join(SC, n), encoding="utf-8") as f:
        return f.read()


ROWS = re.findall(r'^\s*"([^"]+)" : "([^"]*)"', nut("village_names.nut"), re.M)
REALM = nut("realm_data.nut")
WORDS = re.findall(r'"(\w+ )"', nut("outpost_names.nut"))   # "Twierdza ", "Huta "...
REGIONS = set(re.findall(r'\{ id = "[^"]+", name = "([^"]*)"', REALM[REALM.index("\n  regions = ["):]))


def towns():
    """every main town's names, lower case: an outpost must not carry one"""
    i = REALM.index("polishNames = {")
    pn = re.findall(r'"([^"]+)" : "([^"]+)"', REALM[i:REALM.index("\n  }", i)])
    text = re.findall(r'"([^"]+)" : "([^"]+)"', nut("settlement_text_data.nut"))
    return {x.lower() for p in pn for x in p} | {v.lower() for k, v in text if not k.endswith("_Province")}


class VillageNames(unittest.TestCase):
    def test_every_realm_region_has_names(self):
        self.assertEqual(len(ROWS), len({r for r, _ in ROWS}), "a region is listed twice")
        self.assertEqual(REGIONS - {r for r, _ in ROWS}, set(), "regions without names")
        self.assertEqual({r for r, _ in ROWS} - REGIONS, set(), "names for a region that does not exist")

    def test_names_are_clean(self):
        cap = int(re.search(r"const NAME_MAX = (\d+)", nut("outpost_rules.nut"))[1])
        for region, text in ROWS:
            names = [n.strip() for n in text.split(",")]
            self.assertGreaterEqual(len(names), 8, region)
            self.assertEqual([n for n, c in collections.Counter(names).items() if c > 1], [], region)
            for n in names:
                self.assertTrue(n and not re.search(r'[{}"\\]', n), (region, n))
                self.assertLessEqual(len(max(WORDS, key=len) + n + " II"), cap, n)
                self.assertFalse(set(n.split()) & {w.strip() for w in WORDS}, n)   # no "Fort Fort Hope"

    def test_no_name_is_a_main_town(self):
        have = towns()
        self.assertEqual([(r, n.strip()) for r, t in ROWS for n in t.split(",") if n.strip().lower() in have], [])


if __name__ == "__main__":
    unittest.main()
