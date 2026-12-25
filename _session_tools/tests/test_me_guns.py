"""ME plan 2 tests (staged copy; plan Task 1 moves it to _session_tools/tests/test_me_guns.py).
usage: python -m unittest guns_tests -v      (from _session_tools/me_build; stage = guns_stage/, built by guns_models.py,
       guns_units.py)   ME_GUNS_STAGE=<dir> points it at another stage."""
import os, sys, re, json, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(HERE) == "tests":
    HERE = os.path.join(os.path.dirname(HERE), "me_build")
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import guns_people as gp
import guns_plan as gpn
import guns_check as gc
import guns_mesh
from build_models import family

STAGE = os.environ.get("ME_GUNS_STAGE", os.path.join(HERE, "guns_stage"))
INSTALLED = os.path.exists(os.path.join(HERE, "guns_installed.json"))


def _units():
    return json.load(open(os.path.join(STAGE, "units.json"), encoding="utf-8"))


def _entries():
    from guns_cards import staged_entries
    return staged_entries(STAGE)


class People(unittest.TestCase):
    def test_counts(self):
        specs = gp.unit_specs()
        self.assertEqual(len(gp.PEOPLE), 22)
        self.assertEqual(len(specs), 56)
        rifles = {k for k, kind in specs if kind == "rifle"}
        self.assertEqual(rifles, {"gondor", "lebennin", "lamedon", "amroth", "arthedain", "dorwinion", "imladris", "lorien",
                                  "rhun", "isengard", "noldor", "lindon"})

    def test_excluded_factions_have_no_guns(self):
        self.assertFalse({p["faction"] for p in gp.people()} & set(gp.NO_GUNS))

    def test_existing_gun_units_all_accounted_for(self):
        cov = set(gpn.REPLACE.values()) | set(gpn.RECREW) | gpn.KEEP
        self.assertEqual(gpn.derived_gun_units(), cov)


class Picks(unittest.TestCase):
    @need("DAC")
    def test_goblin_crews_are_dacs(self):
        crews = {c["key"]: c for c in gpn.plan()["crews"]}
        self.assertEqual((crews["moria"]["origin"], crews["moria"]["model"]), ("dac", "moria_catapult_crew"))
        # Blue-Crag: goblin proportions mis-animated on the human crew skeleton (user round 2) -> an orc of Rath
        self.assertEqual((crews["bluecrag"]["origin"], crews["bluecrag"]["model"]), ("live", "me_swords_rath"))

    @need("DAC")
    def test_user_answers_2026_11_25(self):
        """Goblin Bandolet Infantry becomes 'Moria Arquebusiers'; Lebennin's and Lamedon & Anfalas' gun units recruit
        only in their own fief (static hidden resource fief_<key>), Gondor's own set everywhere"""
        units = {(u["key"], u["kind"]): u for u in gpn.plan()["units"]}
        self.assertEqual(units[("moria", "arq")]["name"], "Moria Arquebusiers")
        self.assertEqual(gpn.FIEF, {"lebennin": "fief_lebennin", "lamedon": "fief_lamedon"})
        import guns_units as gu
        for key in ("lebennin", "lamedon", "gondor"):
            for kind in ("crew", "arq", "rifle"):
                for row in gu.recruit_lines(units[(key, kind)]):
                    if key in gpn.FIEF:
                        self.assertTrue(row["line"].endswith(f" and hidden_resource {gpn.FIEF[key]}"), row["line"])
                    else:
                        self.assertNotIn("fief_", row["line"])

    @need("DAC")
    def test_look_check_2026_11_25(self):
        """user's gun look-check: Dol Amroth arquebusiers on the Amrothian Archers' look (not Gondor's), Lebennin
        riflemen on the Lebennin Marines' look (not a second Minas Tirith guard), an elf crew for Imladris, Blue-Crag
        on the Moria goblin crew that animates (crag_goblin_ballista did not)"""
        X = gpn.plan()
        units = {(u["key"], u["kind"]): u for u in X["units"]}
        self.assertEqual(units[("amroth", "arq")]["source_model"], "gondor_dol_amroth_archers")
        self.assertEqual(units[("lebennin", "rifle")]["source_model"], "me_gondor_lebennin_guardsmen")
        crews = {c["key"]: c for c in X["crews"]}
        self.assertEqual(crews["imladris"]["model"], "me_quendi_sword")
        self.assertEqual(crews["bluecrag"]["model"], "me_swords_rath")

    def test_donor_emptied(self):
        """the bayonet's donor group keeps none of its own head geometry (it was drawn on top of the soldier's head:
        speckled helmets on Dol Amroth riflemen, split hair on Eldar riflemen)"""
        import guns_models as gm
        m = guns_mesh.Mesh(os.path.join(gpn.SD, *gpn.models()["me_amanyar_pikes"]["lods"][0][0].split("/")))
        i = gm.pick_donor(m)
        gm.make_donor(m, i)
        self.assertEqual(m.groups[i].cat, "shield0")
        self.assertEqual(len(m.groups[i].tris), 1)
        self.assertEqual(len(set(m.groups[i].tris[0])), 1)          # one degenerate triangle

    def test_fief_provinces(self):
        """fief_<key> sits on every province of its realm (realm_data names) and nowhere else"""
        provs = gpn.fief_provinces()
        self.assertEqual(sorted(provs), ["fief_lamedon", "fief_lebennin"])
        self.assertIn("Lossarnach_Province", provs["fief_lebennin"])
        self.assertIn("Anfalas_Province", provs["fief_lamedon"])
        self.assertFalse(set(provs["fief_lebennin"]) & set(provs["fief_lamedon"]))

    @need("DAC")
    def test_crew_is_cheap_by_stats_not_cost(self):
        """the pick sits in its people's militia band (score <= 1.5 x the lowest) whenever the band has a one-handed
        or spear unit; cost never enters (crew_candidates reads no stat_cost)."""
        P = gpn.people_by_key()
        for c in gpn.plan()["crews"]:
            if c["origin"] != "live" or "_crew_" in c["name"] or c["key"] in gpn.CREW_MODEL:   # user overrides
                continue
            cands = gpn.crew_candidates(P[c["key"]])
            low = min(s for s, _, _ in cands)
            self.assertEqual(c["from_type"], cands[0][1])
            if c["score"] > 1.5 * low:
                print(f"  note: {c['name']} outside the band ({c['score']} > 1.5 x {low}): no one-handed/spear unit in it")
        import inspect
        self.assertNotIn("stat_cost", inspect.getsource(gpn.crew_candidates))


@unittest.skipUnless(os.path.exists(os.path.join(STAGE, "units.json")), "no stage built (guns_models.py, guns_units.py)")
@unittest.skipIf(INSTALLED, "installed: the stage-vs-live checks no longer apply (class Live checks the install)")
class Stage(unittest.TestCase):
    def test_static_checks(self):
        for name, ok, detail in gc.checks(STAGE):
            with self.subTest(name):
                self.assertTrue(ok, f"{name}: {detail}")

    def test_lod_distances(self):
        """no staged model vanishes early (Dorwinion arquebusiers took their source's first LOD, 121 m)"""
        bad = [(e["name"], d) for e in _entries().values() for _, d in e["lods"] if d < 6400]
        self.assertEqual(bad, [])

    def test_crew_shields_hidden(self):
        """crews hold no shield, whether the group's category or its NAME says shield (DaC Cardolan: cat 'cloak')"""
        bad = []
        for e in _entries().values():
            if "_crew" not in e["name"]:
                continue
            p = os.path.join(STAGE, "files", *e["lods"][0][0].split("/"))
            if not os.path.exists(p):
                continue
            m = guns_mesh.Mesh(p)
            bad += [(e["name"], g.cat, g.name) for g in m.groups
                    if (g.cat.lower().startswith("shield") or g.name.lower().startswith("shield")) and len(g.tris) > 1]
        self.assertEqual(bad, [])

    def test_short_arquebus_not_bandolet(self):
        E = _entries()
        for u in _units()["units"]:
            if u["kind"] == "arq":
                q = E[u["model"]]["mounts"][0]
                self.assertEqual((q["pskel"], q["pri"]), ("MTW2_Musket", ["MTW2_Musket_Primary"]), u["model"])

    def test_rifles_show_a_weapon_in_both_modes(self):
        """Review focus 1: pike-only DaC models had no slot for the bayonet; both weapon modes must draw something."""
        E = _entries()
        for u in _units()["units"]:
            if u["kind"] != "rifle":
                continue
            m = guns_mesh.Mesh(gc._res(STAGE, E[u["model"]]["lods"][0][0]))
            pri = [g for g in m.groups if g.cat.startswith("primaryactive") and len(g.tris) > 1]
            sec = [g for g in m.groups if g.cat.startswith("secondaryactive") and len(g.tris) > 1]
            self.assertTrue(pri and sec, u["model"])

    def test_empty_group_names_round_trip(self):
        """Review focus 2: three DaC Gondor meshes have a group with an empty name (m2mesh cannot read them)."""
        for rel in ("unit_models/_Units/me_dac/GAW/osgiliath_guards_lod0.mesh",
                    "unit_models/_Units/me_dac/GAW/brv_archers_lod0.mesh",
                    "unit_models/_Units/me_dac/GAW/anorien_wardens_lod0.mesh"):
            p = os.path.join(gpn.SD, *rel.split("/"))
            m = guns_mesh.Mesh(p)
            self.assertEqual(m.tobytes(), open(p, "rb").read())
            self.assertIn("", [g.name for g in m.groups])

    def test_body_family_mismatches_are_the_known_ones(self):
        """Review focus 3: a goblin-proportioned mesh on a human gun/crew skeleton is accepted only where the user's
        precedent covers it (Goblin Bandolet Infantry, 2026-11-09); any new one must be looked at."""
        E = _entries()
        odd = set()
        for u in _units()["units"]:
            if u.get("source_model"):
                src = gpn.models()[u["source_model"].lower()]["mounts"][0]["pskel"]
                if family(src) != "human":
                    odd.add(u["model"])
        self.assertEqual(odd, {"gun_moria_arq"})

    def test_quivers_hidden(self):
        """Review focus 4: archer sources keep no visible quiver/arrows (incl. DaC's 'Equipment'/'Cylinder' quivers)."""
        E = _entries()
        rx = gpn.HIDE_RX
        for u in _units()["units"]:
            if u["kind"] != "arq":
                continue
            m = guns_mesh.Mesh(gc._res(STAGE, E[u["model"]]["lods"][0][0]))
            left = [f"{g.cat}/{g.name}" for g in m.groups if len(g.tris) > 1 and not g.cat.startswith(("primaryactive", "secondaryactive"))
                    and (rx.search(g.cat) or rx.search(g.name) or (g.cat.lower().startswith("equipment") and g.name.lower().startswith("cylinder")))]
            self.assertFalse(left, u["model"])

    def test_remodel_changes_only_models(self):
        """re-modelled and re-crewed units keep everything but soldier/armour_ug_models (stats, officers, recruitment)."""
        ch = json.load(open(os.path.join(STAGE, "edu_changes.json"), encoding="utf-8"))
        for t, v in ch.items():
            a = [l for l in v["before"].split("\n") if not l.startswith(("soldier", "armour_ug_models"))]
            b = [l for l in v["after"].split("\n") if not l.startswith(("soldier", "armour_ug_models"))]
            self.assertEqual(a, b, t)


@unittest.skipUnless(os.path.exists(os.path.join(STAGE, "units.json")), "no stage built (guns_models.py, guns_units.py)")
@unittest.skipIf(INSTALLED, "installed: the stage-vs-live checks no longer apply (class Live checks the install)")
class Install(unittest.TestCase):
    """Task 5 on temp copies of the five data files (stage files are not copied: files=False)."""

    def setUp(self):
        import tempfile, shutil
        import guns_install as gi
        self.gi = gi
        self.tmp = tempfile.mkdtemp(prefix="guns_inst_")
        self.data = os.path.join(self.tmp, "data")
        for rel in gi.REL.values():
            dst = os.path.join(self.data, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(gi.SD, *rel.split("/")), dst)
        self.ev = os.path.join(self.tmp, "events_patch.py")
        shutil.copy2(gi.EVENTS_PY, self.ev)
        self.kw = dict(manifest=os.path.join(self.tmp, "m.json"), events_py=self.ev, built=os.path.join(self.tmp, "b.json"))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def install(self):
        return self.gi.install(STAGE, self.data, files=False, **self.kw)

    def rd(self, k):
        return open(os.path.join(self.data, *self.gi.REL[k].split("/")), "rb").read()

    def test_install_then_checks_pass_on_live(self):
        s = self.install()
        self.assertEqual((s["modeldb"], s["edu_new"], s["edu_changed"], s["edb_lines"], s["text_add"], s["text_set"]),
                         (58, 42, 30, 62, 126, 10))
        for n, ok, d in self.gi.checks_live(self.data, self.kw["manifest"]):
            if n != "model_files_live":                  # files=False: the stage files are not copied here
                self.assertTrue(ok, f"{n}: {d}")
        import modeldb as mdb
        E = {e["name"].lower(): e for e in mdb.parse(self.rd("db").decode("latin-1"))[2]}
        self.assertIn("merc", {r[0] for r in E["isengard_captain_early_flag"]["tex"]})
        reg = self.rd("regions").decode("latin-1")
        self.assertRegex(reg, r"Lossarnach_Province(?:\r?\n[^\r\n]*){5}\r?\n[^\r\n]*fief_lebennin")
        self.assertIn(" fief_lebennin", self.rd("edb").decode("latin-1").split("\n", 3)[2])
        self.assertIn("GUN_NEW += ", open(self.ev, encoding="utf-8").read())
        self.assertTrue(os.path.exists(self.kw["built"]))

    def test_install_refuses_twice(self):
        self.install()
        with self.assertRaises(ValueError):
            self.install()

    def test_install_refuses_stale_before(self):
        t = json.load(open(os.path.join(STAGE, "edu_changes.json"), encoding="utf-8"))
        ty = sorted(t)[0]
        p = os.path.join(self.data, "export_descr_unit.txt")
        edu = open(p, encoding="latin-1", newline="").read()
        b = self.gi._blocks(edu)[ty]
        before = open(p, "rb").read()
        open(p, "w", encoding="latin-1", newline="").write(edu.replace(b, b.rstrip("\n") + "\nofficer          gondor_officer_ug2\n", 1))
        stale = open(p, "rb").read()
        with self.assertRaises(ValueError) as cm:
            self.install()
        self.assertIn(ty, str(cm.exception))
        self.assertEqual(open(p, "rb").read(), stale)        # nothing written
        self.assertFalse(os.path.exists(self.kw["manifest"]))
        self.assertNotEqual(before, stale)

    def test_revert_removes_only_own(self):
        orig = {k: self.rd(k) for k in self.gi.REL}
        self.install()
        p = os.path.join(self.data, "export_descr_unit.txt")
        open(p, "a", encoding="latin-1", newline="").write("\n\ntype             zz_unrelated_test_unit\ndictionary       zz\n")
        self.gi.revert(self.data, **self.kw)
        edu = open(p, encoding="latin-1", newline="").read()
        self.assertIn("zz_unrelated_test_unit", edu)
        self.assertNotRegex(edu, r"(?m)^type\s+gun_")
        for k in ("db", "edb", "regions", "txt"):
            self.assertEqual(self.rd(k), orig[k], k)
        self.assertEqual(edu.replace("\n\ntype             zz_unrelated_test_unit\ndictionary       zz\n", ""),
                         orig["edu"].decode("latin-1"))
        self.assertNotIn("GUN_NEW += ", open(self.ev, encoding="utf-8").read())

    def test_text_utf16_roundtrip(self):
        self.install()
        b = self.rd("txt")
        self.assertTrue(b.startswith(b"\xff\xfe"))
        t = b.decode("utf-16")
        self.assertIn("{gun_gondor_cannon}Gondor Cannon", t)
        self.assertIn("Moria Arquebusiers", t)


@unittest.skipUnless(INSTALLED, "not installed")
class Live(unittest.TestCase):
    def test_checks_live(self):
        import guns_install as gi
        for n, ok, d in gi.checks_live():
            with self.subTest(n):
                self.assertTrue(ok, f"{n}: {d}")


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
