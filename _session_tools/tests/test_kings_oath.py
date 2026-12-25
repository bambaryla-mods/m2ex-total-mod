"""The King's Oath and the Free World page (2026-12-25): the generated parts and what the scripts lean on in other files."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gen_world_parts as W  # noqa: E402
SC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "script")
nut = lambda n: open(os.path.join(SC, *n.split("/")), encoding="utf-8").read()


class Parts(unittest.TestCase):
    def test_every_region_has_one_part(self):
        parts, of = W.build()
        self.assertEqual(len(parts), 7)
        self.assertEqual(set(of), {r["id"] for r in W.G.realm_regions()})
        self.assertEqual(set(of.values()), set(range(7)))

    def test_no_stale_or_double_names(self):
        names = {r["name"] for r in W.G.realm_regions()}
        more = [n.strip() for v in W.MORE.values() for n in v.split("|")]
        self.assertEqual(len(more), len(set(more)))
        self.assertEqual(set(more) - names, set())
        self.assertEqual([n for n in more if W.G.part_of(n)], ["Bahia Sertao"])

    def test_file_is_fresh(self):
        self.assertEqual(nut("ss63/world_parts.nut"), W.nut())


class Scripts(unittest.TestCase):
    def test_load_order(self):
        """the oath looks at the turn before reigns.nut judges a dead king; both write into the annals"""
        core = re.findall(r'"ss63\.(\w+)"', nut("main.nut").split("CORE_MODULES", 1)[1])
        at = [core.index(m) for m in ("annals", "free_world", "kings_oath", "reigns")]
        self.assertEqual(at, sorted(at))

    def test_every_script_war_is_reported(self):
        """A war a script starts, or wakes, in our own turn must not break the king's oath to start none. provoke declares in
        the neighbour's turn; forest_war is the dark, which never counts."""
        war = re.compile(r"setStance\([^)\n]*(DiplomaticRelation|\bR|\bW)\.war|setForeverWar\([^)\n]*true")
        ss = os.path.join(SC, "ss63")
        found = {f[:-4] for f in os.listdir(ss) if f.endswith(".nut") and war.search(re.sub(r"//.*", "", nut(f"ss63/{f}")))}
        self.assertEqual(found, {"arrivals", "revival", "invasions", "provoke", "forest_war"})
        first = {"arrivals": ("function declareWars(", "foreach"), "revival": ("function rise(", "f.status = 0"),
                 "invasions": ("function lock(", "setStance")}
        for f, (fn, before) in first.items():
            body = nut(f"ss63/{f}.nut").split(fn, 1)[1]
            self.assertLess(body.index('require("ss63.kings_oath").notOurs('), body.index(before), f)

    def test_chronicle_knows_the_rows(self):
        kinds = nut("ss63/chronicle_data.nut").split("KINDS = {", 1)[1].split("FILTERS", 1)[0]
        for k in ("oath", "free"):
            self.assertRegex(kinds, rf"\b{k} = \{{ grp")

    def test_verdict_counts_the_oath_first(self):
        judge = nut("ss63/reigns.nut").split("function judge(how)", 1)[1].split("\n}", 1)[0]
        self.assertLess(judge.index("kings_oath"), judge.index("kingRows("))

    def test_titles_fit(self):
        for f in ("free_world", "kings_oath_rules"):
            for block in re.findall(r"let \w+_T = (.*)", nut(f"ss63/{f}.nut")):
                for t in re.findall(r'"([^"]+)"', block):
                    self.assertLessEqual(len(t.replace("{n}", "Lamedon & Anfalas").replace("{p}", "Africa & the Middle East")), 40, t)


if __name__ == "__main__":
    unittest.main()
