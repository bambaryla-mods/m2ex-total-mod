"""The units as they stand in the live files. Many builders here cannot run any more (their source libraries are
deleted, see _need.py), so this checks what they left in the mod: every unit is whole, and the rules the skipped
tests guarded (orders, protectorates, regional units, Europa, King's Legion) still hold."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, p) for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build"))]
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))


def rd(*p, enc="latin-1"):
    with open(os.path.join(SD, *p), encoding=enc, newline="") as f:
        return f.read()


def field(b, k):
    m = re.search(r"(?m)^%s[ \t]+([^;\r\n]*)" % k, b)
    return [x.strip() for x in m.group(1).split(",")] if m else []


def soldiers(b):
    """the soldier models: the 'soldier' line, or every name inside a mixed unit's 'soldiers { skeleton .. { .. } }' block"""
    m = re.search(r"(?ms)^soldiers[ \t]+[^{]*(\{.*?^\})", b)
    if not m:
        return field(b, "soldier")[:1]
    return [l for l in re.findall(r"(?m)^[ \t]+([A-Za-z]\S*)[ \t]*\r?$", m.group(1)) if l != "default"]


class LiveUnits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from modeldb import parse
        cls.blocks = [b for b in re.split(r"(?m)^(?=type[ \t])", rd("export_descr_unit.txt")) if b.startswith("type")]
        cls.types = [re.sub(r"^type\s+|\s*(;.*)?$", "", b.split("\n")[0].rstrip("\r")) for b in cls.blocks]
        cls.B = dict(zip(cls.types, cls.blocks))
        cls.E = {e["name"].lower(): e for e in parse(rd("unit_models", "battle_models.modeldb"))[2]}
        cls.edb = rd("export_descr_buildings.txt")
        cls.pools = {}
        for l in re.findall(r"(?m)^[ \t]*recruit_pool[^\r\n]*", cls.edb):
            cls.pools.setdefault(l.split('"')[1], []).append(l)

    def test_types_unique(self):
        self.assertGreater(len(self.types), 2000)
        self.assertEqual(sorted({t for t in self.types if self.types.count(t) > 1}), [])

    def test_every_recruited_unit_exists(self):
        self.assertEqual(sorted(set(self.pools) - set(self.B)), [])

    def test_models_officers_and_mounts_exist(self):
        mounts = {m.lower() for m in re.findall(r"(?m)^type[ \t]+([^;\r\n]*?)[ \t]*(?:;.*)?\r?$", rd("descr_mount.txt"))}
        bad = []
        for t, b in self.B.items():
            names = soldiers(b) + field(b, "armour_ug_models") + re.findall(r"(?m)^officer[ \t]+([^;\s]+)", b)
            bad += [(t, n) for n in names if n and n.lower() not in self.E]
            bad += [(t, m) for m in field(b, "mount")[:1] if m.lower() not in mounts]
        self.assertEqual(bad, [])

    def test_names_and_descriptions_exist(self):
        keys = {k.lower() for k in re.findall(r"(?m)^\{([^}\r\n]+)\}", rd("text", "export_units.txt", enc="utf-16"))}
        bad = [(t, d + s) for t, b in self.B.items() for d in field(b, "dictionary")[:1]
               for s in ("", "_descr", "_descr_short") if (d + s).lower() not in keys]
        self.assertEqual(bad, [])

    def test_hidden_resources_declared(self):
        have = set(re.search(r"(?m)^hidden_resources([^\r\n]*)", self.edb).group(1).split())
        self.assertEqual(set(re.findall(r"hidden_resource (\w+)", self.edb)) - have, set())

    def test_regional_units_have_no_secondary_weapon_without_its_skeleton(self):
        """2026-11-23 load test: 'Missing skeleton for secondary weapon'"""
        bad = []
        for t, b in self.B.items():
            e = self.E.get(soldiers(b)[0].lower())
            if field(b, "dictionary")[0].startswith(("Prot_", "Rg_", "Ord_")) and e and e["mounts"] \
                    and not e["mounts"][0]["sskel"]:
                sec = field(b, "stat_sec")
                if sec and (sec[2] != "no" or sec[5] != "no"):
                    bad.append(t)
        self.assertEqual(bad, [])

    def test_europa_units(self):
        eu = {t: b for t, b in self.B.items() if soldiers(b)[0].startswith("eur_")}
        self.assertGreaterEqual(len(eu), 10)
        for t, b in eu.items():
            self.assertTrue({"europa", "slave"} & set(field(b, "ownership")), t)        # slave = Rebel Knights
            self.assertEqual(len(field(b, "armour_ug_levels")), len(field(b, "armour_ug_models")), t)

    def test_orders_are_never_recruited(self):
        from orders_build import roster as RS
        want = {RS.unit_type(o["id"], s) for o in RS.ALL for s in RS.pool_slots(o)}
        self.assertGreater(len(want), 100)
        self.assertEqual(sorted(want - set(self.B)), [])
        self.assertEqual(sorted(want & set(self.pools)), [])
        for t in want:
            self.assertEqual([x for x in field(self.B[t], "ownership") if x], ["commonwealth", "slave"], t)

    def test_order_units_without_a_shield_hold_none(self):
        """user 2026-11-29: 'crossbowmen and twohanders and halberdiers shouldnt have shields'"""
        import guns_mesh
        from regional_batch import shields as SH
        from orders_build import roster as RS, shields as OS
        bad = []
        for o in RS.ALL:
            for s in (x for x in RS.pool_slots(o) if x in RS.NO_SHIELD):
                b = self.B[RS.unit_type(o["id"], s)]
                for m in dict.fromkeys(field(b, "armour_ug_models")):
                    if OS.held_parts(guns_mesh.Mesh(SH._p(self.E[m.lower()]["lods"][0][0]))):
                        bad.append((o["id"], s, m))
                if field(b, "stat_pri_armour")[2] != "0":
                    bad.append((o["id"], s, "shield value"))
        self.assertEqual(bad, [])

    def test_order_skirmishers_at_light_cavalry_speed(self):
        """user 2026-11-29: "hunter's mounted skirmishers are freakishly fast" """
        self.assertLessEqual(float(field(self.B["ord_hunters_lcav"], "move_speed_mod")[0]), 1.15)

    def test_upgrades_lead_to_units_the_commonwealth_can_own(self):
        """2026-12-18: six links led to Avari/Moriquendi/Pharazim units the Commonwealth does not own (no texture row)"""
        u = open(os.path.join(SD, "..", "script", "ss63", "unit_upgrade_data.nut"), encoding="utf-8").read()
        nxt = re.findall(r'(?m)^    "([^"]+)" : "([^"]+)"', re.search(r"(?ms)^  next = \{\n(.*?)^  \}", u)[1])
        self.assertGreater(len(nxt), 350)          # 399 since the limited protectorate rosters (2026-12-18)
        self.assertEqual([(a, b) for a, b in nxt for t in (a, b)
                          if t not in self.B or "commonwealth" not in field(self.B[t], "ownership")], [])


if __name__ == "__main__":
    unittest.main()
