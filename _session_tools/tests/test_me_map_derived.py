"""ME plan 4, Task 5: data derived from the map and the placement, checked on the LIVE files (since 2026-12-17 the
satellite world map, 923 provinces; since 2026-12-18 the faction moves, map/world_sat/faction_moves.py)."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join("..", "map"), "..", os.path.join("..", "me_build"), os.path.join("..", "map", "world_sat")):
    sys.path.insert(0, os.path.join(HERE, p))
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
BASE = os.path.join(SS, "data", "world", "maps", "base")
CAMP = os.path.join(SS, "data", "world", "maps", "campaign", "imperial_campaign")
rd = lambda p: open(p, encoding="latin-1").read()


def regions():
    """[(region, creator, religions dict)] from descr_regions.txt."""
    out, cur = [], None
    for l in rd(os.path.join(BASE, "descr_regions.txt")).splitlines():
        if not l.strip() or l.lstrip().startswith(";"):
            continue
        if not l[0].isspace():
            cur = [l.strip()]
            continue
        cur.append(l.strip())
        m = re.match(r"religions \{(.*)\}", l.strip())
        if m:
            body = [x for x in cur[1:] if not x.startswith("legion")]
            rel = {a: int(b) for a, b in re.findall(r"(\w+) (\d+)", m.group(1))}
            out.append((cur[0], body[1], rel, body[0]))       # settlement, CREATOR, rebels, colour, resources, ...
    return out


class TestDerived(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import faction_moves as fm
        from horde_split.common import FACTIONS as HS
        cls.fm = fm
        cls.parent = {f: v["template"] for f, v in HS.items()}      # horde family -> the faction it split from
        cls.R = regions()
        # live owners: the settlement blocks only (the trailing region/watchtower list of the slave section is not one)
        own, _ = fm.owners(rd(os.path.join(CAMP, "descr_strat.txt")))
        cls.owner = {s + "_Province": f for s, f in own.items()}
        cls.moved = sorted(fm.HOMES)

    def test_creators_are_owners(self):
        self.assertEqual(len(self.R), 1069)
        self.assertEqual(sorted(self.owner), sorted(r for r, _, _, _ in self.R))
        # a held province's creator is its owner (a horde-family faction keeps its parent, forest/undead, on purpose);
        # a rebel one's is a real faction
        cre = lambda c: c.split(",")[0].strip()
        bad = []
        for r, c, _, _ in self.R:
            own = self.owner.get(r)
            ok = cre(c) != "slave" if own == "slave" else cre(c) in (own, self.parent.get(own))
            if not ok:
                bad.append((r, c, own))
        self.assertEqual(bad[:5], [], len(bad))

    def test_religions(self):
        bad = [(r, sum(rel.values())) for r, _, rel, _ in self.R if sum(rel.values()) != 100]
        self.assertEqual(bad[:5], [])
        smf = rd(os.path.join(SS, "data", "descr_sm_factions.txt"))
        for fac in self.moved:                                       # the holder's faith leads in the moved homes
            faith = re.search(rf"(?ms)^faction\s+{fac}\b.*?^religion\s+(\w+)", smf).group(1)
            provs = {r for r, f in self.owner.items() if f == fac}
            self.assertTrue(provs, fac)
            for r, _, rel, _ in self.R:
                if r in provs:
                    self.assertEqual(max(rel, key=rel.get), faith, (fac, r, rel))

    def test_realms(self):
        src = open(os.path.join(SS, "script", "ss63", "realm_data.nut"), encoding="utf-8").read()
        realms = re.findall(r'\{ id = "[^"]*", name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\] \}', src)
        names = [n for n, _ in realms]
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [])
        covered = {x for _, ps in realms for x in re.findall(r'"([^"]+)"', ps)}
        self.assertEqual(sorted({r for r, _, _, _ in self.R} - covered), [])
        for n in ("Mordor", "Lindon", "Arthedain", "Anduin Vale"):
            self.assertIn(n, names)

    def test_win_conditions(self):
        t = rd(os.path.join(CAMP, "descr_win_conditions.txt"))
        have = {r for r, _, _, _ in self.R}
        named = set(re.findall(r"\b(\w+_Province)\b", t))
        self.assertEqual(sorted(named - have), [])
        # a moved faction's goal is not (mostly) the old home it left: those were rewritten to the new home provinces
        old, _ = self.fm.owners(rd(self.fm.SNAP))                    # descr_strat before the moves
        for fac in self.moved:
            m = re.search(rf"(?ms)^{fac}\s*\nhold_regions ([^\n]*)", t)
            self.assertTrue(m, fac)
            hold = set(m.group(1).split())
            left = {s + "_Province" for s, f in old.items() if f == fac} - {r for r, f in self.owner.items() if f == fac}
            self.assertLessEqual(2 * len(hold & left), len(hold), (fac, sorted(hold & left)))

    def test_garrisons(self):
        g = open(os.path.join(SS, "script", "ss63", "start_garrison_data.nut"), encoding="latin-1").read()
        setts = {s for _, _, _, s in self.R}
        missing = [s for s in setts if f'"{s}"' not in g]
        self.assertTrue(len(missing) < 20, (len(missing), missing[:5]))


if __name__ == "__main__":
    unittest.main()
