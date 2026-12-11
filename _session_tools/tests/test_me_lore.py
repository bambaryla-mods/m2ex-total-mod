"""ME plan 5 Task 2 (rev. 2): lore.md follows spec Part G (a draft for the user's review)."""
import os, re, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
LORE = os.path.join(HERE, "..", "..", "lore.md")
ME_ROWS = ["Lindon", "Noldor", "Galadhrim", "Scros", "Duergar", "Dunland", "Variags", "Anduin Vale", "Rhudaur"]


def slug(h):
    s = h.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


class TestLore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = open(LORE, encoding="utf-8").read()
        cls.rows = {}
        for l in cls.t.splitlines():
            if l.startswith("| ") and not l.startswith("| People") and not l.startswith("|---"):
                cells = [c.strip() for c in l.strip("|").split("|")]
                cls.rows[cells[0]] = cells

    def test_part_g_facts(self):
        for w in ("Judea", "Galadhrim", "Lindon", "Mordor", "Dunland", "Variags", "Duergar", "Scros", "Anduin Vale",
                  "Rhudaur", "Middle-earth", "Hamar"):
            self.assertIn(w, self.t, w)
        for w in ("Afrimerica", "Cuba", "serve the Ondonti", "Elven exiles", "Dorwinion", "—"):
            self.assertNotIn(w, self.t, w)

    def test_origins_table(self):
        def row(name):
            return next((c for k, c in self.rows.items() if k.startswith(name)), None)
        self.assertIsNotNone(row("Galadhrim"))        # the old SS6.3 Noldor: European Elves (Numerica), not Middle-earth
        for name in [n for n in ME_ROWS if n not in ("Galadhrim", "Rhudaur")] + ["Eneidain", "Adunaim"]:   # Rhudaur = Northmen (user)
            r = row(name)
            self.assertIsNotNone(r, name)
            self.assertIn("Middle-earth", r[1], name)
            self.assertNotIn("Another Earth", r[1], name)
        self.assertIn("Portugal", row("Galadhrim")[2])
        self.assertIn("Northmen", row("Rhudaur")[0])     # user 2026-11-25: 'Rhudaur can be northmen'
        self.assertIn("far colonies", self.t)            # user: the Eneidain sailed for their colonies, found Italy

    def test_arrivals_not_present_at_start(self):
        for sec in ("## Europa", "## The Imperium of Man", "### Tanarukk"):
            body = self.t[self.t.index(sec):]
            body = body[:body.index("\n#", 3)]
            self.assertRegex(body, r"turn \d+", sec)       # the arrival turn is named
        self.assertIn("Judea", self.t[self.t.index("## The Imperium of Man"):])
        tan = self.t[self.t.index("### Tanarukk"):]
        self.assertIn("Kalmar", tan[:tan.index("\n#", 3)])     # where the game lands them (arrivals_data.nut)

    def test_links_resolve(self):
        heads = {slug(h) for h in re.findall(r"(?m)^#+\s+(.*)$", self.t)}
        for a in re.findall(r"\]\(#([^)]+)\)", self.t):
            self.assertIn(a, heads, a)


if __name__ == "__main__":
    unittest.main()
