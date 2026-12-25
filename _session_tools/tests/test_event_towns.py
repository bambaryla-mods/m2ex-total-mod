"""Event positions stand on towns of the installed map, and the plague table fits that map."""
import os, re, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map", "world_sat"))
import event_towns as E
import gen_plague as P


class EventTownsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = open(E.EVENTS, "rb").read().decode("latin-1")
        cls.towns, cls.province = E.load_map()

    def test_positions_are_on_towns(self):
        self.assertEqual(E.fix(self.text, self.towns, self.province)[1], [])

    def test_plague_table(self):
        data = {n: int(o) for n, o in re.findall(r'\["([^"]+)"\] = (\d+)', open(P.OUT, encoding="utf-8").read())}
        first = P.first_wave(self.text)
        self.assertEqual({n for n, o in data.items() if o == 0}, {self.towns[p] for p in first})
        self.assertEqual(set(data) - set(self.towns.values()), set())
        self.assertEqual(set(data.values()), set(range(P.TURNS)))
        self.assertEqual(set(data), set(self.towns.values()))
        order = [data[n] for n in ("Delhi", "Baghdad", "Krakow", "Paris", "Dublin", "Miami", "Vancouver")]
        self.assertEqual(order, sorted(order))

    def test_letters_are_stable(self):
        self.assertEqual(P.letters(self.text), self.text)


if __name__ == "__main__":
    unittest.main()
