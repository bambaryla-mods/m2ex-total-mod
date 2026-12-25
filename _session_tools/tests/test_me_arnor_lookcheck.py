"""Arnor look-check decisions (user, 2026-11-24; me_build/arnor_lookcheck.py), checked on the LIVE files."""
import os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def blocks():
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", rd(os.path.join(SD, "export_descr_unit.txt"))):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b
    return out


def lst(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []


class TestArnorLookcheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import arnor_lookcheck as al
        cls.al, cls.B = al, blocks()
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))

    def test_upgrade_looks(self):
        """Each unit's armour levels show exactly the decided looks, base first, one level per look."""
        for t, looks in self.al.UPGRADE.items():
            b = self.B[t]
            self.assertEqual(lst(b, "armour_ug_models"), looks, t)
            self.assertEqual(len(lst(b, "armour_ug_levels")), len(looks), t)

    def test_soldier_switched(self):
        for t, sol in self.al.SOLDIER.items():
            self.assertEqual(lst(self.B[t], "soldier")[0], sol, t)

    def test_deleted_everywhere(self):
        for t in self.al.DELETE:
            self.assertNotIn(t, self.B)
            self.assertNotIn(f'"{t}"', self.edb, t)

    def test_moved_to_eriador(self):
        for t, (tpl, name) in self.al.TO_ERIADOR.items():
            self.assertEqual([o for o in lst(self.B[t], "ownership") if o != "commonwealth"], ["eriador"], t)   # 4b
            lines = [l for l in re.findall(rf'(?m)^[ \t]*recruit_pool[ \t]+"{re.escape(t)}"[^\r\n]*', self.edb)
                     if "hidden_resource prot_" not in l]   # 4b protectorate lines
            self.assertTrue(lines, t)
            self.assertTrue(all(re.search(r"factions\s*\{\s*eriador,\s*\}", l) for l in lines), t)
            text = open(os.path.join(SD, "text", "export_units.txt"), encoding="utf-16").read()
            dic = lst(self.B[t], "dictionary")[0]
            self.assertRegex(text, r"(?m)^\{" + re.escape(dic) + r"\}" + re.escape(name) + r"\s*$")


class TestEngineRules(unittest.TestCase):
    def test_elephant_class_units_have_no_officers(self):
        """Look-check: ME_Look_4 aborted - 'Unit_db error: elephant units may not have officers' (me_lindon_chariot);
        the engine cannot create such a unit at all. Chariots, wolves, war wagons etc. use elephant-class mounts."""
        import engine_rules as er
        self.assertEqual(er.elephant_officers(), [])


class TestAttachmentSkeletons(unittest.TestCase):
    def test_every_model_skeleton_exists(self):
        """ME_Look_5 crashed again: 'Model me_crag_dual uses attachment skeleton MTW2_Goblin_Sword_Primary which does
        not exist' (fatal in battle; the import only checked the primary/secondary skeletons, not the attachment ones).
        Every skeleton name any modeldb entry uses - primary, secondary and their attachments - exists in SS6.3."""
        import attachment_skeletons as ask
        self.assertEqual(ask.missing(), {})


class TestLookcheckMovesAndOfficers(unittest.TestCase):
    """User, ME_Look_5: Auroch Riders are dwarves (Duergar); Teraig units are orcs (Scros); Dourhands use the Iron Axes
    model as officer instead of 'good dwarf' captains."""
    @classmethod
    def setUpClass(cls):
        import build_new_units as bn
        cls.bn, cls.B = bn, blocks()
        cls.edb = rd(os.path.join(SD, "export_descr_buildings.txt"))

    def test_moved(self):
        import unit_templates as ut
        T = ut.load()
        for t, fac in self.bn.MOVES.items():
            self.assertEqual(lst(self.B[t], "ownership")[:1], [fac], t)
            lines = re.findall(rf'(?m)^[ \t]*recruit_pool[ \t]+"{re.escape(t)}"[^\r\n]*', self.edb)
            self.assertTrue(lines and all(re.search(rf"factions\s*\{{\s*{fac},\s*\}}", l) for l in lines), t)
            self.assertEqual(T[t]["faction"], fac, t)

    def test_officer_sets(self):
        """One officer set per faction (user: 'cleanup the officers because there's everything mixed in there'); Scros
        foot = the Iron Axes model, Duergar foot = the Dourhand Axemen model; elephant-class mounts carry none."""
        import engine_rules as er
        el = er.elephant_mounts()
        self.assertEqual(self.bn.OFFICERS["scros"]["foot"], ["me_crag_orc_blunt_upg_dourhands"])
        self.assertEqual(self.bn.OFFICERS["duergar"]["foot"], ["me_belegost_warriors"])
        for t, b in self.B.items():
            fac = lst(b, "ownership")[:1]
            if t.startswith("me_") and fac and fac[0] in self.bn.OFFICERS:
                mount = (lst(b, "mount") or [""])[0].lower()
                want = [] if mount in el else self.bn.OFFICERS[fac[0]]["mounted" if mount else "foot"]
                self.assertEqual(re.findall(r"(?m)^officer[ \t]+([^;\s]+)", b), want, t)

    def test_officer_models_fit_the_mount(self):
        """An officer model needs an entry for its unit's mount class ('none' on foot): carn_dum_maces (horse only) was a
        foot officer of Rhudaur units."""
        from modeldb import parse
        import faction_textures as ft
        ents = {}
        for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]:
            ents.setdefault(e["name"].lower(), e)
        cls = {}
        for blk in re.split(r"(?m)^(?=type\s)", rd(os.path.join(SD, "descr_mount.txt"))):
            m, c = re.match(r"type[ \t]+([^;\r\n]+)", blk), re.search(r"(?m)^class[ \t]+(\S+)", blk)
            if m and c:
                cls[m.group(1).strip().lower()] = c.group(1).lower()
        bad = []
        for t, b in self.B.items():
            if not t.startswith("me_"):
                continue
            need = cls.get((lst(b, "mount") or [""])[0].lower(), "none")
            for o in re.findall(r"(?m)^officer[ \t]+([^;\s]+)", b):
                if need not in {q["type"].lower() for q in ents[o.lower()]["mounts"]}:
                    bad.append((t, o, need))
        self.assertEqual(bad[:5], [], len(bad))

    def test_dourhand_unit_sizes(self):
        """'Dourhands have freakishly small unit sizes' (Elite Flails 15, Elite Grenadiers 7 men): the Duergar take the
        strongest dwarves' per-man stats, but a normal dwarf head count."""
        for t, b in self.B.items():
            if t.startswith("me_dourhand") and not lst(b, "mount"):
                # 30 until the stat generator (2026-12-09): elite dwarves are few by the user's own ranking, 22 to 29 men
                self.assertGreaterEqual(int(lst(b, "soldier")[1]), 22, t)


class TestFactionFlags(unittest.TestCase):
    def test_own_symbols(self):
        """The user's flags (Anduin Vale bear, Angmari snowflake): Anduin / Rhudaur symbols are their own, not their
        templates' (Dale / Angmar) copies, and their banner bearers are banner_anduin / banner_rhudaur."""
        import faction_symbols as fs
        for fac, (tpl, _, _) in fs.FLAGS.items():
            for rel in fs.targets(fac):
                mine, theirs = os.path.join(SD, rel % fac), os.path.join(SD, rel % tpl)
                self.assertNotEqual(open(mine, "rb").read(), open(theirs, "rb").read(), rel % fac)
        edu = rd(os.path.join(SD, "export_descr_unit.txt"))
        self.assertIn("officer          banner_anduin", edu)
        self.assertIn("officer          banner_rhudaur", edu)


class TestSkeletonSpelling(unittest.TestCase):
    @need("DAC")
    def test_exact_spelling_kept(self):
        """Dourhand / Teraig Halberds were invisible: SS6.3 has BOTH MTW2_Dwarf_Halberd_Primary (the soldier skeleton)
        and MTW2_Dwarf_Halberd_primary (an attachment one), and the case respelling turned DaC's _Primary into
        _primary ('anim not valid: stand_a_to_walk ... for skeleton MTW2_Dwarf_Halberd_primary'). An imported entry keeps
        DaC's spelling whenever SS6.3 has that exact name."""
        import skeleton_spelling as sp
        self.assertEqual(sp.wrong()[:5], [])


class TestMoreLookcheck(unittest.TestCase):
    def test_camel_textures(self):
        """'Muhad Beastmasters have textureless camels': SS6.3's Mount_Camel pointed every faction at the war dog's
        texture (pre-existing). It uses the vanilla camel textures (in the game's packs, as DaC does)."""
        from modeldb import parse
        e = next(e for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]
                 if e["name"].lower() == "mount_camel")
        self.assertEqual({r[1] for r in e["tex"]}, {"unit_models/Mounts/Camel/textures/camel.texture"})

    def test_goblin_king_gone(self):
        """User: 'Goblin King needs to go'."""
        self.assertNotIn("me_goblin_king", blocks())
        self.assertNotIn('"me_goblin_king"', rd(os.path.join(SD, "export_descr_buildings.txt")))
        import json
        self.assertIn("Goblin King", json.load(open(os.path.join(HERE, "..", "me_build", "excluded_skeletons.json"))))


class TestTextureSizes(unittest.TestCase):
    def test_dxt_sides_multiple_of_4(self):
        """ME_Look_5's real crash (every crash report): access violation in Gfx::Texture::Update while M2EX resampled
        me_dourhand_grenadiers' 2048x2046 attachment texture. No modeldb texture has a side that is not a multiple of 4."""
        import texture_sizes as ts
        self.assertEqual(ts.bad(), [])


class TestFactionTextures(unittest.TestCase):
    def test_every_owner_has_texture_rows(self):
        """Look-check: Moriquendi Gladeriders had no horse (Mount_Nazgul_Horse had no 'thorns' row). Every model a
        unit shows - soldier, looks, mount - has a texture row for each of its owners."""
        import faction_textures as ft
        self.assertEqual(ft.gaps(), {})

    def test_officer_models_too(self):
        """ME_Look_5 crashed: 'There is no texture specified for model dc_iron_guard_upg and faction name duergar'
        (an OFFICER model; fatal in battle) and Sindar Riders' officers were invisible (high_elves_captain, no lindon)."""
        from modeldb import parse
        ents = {}
        for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]:
            ents.setdefault(e["name"].lower(), e)
        for model, fac in (("dc_iron_guard_upg", "duergar"), ("high_elves_captain", "lindon"),
                           ("lorien_captain", "noldor"), ("IS_captain", "scros"),
                           ("Dwarf_Captain", "duergar")):              # the GENERAL's model (descr_character), crash #3
            self.assertIn(fac, {r[0].lower() for r in ents[model.lower()]["tex"]}, model)


if __name__ == "__main__":
    unittest.main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
