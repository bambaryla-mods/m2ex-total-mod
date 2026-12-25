"""Sidearms for the seven knightly-order shooters that had no melee weapon (user 2026-12-14).
python -m unittest tests.test_order_sidearms (from _session_tools). Builds into a temp folder, writes no game file."""
import copy, json, os, re, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import order_sidearms as S
import guns_mesh
from modeldb import parse


def entries(text):
    return {e["name"].lower(): e for e in parse(text)[2]}


def blocks(edu):
    return {re.match(r"type\s+([^;\r\n]*)", b)[1].strip(): b for b in re.split(r"(?m)^(?=type\s)", edu)[1:]}


def field(block, key):
    return re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", block)[1].strip()


class Sidearms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.built = S.build(cls.tmp.name)
        cls.mdb = S.rd(S.MODDB)
        cls.E = entries(cls.mdb)
        none = ("0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1", "no")
        cls.edu = S.edit_edu(S.rd(S.EDU), dict.fromkeys(S.SEC, none), force=True)      # as before the first --apply
        with open(S.BASELINE, encoding="utf-8") as f:
            cls.base = json.load(f)

    def mesh(self, name):
        return guns_mesh.Mesh(os.path.join(self.tmp.name, f"{name}_lod0.mesh"))

    def test_all_models_built(self):
        self.assertEqual([m["name"] for m in self.built], list(S.MODELS))

    def test_every_man_has_a_gun_and_a_sidearm(self):
        for n in S.MODELS:
            m = self.mesh(n)
            for cat in ("primaryactive0", "secondaryactive0"):
                groups = [g for g in m.groups if g.cat == cat]
                self.assertTrue(groups, (n, cat))
                self.assertTrue(all(len(g.tris) > 40 for g in groups), (n, cat))

    def test_the_sidearm_is_in_the_hand(self):
        """most of every sidearm group hangs on the weapon or right-hand bone (the rest is the scabbard)"""
        from build_gunmen import bone_names
        for n in S.MODELS:
            m = self.mesh(n)
            B, names = m.bone_idx(), bone_names(m)
            for g in (g for g in m.groups if g.cat == "secondaryactive0"):
                held = {names[int(B[i, 2])] for t in g.tris for i in t} & {"bone_weapon01", "bone_rhand"}
                self.assertTrue(held, (n, g.name))

    def test_nothing_on_the_hip_comes_and_goes(self):
        """a weapon group is drawn only while that weapon is out: a hilt, hatchet or scabbard in it would blink on the
        hip. The Santiago knights' scabbard is in an always-drawn group instead (final review 2026-12-14)"""
        for n in S.MODELS:
            m = self.mesh(n)
            hip = lambda g: sum(all(m.bone_idx()[i, 2] == 0 for i in t) for t in g.tris)
            for g in m.groups:
                if "active" in g.cat:
                    self.assertEqual(hip(g), 0, (n, g.name))
            if n in S.SCABBARD:
                self.assertGreater(hip(next(g for g in m.groups if g.name == S.SCABBARD[n])), 40, n)

    def test_no_shield_in_hand(self):
        from orders_build import shields
        for n in S.MODELS:
            self.assertEqual(shields.held_parts(self.mesh(n)), [], n)

    def test_texture_paths_stay(self):
        for man in self.built:
            e = self.E[man["name"]]
            for row in e["tex"]:
                self.assertEqual(list(row[1:3]), list(man["body"]), (man["name"], row[0]))
            for row in e["att"]:
                self.assertEqual(list(row[1:3]), list(man["att"]), (man["name"], row[0]))

    def test_edu_changes_only_the_seven(self):
        """their two weapon lines and nothing else"""
        old, new = blocks(self.edu), blocks(S.edit_edu(self.edu, S.SEC))
        self.assertEqual(list(old), list(new))
        self.assertEqual({t for t in old if old[t] != new[t]} - set(S.SEC), set())
        rest = lambda b: re.sub(r"(?m)^stat_sec(_attr)?[ \t][^\r\n]*", "", b)
        for t, (sec, attr) in S.SEC.items():
            self.assertEqual((field(new[t], "stat_sec"), field(new[t], "stat_sec_attr")), (sec, attr), t)
            self.assertEqual(rest(old[t]), rest(new[t]), t)

    def test_every_level_model_has_a_secondary_skeleton(self):
        """else the engine asserts 'Missing skeleton for secondary weapon'"""
        E = entries(S.edit_mdb(self.mdb, S.mounts(self.built)))
        for t in S.SEC:
            b = blocks(self.edu)[t]
            names = field(b, "armour_ug_models").split(",") + field(b, "soldier").split(",")[:1]
            for m in names:
                for mount in E[m.strip().lower()]["mounts"]:
                    self.assertTrue(mount["sskel"], (t, m))
                    self.assertEqual(mount["sec"], ["MTW2_Sword_Primary"], (t, m))

    def test_mdb_changes_only_the_nine(self):
        new = S.edit_mdb(self.mdb, S.mounts(self.built))
        E = entries(new)
        strip = lambda e: {k: v for k, v in e.items() if k != "span"}
        self.assertEqual(parse(new)[0], parse(self.mdb)[0])
        self.assertEqual(list(E), list(self.E))
        for n, e in self.E.items():
            a, b = strip(e), strip(E[n])
            if n in S.MODELS:
                a.pop("mounts"), b.pop("mounts")
            self.assertEqual(a, b, n)

    def test_second_run_changes_nothing(self):
        e, m = S.edit_edu(self.edu, S.SEC), S.edit_mdb(self.mdb, S.mounts(self.built))
        self.assertEqual(S.edit_edu(e, S.SEC), e)
        self.assertEqual(S.edit_mdb(m, S.mounts(self.built)), m)

    def test_a_later_run_keeps_the_generated_numbers(self):
        """stat_generator --write owns attack and charge: a re-apply must not put the starting 10 / 3 back"""
        e = S.edit_edu(self.edu, S.SEC).replace(S.SEC["ord_templar_xbow"][0], "16" + S.SEC["ord_templar_xbow"][0][2:])
        self.assertEqual(S.edit_edu(e, S.SEC), e)

    def test_the_hospitaller_bowmens_axe_becomes_a_sword(self):
        axe = ("9, 4, no, 0, 0, melee, melee_blade, slashing, axe, 90, 1", "ap")
        e = S.edit_edu(S.edit_edu(self.edu, {"ord_hospitaller_bow": axe}, force=True), S.SEC)
        b = blocks(e)["ord_hospitaller_bow"]
        self.assertEqual((field(b, "stat_sec"), field(b, "stat_sec_attr")),
                         ("9, 4, no, 0, 0, melee, melee_blade, piercing, sword, 90, 1", "no"))

    def test_remove_gives_the_old_text_back(self):
        sec, m = S.old_sec(self.edu), S.old_mounts(self.mdb)
        self.assertEqual(S.edit_edu(S.edit_edu(self.edu, S.SEC), sec, force=True), self.edu)
        self.assertEqual(S.edit_mdb(S.edit_mdb(self.mdb, S.mounts(self.built)), m), self.mdb)

    def test_baseline_knows_the_sidearm(self):
        b = S.edit_baseline(copy.deepcopy(self.base))
        for t, (sec, _attr) in S.SEC.items():
            atk, chg = (int(x) for x in sec.split(",")[:2])
            self.assertEqual((b["edu"][t]["sec_atk"], b["edu"][t]["sec_chg"]), (atk, chg))
            self.assertTrue(b["raw"][t]["stat_sec"].endswith(sec))
        self.assertEqual({t for t in b["edu"] if b["edu"][t] != self.base["edu"][t]} - set(S.SEC), set())

    def test_backup_takes_a_model_added_later_and_keeps_the_rest(self):
        with tempfile.TemporaryDirectory() as d:
            S._backup(d)
            mesh, old = os.path.join(d, "oc_templar_gun_lod0.mesh"), os.path.join(d, "old.json")
            with open(mesh, "wb") as f:
                f.write(b"original")
            with open(old, encoding="utf-8") as f:
                o = json.load(f)
            o["mounts"].pop("oc_templar_bow")
            o["mounts"]["oc_templar_gun"] = "original"
            with open(old, "w", encoding="utf-8") as f:
                json.dump(o, f)
            os.remove(os.path.join(d, "oc_templar_bow_lod0.mesh"))
            S._backup(d)
            with open(mesh, "rb") as f:
                self.assertEqual(f.read(), b"original")
            with open(old, encoding="utf-8") as f:
                o = json.load(f)
            self.assertEqual(o["mounts"]["oc_templar_gun"], "original")
            self.assertIn("oc_templar_bow", o["mounts"])
            self.assertTrue(os.path.exists(os.path.join(d, "oc_templar_bow_lod0.mesh")))


def weapons_on_hip(m):
    """hip-bound triangles in the weapon groups, which are drawn only while that weapon is out"""
    B = m.bone_idx()
    return sum(all(B[i, 2] == 0 for i in t) for g in m.groups if "active" in g.cat for t in g.tris)


class HipPieces(unittest.TestCase):
    """the other orders' shooters: only the hatchets, hilts and scabbards that came and went (user 2026-12-14)"""
    def test_only_hip_pieces_leave(self):
        for n in S.HIP:
            old = guns_mesh.Mesh(os.path.join(S.BACKUP if os.path.exists(os.path.join(S.BACKUP, f"{n}_lod0.mesh")) else S.CUSTOM,
                                              f"{n}_lod0.mesh"))
            new = copy.deepcopy(old)
            S.hip_pieces(new, n)
            self.assertGreater(weapons_on_hip(old), 0, n)
            self.assertEqual(weapons_on_hip(new), 0, n)
            B = old.bone_idx()
            self.assertEqual([(g.cat, g.name) for g in old.groups], [(g.cat, g.name) for g in new.groups])
            for a, b in zip(old.groups, new.groups):
                if "active" in a.cat:
                    self.assertEqual(b.tris, [t for t in a.tris if not all(B[i, 2] == 0 for i in t)], (n, a.name))
                    self.assertGreater(len(b.tris), 40, (n, a.name))
                elif a.name == S.SCABBARD.get(n):
                    self.assertEqual(len(b.tris) - len(a.tris), 166, n)
                else:
                    self.assertEqual(a.tris, b.tris, (n, a.name))
            again = copy.deepcopy(new)
            S.hip_pieces(again, n)
            self.assertEqual([g.tris for g in again.groups], [g.tris for g in new.groups], n)


class HospitallerSwords(unittest.TestCase):
    """they drew a 2.2 m glaive or a 2.8 m spear as if it were a sword (user 2026-12-14)"""
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.built = S.build_swords(tmp.name)
        cls.E = entries(S.rd(S.MODDB))
        cls.new = {n: guns_mesh.Mesh(os.path.join(tmp.name, f"{n}_lod0.mesh")) for n in S.SWORDS}
        cls.old = {n: guns_mesh.Mesh(os.path.join(S.SD, S.original(f"{n}_lod0.mesh"))) for n in S.SWORDS}

    def test_a_sword_in_the_hand(self):
        for n, m in self.new.items():
            P, B = m.positions(), m.bone_idx()
            groups = [g for g in m.groups if g.cat == "secondaryactive0"]
            self.assertEqual(len(groups), sum(g.cat == "secondaryactive0" for g in self.old[n].groups), n)
            for g in groups:
                v = sorted({i for t in g.tris for i in t})
                self.assertGreaterEqual(len(g.tris), 40, n)
                self.assertLess(P[v, 2].max() - P[v, 2].min(), 1.2, n)          # along the blade: was 2.2 and 2.8 m
                self.assertGreater(P[v, 2].min(), -0.25, n)                     # the pommel just behind the hand
                self.assertFalse((B[v, 2] == 0).any(), n)

    def test_all_else_stays(self):
        for n, m in self.new.items():
            o = self.old[n]
            self.assertEqual([g.cat for g in o.groups], [g.cat for g in m.groups], n)
            B = o.bone_idx()
            for a, b in zip(o.groups, m.groups):
                if a.cat == "primaryactive0":
                    self.assertEqual(b.tris, [t for t in a.tris if not all(B[i, 2] == 0 for i in t)], n)
                elif a.cat != "secondaryactive0":
                    self.assertEqual(a.tris, b.tris, (n, a.name))
            self.assertTrue((o.positions() == m.positions()[:o.N]).all(), n)

    def test_texture_paths_stay(self):
        for man in self.built:
            e = self.E[man["name"]]
            for row in e["tex"]:
                self.assertEqual(list(row[1:3]), list(man["body"]), man["name"])
            for row in e["att"]:
                self.assertEqual(list(row[1:3]), list(man["att"]), man["name"])


class Installed(unittest.TestCase):
    """the game files after --apply and stat_generator --write"""
    # unit: melee attack, charge, defence skill, recruit cost (the plan's table)
    WANT = {"ord_templar_gun": (9, 4, 5, 960), "ord_templar_xbow": (16, 3, 10, 900), "ord_santiago_bow": (10, 3, 6, 830),
            "ord_santiago_gun": (10, 3, 6, 1070), "ord_santiago_xbow": (16, 3, 10, 920),
            "ord_oathkeepers_bow": (19, 4, 12, 1050), "ord_oathkeepers_gun": (19, 4, 12, 1230),
            "ord_hospitaller_bow": (10, 3, 6, 800), "frostborn_bear_riders": (11, 6, 4, 2610)}

    def test_models_and_weapon_rows(self):
        E = entries(S.rd(S.MODDB))
        for n in S.MODELS:
            self.assertEqual(E[n]["mounts"][0]["sec"], ["MTW2_Sword_Primary"], n)
            m = guns_mesh.Mesh(os.path.join(S.CUSTOM, f"{n}_lod0.mesh"))
            self.assertTrue(any(g.cat == "secondaryactive0" and len(g.tris) > 40 for g in m.groups), n)

    def test_nothing_blinks_on_the_hip(self):
        for n in [*S.MODELS, *S.HIP, *S.SWORDS]:
            self.assertEqual(weapons_on_hip(guns_mesh.Mesh(os.path.join(S.CUSTOM, f"{n}_lod0.mesh"))), 0, n)

    def test_final_numbers(self):
        B = blocks(S.rd(S.EDU))
        got = {}
        for t in self.WANT:
            sec, arm, cost = (field(B[t], k).split(",") for k in ("stat_sec", "stat_pri_armour", "stat_cost"))
            got[t] = (int(sec[0]), int(sec[1]), int(arm[1]), int(cost[1]))
        self.assertEqual(got, self.WANT)


if __name__ == "__main__":
    unittest.main()
