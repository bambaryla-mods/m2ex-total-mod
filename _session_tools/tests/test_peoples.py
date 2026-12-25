"""The peoples of the Commonwealth (2026-12-25): the table of lands, the name sets and where the scripts use them."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import add_burgher_names as N  # noqa: E402
import gen_world_parts as W  # noqa: E402
SC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "script")


def text(path, enc="utf-8"):
    with open(path, encoding=enc) as f:
        return f.read()


nut = lambda n: text(os.path.join(SC, *n.split("/")))
quoted = lambda s: re.findall(r'"([^"]+)"', s)

POOLS = {k: (quoted(f), quoted(l)) for k, f, l in
         re.findall(r"^    (\w+) = \{\s+first = \[(.*?)\]\s+last = \[(.*?)\]", nut("ss63/cw_name_pools.nut"), re.M | re.S)}
SHOWN = dict(re.findall(r'^        \["([^"]+)"\] = "([^"]+)"', nut("ss63/cw_name_pools.nut"), re.M))
LIST = {i: quoted(r) for i, r in re.findall(r'\{ id = "(\w+)", adj = "[^"]+",.*?regions = \[(.*?)\]', nut("ss63/peoples.nut"), re.S)}


class Lands(unittest.TestCase):
    def test_regions(self):
        """every region exists and has one people; none in India, the Americas or Middle-earth"""
        parts, of = W.build()
        got = [r for v in LIST.values() for r in v]
        self.assertEqual(len(LIST), 25)
        self.assertEqual(len(got), len(set(got)))
        self.assertEqual(set(got) - set(of), set())
        self.assertEqual({parts[of[r]] for r in got}, {"Europe", "Africa & the Middle East", "Siberia & Central Asia"})

    def test_europe_is_whole(self):
        """only the Polish regions of Europe, Africa and the Middle East have no people"""
        parts, of = W.build()
        got = {r for v in LIST.values() for r in v}
        bare = {r for r in of if parts[of[r]] in ("Europe", "Africa & the Middle East")} - got
        self.assertEqual(bare, {"Gdansk", "Gniezno", "Krakow"})

    def test_every_people_has_names(self):
        self.assertEqual(set(LIST) - set(POOLS), set())
        self.assertEqual(set(POOLS) - set(LIST), {"polish", "latin"})


class Names(unittest.TestCase):
    def test_the_game_knows_every_name(self):
        """a key missing from either file shows as the raw key in the game: allowed only for plain names (the hand-written
        English, Latin and Italian ones)"""
        shown = N.names()
        listed = {l.strip() for l in text(N.DESCR, "latin-1").split("\n")}
        for pool, (first, last) in POOLS.items():
            keys = {n.replace(" ", "_") for n in first + last}
            self.assertEqual({k for k in keys if k not in shown}, set(), pool)
            self.assertEqual({k for k in keys if k not in listed and (pool not in ("english", "latin", "italian") or not k.isalpha())}, set(), pool)

    def test_shown_is_what_the_game_shows(self):
        shown = N.names()
        listed = {l.strip() for l in text(N.DESCR, "latin-1").split("\n")}
        for first, last in POOLS.values():
            for n in first + last:
                k = n.replace(" ", "_")
                self.assertEqual(SHOWN.get(n, n.replace("_", " ")), shown[k] if k in listed else k)

    def test_no_double_names(self):
        for pool in ("czech", "lithuanian", "georgian", "armenian", "finnish", "albanian", "turkic"):
            for names in POOLS[pool]:
                self.assertEqual(len(names), 40, pool)
                self.assertEqual(len(set(names)), 40, pool)


class Scripts(unittest.TestCase):
    def test_only_the_player_swears_a_man_into_a_people(self):
        ss = os.path.join(SC, "ss63")
        users = {f for f in os.listdir(ss) if f.endswith(".nut") and "swornHere(" in nut(f"ss63/{f}")}
        self.assertEqual(users, {"cw_generals.nut", "bodyguards.nut"})
        body = nut("ss63/bodyguards.nut")
        self.assertEqual(body.count("A.swear("), 2)
        self.assertEqual(len(re.findall(r"swornHere\((.+?), @\(\) A\.swear\(\1, lineKey\)\)", body)), 2)
        gen = nut("ss63/cw_generals.nut").split("function swornHere(", 1)[1]
        self.assertLess(gen.index("sworn[label] <- people"), gen.index("let err = swear()"))   # swear names him at once

    def test_election_counts_by_seat(self):
        """a realm man may share a school with its own man: nothing of the Sejm is kept under c.school"""
        self.assertEqual(re.findall(r"\b(?:votes|backs|oaths|follow)\??\[[^\]]*school[^\]]*\]", re.sub(r"//.*", "", nut("ss63/reigns.nut"))), [])


if __name__ == "__main__":
    unittest.main()
