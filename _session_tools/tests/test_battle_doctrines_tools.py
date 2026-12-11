"""Undead collapse (battle doctrines remnant, 2026-12-01): EDU morale unlock, undead/hell roster lists, test battles."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..")
MOD = os.path.abspath(os.path.join(TOOLS, ".."))
sys.path.insert(0, TOOLS)

EDU = os.path.join(MOD, "data", "export_descr_unit.txt")

UNDEAD_UNLOCK = ["Undead Skeleton Warriors", "Undead Skeleton Spearmen", "Tomb Skeleton Warriors",
                 "Tomb Skeleton Spearmen", "Tomb Skeleton Archers", "Undead Zombies", "Undead Crypt Ghouls",
                 "Tomb Scorpion Legion", "Tomb Skeleton Horsemen", "Tomb Skeleton Horse Archers",
                 "Wreck Zombie Gunners", "Wreck Zombie Pistoleers", "Wreck Zombie Firewater Mob", "Wreck Deck Gunners",
                 "Wreck Men o Bones", "tw_draugr", "tw_draugr_archers", "tw_draugr_spearmen", "Tomb Skull Catapult",
                 "Wreck Carronade", "Wreck Queen Bess"]
HELL_UNLOCK = []   # the 4 hell rabble types were locked again when the doctrines were dropped (2026-12-01)
UNDEAD_ELITE = ["Undead Wight Guard", "Tomb Royal Guard", "Tomb Ushabti", "Tomb Ushabti Great Bows", "Tomb Mummies",
                "Undead Grave Guard Greatswords", "Undead Grave Guard Halberdiers", "Tomb Guard", "Tomb Guard Halberdiers",
                "Undead Black Knights", "Undead Barded Black Knights", "Tomb Casket of Souls"]
HELL_ELITE = ["Hell Bloodletters", "Hell Daemonettes", "Hell Plaguebearers", "Hell Nurglings", "Hell Horrors",
              "Hell Slaaneshi Champions", "Hell Slaaneshi Knights"]



def read(p):
    with open(p, encoding="utf-8", errors="surrogateescape") as f:
        return f.read()


def mental_lines(text):
    """{type name: stat_mental line} for every EDU type block."""
    out, cur = {}, None
    for line in text.split("\n"):
        m = re.match(r"^type\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
        elif cur and line.startswith("stat_mental"):
            out[cur] = line
    return out


def relock(text):
    """The live file may already be unlocked: put lock_morale back on the listed types so unlock() has work to do."""
    want = set(UNDEAD_UNLOCK + HELL_UNLOCK)
    out, cur = [], None
    for line in text.split("\n"):
        m = re.match(r"^type\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
        elif cur in want and line.startswith("stat_mental") and "lock_morale" not in line:
            line = line.rstrip() + ", lock_morale"
        out.append(line)
    return "\n".join(out)


class TestUnlock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import unlock_morale
        cls.u = unlock_morale
        cls.text = read(EDU)

    def test_unlock_list_is_the_spec_list(self):
        self.assertEqual(sorted(self.u.UNLOCK), sorted(UNDEAD_UNLOCK + HELL_UNLOCK))

    def test_unlock_only_removes_token(self):
        # run on a copy that still has every lock (re-lock the listed lines if the live file is already unlocked)
        locked = relock(self.text)
        new, names = self.u.unlock(locked)
        self.assertEqual(sorted(names), sorted(self.u.UNLOCK))
        a, b = locked.split("\n"), new.split("\n")
        self.assertEqual(len(a), len(b))
        changed = [(x, y) for x, y in zip(a, b) if x != y]
        self.assertEqual(len(changed), len(self.u.UNLOCK))
        for old, cur in changed:
            self.assertTrue(old.startswith("stat_mental"))
            self.assertNotIn("lock_morale", cur)
            self.assertEqual(re.sub(r",\s*lock_morale", "", old), cur)  # morale number untouched

    def test_unlock_is_idempotent(self):
        once = self.u.unlock(relock(self.text))[0]
        self.assertEqual(self.u.unlock(once)[1], [])

    def test_elite_stay_locked(self):
        new = self.u.unlock(relock(self.text))[0]
        ml = mental_lines(new)
        for t in UNDEAD_ELITE + HELL_ELITE:
            self.assertIn("lock_morale", ml[t], t)
        for t in UNDEAD_UNLOCK + HELL_UNLOCK:
            self.assertNotIn("lock_morale", ml[t], t)


class TestRosters(unittest.TestCase):
    def test_rosters(self):
        import gen_battle_rosters as g
        r = g.build(read(EDU))
        self.assertGreater(len(r["undead"]), 0)
        self.assertGreater(len(r["hell"]), 0)
        for t in UNDEAD_UNLOCK + UNDEAD_ELITE:
            self.assertIn(t, r["undead"], t)
        for t in HELL_UNLOCK + HELL_ELITE:
            self.assertIn(t, r["hell"], t)
        for t in ["tw_draugr", "Grail knights", "Undead Zombies"]:
            self.assertIn(t, r["undead"])
        self.assertIn("Hell Marauders", r["hell"])
        self.assertNotIn("holk Spawn", r["undead"])
        self.assertNotIn("tdp_ferry", r["undead"])
        self.assertEqual(set(r["undead"]) & set(r["hell"]), set())


class TestRosterExtras(unittest.TestCase):
    def test_roster_data_is_current(self):
        import gen_battle_rosters as g
        live = read(os.path.join(MOD, "script", "ss63", "battle_roster_data.nut"))
        self.assertEqual(live, g.render(g.build(read(EDU))))

    def test_ownership_comment_ignored(self):
        import gen_battle_rosters as g
        edu = "type             A\ncategory         infantry\nownership        slave, undead ; old note\n"
        self.assertEqual(g.build(edu)["undead"], ["A"])

    def test_unlock_reports_missing_names(self):
        import unlock_morale as u
        self.assertEqual(u.missing("type             Undead Zombies\n"), sorted(set(u.UNLOCK) - {"Undead Zombies"}))
        self.assertEqual(u.missing(read(EDU)), [])

    def test_unlock_both_token_forms(self):
        import unlock_morale as u
        t = "type             Undead Zombies\nstat_mental      40, lock_morale, normal, untrained\n"
        new, names = u.unlock(t)
        self.assertEqual(names, ["Undead Zombies"])
        self.assertIn("stat_mental      40, normal, untrained", new)


class TestTestBattles(unittest.TestCase):
    def test_strip_titles_only_removes_own_keys(self):
        import doctrine_battles as d
        s = "{A_TITLE}x\r\n{DOC_UNDEAD_TITLE}t\r\n{DOC_UNDEAD_DESCR}d\r\n{DOC_OTHER_TITLE}keep"
        self.assertEqual(d.strip_titles(s), "{A_TITLE}x\r\n{DOC_OTHER_TITLE}keep")


if __name__ == "__main__":
    unittest.main()
