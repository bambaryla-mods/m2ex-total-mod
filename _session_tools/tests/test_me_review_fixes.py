"""Plan 1 final-review fixes (2026-11-24), checked on the LIVE files:
1. every me_ unit is recruitable in exactly the building levels its template is (a copy of each template line at that
   line's own level; lines differing only in their faction list collapse to one), never piled up in the template's first level;
2. no me_ unit keeps DaC's card_pic_dir (its cards live in ui/units/<faction>/);
3. no me_ unit keeps DaC's hit points / secondary attack / upgrade costs scale;
4. no replaced unit pairs an SS6.3 soldier (skeleton) with a DaC look of another weapon class or body family."""
import os, re, sys, json, unittest, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _need import need
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
SD = os.path.join(HERE, "..", "..", "data")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def blocks(text=None):
    out = {}
    for b in re.split(r"\r?\n(?=type\s)", text or rd(os.path.join(SD, "export_descr_unit.txt"))):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b
    return out


def lst(b, k):
    m = re.search(rf"(?m)^{k}[ \t]+([^;\r\n]*)", b)
    return [x.strip() for x in m.group(1).split(",")] if m else []


class TestRecruitLevels(unittest.TestCase):
    def test_templates_persisted(self):
        import unit_templates as ut
        T = ut.load()
        # bg_swaps.py (user 2026-12-08) made this one later: Anduin's general bodyguard, a copy of me_framsguard that no
        # building recruits, so it has no template lines
        me = [t for t in blocks() if t.startswith("me_") and t != "me_framsguard_bg"]
        self.assertEqual(sorted(set(me) - set(T)), [])
        for t, v in T.items():
            self.assertEqual(set(v), {"faction", "template", "tf", "officers", "tdic", "source"}, t)

    @need("data/_backup_me_units_2026-11-24")
    def test_levels_match_template(self):
        import unit_templates as ut
        T = ut.load()
        live = ut.slots(rd(os.path.join(SD, "export_descr_buildings.txt")).split("\n"))
        src = {k: ut.slots(rd(ut.SOURCES[k][1]).split("\n")) for k in ut.SOURCES}
        bad = []
        for t, v in sorted(T.items()):
            want = {key for key, ty, l in src[v["source"]] if ty == v["template"] and "hidden_resource prot_" not in l}
            got = {key for key, ty, l in live if ty == t and "hidden_resource prot_" not in l}   # 4b protectorate lines
            if want != got:
                bad.append((t, v["template"], len(want), len(got)))
        self.assertEqual(bad[:5], [], len(bad))

    def test_never_after_a_school_boon_run(self):
        """A level's school boon block is its TRAILING run of school-gated Commonwealth lines (rebuild_boon_data): no
        me_ line may sit inside or after that run (it would cut the run short)."""
        import unit_templates as ut
        school = re.compile(r"(?<!not )hidden_resource school_(polonus|romanus|britonus|burgher|native)\b")
        levels = collections.defaultdict(list)
        for key, ty, line in ut.slots(rd(os.path.join(SD, "export_descr_buildings.txt")).split("\n")):
            levels[key].append((ty, bool(school.search(line))))
        bad = []
        for key, rows in levels.items():
            others = [i for i, (ty, s) in enumerate(rows) if not ty.startswith("me_")]
            start = len(rows)                            # where the trailing run of the non-me_ lines begins
            for i in reversed(others):
                if not rows[i][1]:
                    break
                start = i
            if start < len(rows) and any(ty.startswith("me_") for ty, _ in rows[start:]):
                bad.append(key)
        self.assertEqual(bad[:5], [], len(bad))

    def test_no_identical_duplicates(self):
        import unit_templates as ut
        live = ut.slots(rd(os.path.join(SD, "export_descr_buildings.txt")).split("\n"))
        c = collections.Counter((key, line.strip()) for key, ty, line in live if ty.startswith("me_"))
        self.assertEqual([k for k, n in c.items() if n > 1][:3], [])


class TestBlocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B = blocks()
        cls.me = {t: b for t, b in cls.B.items() if t.startswith("me_")}
        cls.ss = {t: b for t, b in cls.B.items() if not t.startswith("me_") and not t.endswith(" me")}

    def test_no_mercs_card_dir(self):
        self.assertEqual([t for t, b in self.me.items() if lst(b, "card_pic_dir")][:5], [])

    def test_hit_points_on_our_scale(self):
        top = max(int(lst(b, "stat_health")[0]) for b in self.ss.values() if lst(b, "stat_health"))
        self.assertEqual([t for t, b in self.me.items() if int(lst(b, "stat_health")[0]) > top], [])

    def test_secondary_attack_scaled(self):
        """A missile unit's melee (stat_sec) is on our scale: median within 25% of the Middle-earth factions' own
        missile units."""
        import statistics, me_stats as ms
        me_facs = {f for g in ms.GROUPS.values() for f in g}

        def sec(bs):
            return [int(lst(b, "stat_sec")[0]) for b in bs if len(lst(b, "stat_pri")) > 2 and lst(b, "stat_pri")[2] != "no" and lst(b, "stat_sec")
                    and lst(b, "stat_sec")[0].isdigit() and int(lst(b, "stat_sec")[0]) > 0]
        mine = [b for b in self.ss.values() if set(lst(b, "ownership")) & me_facs and len(lst(b, "ownership")) <= 4]
        ours, theirs = statistics.median(sec(mine)), statistics.median(sec(self.me.values()))
        self.assertTrue(ours * 0.75 < theirs < ours * 1.25, (theirs, ours))

    def test_big_creatures_keep_their_numbers(self):
        """DaC's trolls never take an infantry template's head count: at most 12 men on foot when hit points are above 3.
        The half-trolls stay at 20 (user 2026-12-15: the troll halving leaves them out)."""
        half = {"me_isengard_half_trolls", "me_armoured_half_trolls", "me_savage_half_trolls"}
        big = {t: int(lst(b, "soldier")[1]) for t, b in self.me.items() if int(lst(b, "stat_health")[0]) > 3
               and int(lst(b, "soldier")[1]) > 12 and lst(b, "category") == ["infantry"]}     # mounted: DaC's rider count
        self.assertEqual(big, {t: 20 for t in half})

    def test_custom_cost_follows_cost(self):
        bad = [t for t, b in self.me.items() if lst(b, "stat_cost")[5] != lst(b, "stat_cost")[1]]
        self.assertEqual(bad[:5], [])


class TestGeneralUnits(unittest.TestCase):
    def test_every_new_faction_has_a_general_unit(self):
        """'there is no general unit for faction(lindon)' (unit_db.cpp 3974) at every start: each new faction owns a
        general unit, of the same category as its template faction's, and not a creature or a missile unit. Two were
        chosen by the user later: Anduin rides (Framsguard, 2026-12-08), Rhudaur walks (the Morholt's Chosen)."""
        chosen = {"anduin": ("me_framsguard_bg", "cavalry"), "rhudaur": ("me_morholt_chosen", "infantry")}
        import new_factions as nf, general_units as gu
        B = blocks()
        gens = {f: [t for t, b in B.items() if f in lst(b, "ownership") and "general_unit" in lst(b, "attributes")]
                for f in nf.NEW}
        self.assertEqual([f for f, g in gens.items() if not g], [])
        for f, g in gens.items():
            b = B[g[0]]
            if f in chosen:
                self.assertEqual((g[0], lst(b, "category")[0]), chosen[f])
            else:
                self.assertEqual(lst(b, "category"), [gu.template_category(f)], (f, g))
            self.assertEqual(lst(b, "stat_health")[0], "1", (f, g))
            self.assertEqual(lst(b, "stat_pri")[2], "no", (f, g))


class TestPairings(unittest.TestCase):
    @need("DAC")
    def test_classifier(self):
        """Crossbow skeleton + sword look and human skeleton + goblin look are caught; a same-skeleton pair (Arnor
        Militia) and DaC's dwarves-on-goblin-skeletons (Longbeard Phalanx) are not."""
        import build_models as bm
        found = {t for t, _, _ in bm.mismatches()}
        self.assertTrue({"Rhunnic Crossbowmen", "Uruk-Hai Crossbow", "Moria Halberd", "Half Men"} <= found, found)
        self.assertFalse({"Arnor Militia", "Longbeard Phalanx"} & found)

    def test_animation_weapon_matches_look(self):
        """Look-check: Eorling Swordsmen held spears with mace animations, Dalesmen sword-and-shield with two-handed
        ones. Every re-modelled land unit animates the same weapon its DaC look carries."""
        import json, build_models as bm, medm_import as mi, dac_import as di
        P = json.load(open(bm.PLAN, encoding="utf-8"))
        live, orig = bm.ss_blocks(rd(os.path.join(SD, "export_descr_unit.txt"))), bm.ss_blocks(bm.baseline_edu())
        bad = []
        for f in P["factions"].values():
            for r in f["replace"]:
                t = r["ss_type"]
                if r["clone"] or t not in live or bm._models(live[t]) == bm._models(orig[t]) or bm._is_ship(live[t]):
                    continue
                a = bm._soldier_skeleton(bm.SS, live[t])
                b = bm._soldier_skeleton(di.DAC_MOD, di.dac_unit(r["dac_type"])["block"])
                if bm.weapon_kind(a) != bm.weapon_kind(b):
                    bad.append((t, bm.weapon_kind(a), r["dac_type"], bm.weapon_kind(b)))
        self.assertEqual(bad[:5], [], len(bad))

    def test_swapped_soldier_carries_secondary(self):
        """'Missing skeleton for secondary weapon in skeleton-model me_merchants, used by unit Gondor Cavalry' (startup
        Script Error): a unit with a secondary weapon needs a soldier model with a secondary skeleton."""
        import build_models as bm, medm_import as mi
        live = bm.ss_blocks(rd(os.path.join(SD, "export_descr_unit.txt")))
        bad = []
        for t, b in live.items():
            sol = (lst(b, "soldier") or [""])[0]
            sec = lst(b, "stat_sec")
            if (sol.startswith("me_") and len(sec) > 5 and sec[0].isdigit() and int(sec[0]) > 0
                    and not bm.has_elephant_mount(b)):           # what the engine checks (elephants: crew, exempt)
                e = mi.first_entry(bm.SS, sol)
                if e and not any(q["sskel"] for q in e["mounts"]):
                    bad.append((t, sol))
        self.assertEqual(bad[:5], [], len(bad))

    @need("DAC")
    def test_no_class_or_family_mismatch(self):
        import build_models as bm
        self.assertEqual(bm.mismatches(live=True), [])


if __name__ == "__main__":
    unittest.main()
