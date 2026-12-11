"""Test battles for the stat generator: one unit against one, both carrying the GENERATED numbers (written for the
battles' units only, exactly what --write would put there).

History: STAT_Test_01 (2026-12-09, 2 Lindon Professional Axemen vs 2 Eneidain Heavy Infantry (Swords)): the 32 better
elves won clearly (lost 89 of 261, killed 332 of 433) where the Lanchester estimate said they lose. User then: "remove
all the historical battles and add a few others that you think are worth checking. I think polish knights vs yrch
equivalent would be important too" -> the STAT_ battles below, each a design matchup.

--apply   writes the units' generated fields, installs the battles, keeps the old field values in
          stat_generator/battle_manifest.json
--remove  puts the old field values back (field by field, no whole-file restore) and removes the battles
          (python -m stat_generator --write refuses while the manifest exists: the baseline must freeze today's numbers)
Leave the battles installed until the user says to drop them (feedback-keep-test-battles).
usage: python stat_battle.py [--apply | --remove]     (no flag: print the descr_battles)"""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dec03 import battles as B
from dec03.common import rd, wr
from tier_rebalance import edu as E
from stat_generator import __main__ as GM, baseline as BL, prices, tables, write as W

MAN = os.path.join(HERE, "stat_generator", "battle_manifest.json")
# (folder, title, description, [(faction, [(type, armour step)])]) - side 0 attacks (the player), side 1 defends
BATTLES = [
    ("STAT_Test_01", "Stat test: Polish knights vs Yrch champions",
     "Polonus Knights (30 noble lancers) against Yrch Champions (42 veteran warg riders), the best Yrch cavalry. "
     "Yrch = Commonwealth level: the knights should win.",
     [("commonwealth", [("Polish Knights", 0)]), ("yrch", [("me_champions_of_the_white_hand", 0)])]),
    ("STAT_Test_02", "Stat test: CW militia vs Northmen professionals",
     "Lithuanian Light Spears (CW militia, 86 men) against Liadan Spearmen (Dunland professionals, 65 men). "
     "Design: Commonwealth militia beat Northmen professionals.",
     [("commonwealth", [("Lithuanian Light Spears", 0)]), ("dunland", [("me_liadan_spearmen", 0)])]),
    ("STAT_Test_03", "Stat test: CW professionals vs Tanarukk",
     "Teutonic Sergeant Spearmen (CW professionals, 65 men) against Tanarukk Boyz (86 men). "
     "Design: Tanarukk = hell level, they should win.",
     [("commonwealth", [("ord_teutonic_spear", 0)]), ("tanarukk", [("Mutate Boyz", 0)])]),
    ("STAT_Test_04", "Stat test: Yrch vs Uruks",
     "Yrch Raiders (65 men) against Uruk Raiders (54 men). Design: Yrch above the Uruks.",
     [("yrch", [("Uruk-Hai Raiders", 0)]), ("uruks", [("Mordor Orcs Illusion", 0)])]),
    ("STAT_Test_05", "Stat test: Polish foot knights vs Hell marauders",
     "Polonus Foot Knights (CW royal foot, 47 men) against Hell Marauders (Hell professionals, 125 men). "
     "Design: CW elites beat Hell professionals (the estimate says they lose).",
     [("commonwealth", [("Dismounted Polish Knights", 0)]), ("hell", [("Hell Marauders", 0)])]),
    ("STAT_Test_06", "Stat test: trolls vs citadel guard",
     "Uruk Mountain Trolls (16 trolls, 8 hit points each) against Gondor Citadel Guard (39 elite men). "
     "Trolls cost about three times as much: they should win.",
     [("uruks", [("Mountain Trolls", 0)]), ("gondor", [("Kingsguard", 0)])]),
    # 02 was lost by the militia (user 2026-12-09): Lithuanian Light Spears carry vanilla's `spear` = long spear,
    # penalties against infantry; the Liadan only light_spear. The fair rematch: CW militia without the long spear.
    ("STAT_Test_07", "Stat test: CW militia (no long spear) vs Northmen",
     "Bohemian Light Spears (CW militia, light spears only, 86 men) against Liadan Spearmen (Dunland professionals, "
     "65 men). The fair rematch of battle 02, whose Lithuanian spears carry the long-spear penalty against infantry. "
     "Test: the Bohemians' stat_health second number is set to 2 like the Liadan (was 1).",
     [("commonwealth", [("Bohemian Medium Spears", 0)]), ("dunland", [("me_liadan_spearmen", 0)])]),
]
TYPES = sorted({t for _n, _t, _d, fixed in BATTLES for _f, us in fixed for t, _a in us})
# one-off field tests on battle 07's militia, one change at a time (not writer fields: battles only):
# - 2026-12-09 attack delay 45 -> 25 (stat_pri second-to-last): user saw no difference
# - 2026-12-09 stat_health second number 1 -> 2 like the Liadan (vanilla header: hit points of a mount or attached
#   animal; vanilla foot units 0, but 900+ SS6.3 foot units carry 1-6): does the engine read it for infantry?
EDITS = {"Bohemian Medium Spears": {"stat_health": (1, "2")}}      # type: {line key: (comma field, new text)}


def _edit(data, want):
    """data with the fields of `want` set; returns (data, {type: {key: [field, old text]}}) - the old values in the
    same shape, so _edit(data, old) undoes it"""
    lines, blocks = E._blocks(data)
    old = {}
    for s, e in blocks:
        name = E._split(lines[s])[2].decode("latin-1").strip()
        if name not in want:
            continue
        first = E._first_lines(lines, s, e)
        for key, (idx, text) in want[name].items():
            i = first[key.encode()]
            fields = E._split(lines[i])[2].split(b",")
            old.setdefault(name, {})[key] = [idx, fields[idx].strip().decode("latin-1")]
            lines[i] = E._set_text(lines[i], idx, str(text).encode("latin-1"))
    missing = set(want) - set(old)
    if missing:
        sys.exit("not in the unit file: %s" % sorted(missing))
    return b"".join(lines), old


def descr(name, fixed):
    B.FIXED, B.NAME, B.AREAS = fixed, name, B.AREAS[:2]
    return B.descr().replace("dec-03 fixed-units battle (generated by _session_tools/dec03/battles.py)",
                             "stat generator test battle (generated by _session_tools/stat_battle.py)")


def _strip(t):
    return "".join(l for l in t.splitlines(True) if not re.match(r"\{STAT_TEST_\d+_(TITLE|DESCR)\}", l))


def _check_owners(data):
    blocks = {}
    for blk in re.split(r"(?m)^type\s+", data.decode("latin-1"))[1:]:
        m = re.search(r"(?m)^ownership\s+(.*)$", blk)
        blocks[blk.splitlines()[0].strip()] = [x.strip() for x in (m.group(1) if m else "").split(",")]
    bad = [(t, f) for _n, _t, _d, fixed in BATTLES for f, us in fixed for t, _a in us if f not in blocks.get(t, [])]
    if bad:
        sys.exit("faction does not own the unit: %s" % bad)


def _generated(data):
    """{type: unit-file changes} for the battles' units, from the generator as it stands"""
    rule = prices.fit(E.read(GM.VANILLA), tables.load())
    base = BL.load()
    rows = [r for r in GM.build(data, base, rule)[0] if r["type"] in TYPES]
    fields = E.read_fields(data)
    edu, _merc, _notes = W.changes(rows, {"edu": {t: (base["edu"].get(t) or fields[t]) for t in TYPES},
                                          "mercs": {}}, rule)
    missing = [t for t in TYPES if t not in edu]
    if missing:
        sys.exit("not generated: %s" % missing)
    return edu


def apply():
    if os.path.exists(MAN):
        sys.exit("already applied (%s): run --remove first" % MAN)
    data = E.read()
    _check_owners(data)
    new = _generated(data)
    now = E.read_fields(data)
    old = {t: {k: now[t].get(k) for k in c} for t, c in new.items()}
    t = _strip(rd(B.TXT, "utf-16"))
    nl = "\r\n" if "\r\n" in t else "\n"
    patched, old_edits = _edit(E.write_fields(data, new), EDITS)
    json.dump({"dirs": [b[0] for b in BATTLES], "tail": t[len(t.rstrip("\r\n")):], "edu": old, "edits": old_edits},
              open(MAN, "w"), indent=1)
    W._replace(W.EDU_PATH, patched)
    add = []
    for name, title, text, fixed in BATTLES:
        d = os.path.join(B.CUSTOM, name)
        os.makedirs(d, exist_ok=True)
        for f in ("map.wfc", "snapshot_battle.tga"):
            shutil.copy2(os.path.join(B.MAP, f), os.path.join(d, f))
        open(os.path.join(d, "descr_battle.txt"), "w", encoding="latin-1", newline="").write(descr(name, fixed))
        add += [f"{{{name.upper()}_TITLE}}{title}", f"{{{name.upper()}_DESCR}}{text}"]
    wr(B.TXT, t.rstrip("\r\n") + nl + nl.join(add) + nl, "utf-16")
    if os.path.exists(B.TXT + ".strings.bin"):
        os.remove(B.TXT + ".strings.bin")
    for ty, c in sorted(new.items()):
        print(ty, {k: (old[ty][k], v) for k, v in c.items() if old[ty][k] != v and k in
                   ("men", "pri_atk", "pri_chg", "sec_atk", "arm", "dfn", "shd", "mor", "hp", "cost", "training")})
    for ty, keys in sorted(old_edits.items()):
        for key, (idx, was) in keys.items():
            print(ty, "%s field %d: %s -> %s" % (key, idx, was, EDITS[ty][key][1]))


def remove():
    m = json.load(open(MAN))
    undo = {t: {k: tuple(v) for k, v in keys.items()} for t, keys in m.get("edits", {}).items()}
    W._replace(W.EDU_PATH, _edit(E.write_fields(E.read(), m["edu"]), undo)[0])
    for d in m["dirs"]:
        shutil.rmtree(os.path.join(B.CUSTOM, d), ignore_errors=True)
    t = _strip(rd(B.TXT, "utf-16"))
    wr(B.TXT, t.rstrip("\r\n") + m["tail"], "utf-16")
    if os.path.exists(B.TXT + ".strings.bin"):
        os.remove(B.TXT + ".strings.bin")
    os.remove(MAN)
    print("removed", m["dirs"], "and put back", sorted(m["edu"]))


if __name__ == "__main__":
    if "--remove" in sys.argv:
        remove()
    elif "--apply" in sys.argv:
        apply()
    else:
        for name, _title, _text, fixed in BATTLES:
            print(descr(name, fixed))
