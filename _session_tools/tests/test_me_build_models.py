"""ME plan 1, Task 1.4: model swaps, Arnor clones, top upgrade and renames (me_build/build_models.plan())."""
import os, re, sys, json, shutil, tempfile, unittest, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")


def get(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^\r\n]*)", b)
    return m.group(1).strip() if m else ""


def lst(b, k):
    return [x.strip() for x in get(b, k).split(";")[0].split(",") if x.strip()]


@need("DAC")
class TestBuildModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_models as bm, dac_import as di
        from ep_common import slug
        cls.bm, cls.di, cls.slug = bm, di, staticmethod(slug)
        cls.P = json.load(open(os.path.join(HERE, "..", "me_build", "roster_plan.json"), encoding="utf-8"))
        cls.X = bm.plan()
        cls.orig = bm.ss_blocks(bm.baseline_edu())

    def test_soldier_line_kept(self):
        """The soldier line is the SKELETON source (engine: 'skeleton-model'); a replaced or cloned unit keeps its own,
        so its animations still match its weapons. Only armour_ug_models carries the DaC look - except soldier_swaps
        (look-check 2026-11-24): another melee weapon than the look carries, so the DaC soldier model (its skeleton)."""
        for t, b in self.X["blocks"].items():
            if t in self.X["soldier_swaps"]:
                self.assertTrue(get(b, "soldier").startswith("me_"), t)
                continue
            self.assertEqual(get(b, "soldier"), get(self.orig[t], "soldier"), t)
        for c in self.X["clones"]:
            self.assertEqual(get(c["block"], "soldier"), get(self.orig[c["source"]], "soldier"), c["type"])
            self.assertTrue(lst(c["block"], "armour_ug_models"))

    def test_replace_keeps_stats(self):
        strip = lambda b: [l for l in b.splitlines() if not re.match(r"(armour_ug_models|armour_ug_levels|soldier)\s", l)]
        for fac, f in self.P["factions"].items():
            for r in f["replace"]:
                if r["clone"] or r["ss_type"] in self.X["refused"]:     # refused pairs keep their own look
                    continue
                self.assertEqual(strip(self.X["blocks"][r["ss_type"]]), strip(self.orig[r["ss_type"]]), r["ss_type"])

    def test_ug_count_preserved(self):
        """Same number of armour levels as before; a unit that had no ug line gets 'armour_ug_levels 0' + one model."""
        for t, b in self.X["blocks"].items():
            n = len(lst(self.orig[t], "armour_ug_models"))
            self.assertEqual(len(lst(b, "armour_ug_models")), max(1, n), t)
            self.assertEqual(len(lst(b, "armour_ug_levels")), len(lst(b, "armour_ug_models")), t)

    def test_arnor_originals_kept(self):
        a = self.P["factions"]["arnor"]
        clones = {c["source"]: c for c in self.X["clones"]}
        for r in a["replace"] + a["clone_ss"]:
            self.assertNotIn(r["ss_type"], self.X["blocks"])
            self.assertIn(r["ss_type"], clones)
            self.assertEqual(self.X["recruit_clones"][r["ss_type"]], clones[r["ss_type"]]["type"])
        self.assertEqual(len(clones), len(a["replace"]) + len(a["clone_ss"]))

    def test_top_upgrade(self):
        t = self.P["factions"]["gondor"]["top_upgrade"][0]
        want = "me_" + self.slug(self.di.dac_unit(t["dac_type"])["look_models"][0])
        self.assertEqual(lst(self.X["blocks"][t["ss_type"]], "armour_ug_models")[-1], want)

    def test_no_placeholder_look(self):
        uses = collections.Counter()
        for b in re.split(r"\r?\n(?=type\s)", self.di.dac_edu_text()):
            sol, ug = lst(b, "soldier")[:1], lst(b, "armour_ug_models")
            if sol and ug and ug[0] != sol[0]:
                uses[sol[0]] += 1
        bad = {"me_" + self.slug(m) for m, n in uses.items() if n >= 10}
        self.assertIn("me_orc_key_host_upg0", bad)
        for b in list(self.X["blocks"].values()) + [c["block"] for c in self.X["clones"]]:
            self.assertNotIn(lst(b, "armour_ug_models")[0], bad)        # the LOOK is never a DaC skeleton-model

    def test_live_matches_plan(self):
        """Once applied, every planned block's MODEL lines in the live EDU are the planned ones (later tasks may change
        other lines, e.g. Task 1.5 takes Arnor out of Ranger Volunteers' ownership)."""
        import arnor_lookcheck as al                     # the user's look-check decisions come after this tool
        import undead_split as us
        later = set(al.DELETE) | set(al.UPGRADE) | set(al.SOLDIER) | set(us.REMODELLED) | set(us.DROPPED)
        live = self.bm.ss_blocks(open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1", newline="").read())
        norm = lambda b: [l for l in b.replace("\r\n", "\n").split("\n") if re.match(r"(soldier|armour_ug_levels|armour_ug_models)\s", l)]
        for t, b in self.X["blocks"].items():
            if t not in later:
                self.assertEqual(norm(live[t]), norm(b), t)
        for c in self.X["clones"]:
            if c["type"] not in later:
                self.assertEqual(norm(live[c["type"]]), norm(c["block"]), c["type"])

    def test_text_roundtrip_utf16(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "export_units.txt")
            shutil.copy2(os.path.join(SD, "text", "export_units.txt"), p)
            bare = lambda s: s.count("\n") - s.count("\r\n")          # the file already has bare LFs: keep them as they are
            before = open(p, "rb").read().decode("utf-16")
            self.bm.write_units_text(p, self.X["text_set"], self.X["text_add"])
            raw = open(p, "rb").read()
            self.assertEqual(raw[:2], b"\xff\xfe")
            t = raw.decode("utf-16")
            self.assertEqual(bare(t), bare(before))
            for key, name in self.X["text_set"].items():
                self.assertIn("{" + key + "}" + name + "\r\n", t)
            self.assertNotRegex("\n".join(self.X["text_set"].values()), r"D[uú]nedain")
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
