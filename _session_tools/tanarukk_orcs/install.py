"""Register the Tanarukk orcs in SS6.3 (user 2026-12-13).

    <toolkit>/runtime/python.exe tanarukk_orcs/install.py [--dry] | --apply | --remove

4 militia units (one kit each, 4 bodies = armour levels), the Blackrocks (professional), ballista + catapult with peon crews
(the Tanarukk lose the Mordor ones), the Korkron general as the one officer of every Tanarukk unit, the orc shaman as
their general's figure, the same officer as their captain's figure. Recruit lines twin a Tanarukk unit of the same role.
--apply on an installed mod takes the old run out first; stats are then the plain ones below: run `python -m
stat_generator --write --force` after it. The meshes come from models.py (_stage_tanarukk); once they are in data/ a re-run
works without the stage. Removal restores the officers and engine lines from tanarukk_orcs/installed.json.
"""
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
sys.path[:0] = [str(TOOLS), str(TOOLS / "unit_models"), str(HERE)]
import modeldb  # noqa: E402
import tags  # noqa: E402

DATA = TOOLS.parent / "data"
STAGE = TOOLS / "_stage_tanarukk"
WTW = TOOLS.parents[2] / "UnitLibrary" / "WTW" / "data"
DIR = "unit_models/_Units/tanarukk_wtw"
MANIFEST = HERE / "installed.json"
BACKUP = DATA / "_backup_tanarukk_orcs_2026-12-13"
EDU, EDB = DATA / "export_descr_unit.txt", DATA / "export_descr_buildings.txt"
MDB, CHAR = DATA / "unit_models" / "battle_models.modeldb", DATA / "descr_character.txt"
TXT = DATA / "text" / "export_units.txt"

SHIELD = "fs_test_shield"
MACE, SWORD = "MTW2_Mace_Primary", "MTW2_Sword_Primary"


def row(typ, skel, pri, sskel="", sec=()):
    return dict(type=typ, pskel=skel, sskel=sskel, pri=list(pri), sec=list(sec))


def riding(shield):                                     # boars are their only mounts: the 1.0 boar riders' own skeleton
    a = [SWORD, SHIELD] if shield else [SWORD]
    return [row(t, "warhammer_orc_boar_sword", a) for t in ("horse", "camel")] + [row("elephant", "MTW2_Elephant_Crew", [SWORD])]


KIT = {
    "great_axe": [row("none", "MTW2_Halberd_Primary", ["MTW2_Pike_primary"])],
    "axe": [row("none", "MTW2_Mace", [MACE, SHIELD])],
    "spear": [row("none", "MTW2_Spear", ["MTW2_Spear_primary", SHIELD])],
    "javelin": [row("none", "MTW2_Fast_Javelin", ["MTW2_Javelin_primary", SHIELD], "MTW2_Fast_Mace", [MACE, SHIELD])],
}
BODY = ["orc_spearmens", "orc_spearmensu", "orc_warriors_new", "korkron"]
BOYZ, BLACK = "unit_sprites/turks_orc_boyz_sprite.spr", "unit_sprites/turks_Black_orcs_sprite.spr"
# entry: (mesh, library model whose sheet it wears, kit sheet?, rows, sprite)
MODELS = {f"tan_militia_{k}_{i}": (f"tan_militia_{k}_{i}", b, True, rows, BOYZ) for k, rows in KIT.items() for i, b in enumerate(BODY)}
MODELS |= {
    "tan_officer": ("tan_officer", "korkron_general", False, [row("none", "MTW2_Mace", [MACE, SHIELD])] + riding(True), BLACK),
    "tan_general": ("tan_general", "orc_shamans", False, [row("none", "MTW2_Non_Shield", [SWORD])] + riding(False), BOYZ),
    "tan_blackrock_0": ("tan_blackrock_0", "blackrock_destroyers", False, [row("none", "Warhammer_Double_Axe_Slow", [MACE])], BLACK),
    "tan_blackrock_1": ("tan_blackrock_1", "blackrock_general", False, [row("none", "Warhammer_Double_Axe_Slow", [MACE])], BLACK),
    "tan_ballista_crew": ("tan_peon", "orc_peons", False, [row("none", "MTW2_Ballista", [SWORD])], BOYZ),
    "tan_catapult_crew": ("tan_peon", "orc_peons", False, [row("none", "MTW2_Catapult", [SWORD])], BOYZ),
}

# type: (block to start from, recruit twin, shown name, short, long, {key: value})
M = lambda k: ", ".join(f"tan_militia_{k}_{i}" for i in range(4))
ORCS = ("\\n\\nThese orcs did not grow up under the Tanarukk banner. They came out of the red wastes of their own broken "
        "world, clan by clan, and the Tanarukk warlords took in every one who could carry a weapon. ")
UNITS = {
    "tan_militia_great_axe": ("Mutate Boyz", "Mutate Boyz", "Tanarukk Militia Great Axes", "Militia with two-handed axes",
        "Clan orcs with long two-handed axes." + ORCS + "The big axes go to those with the longest arms. They carry no "
        "shield and rely on breaking a line before it can shoot or stab at them.",
        {"soldier": "tan_militia_great_axe_0, 86, 0, 1.1, 0.4, 1.6", "armour_ug_models": M("great_axe"),
         "stat_pri_attr": "ap", "stat_pri_armour": "2, 4, 0, leather"}),
    "tan_militia_axe": ("Mutate Boyz", "Mutate Boyz", "Tanarukk Militia Axemen", "Militia with axe and shield",
        "Clan orcs with a heavy one-handed axe and a round shield." + ORCS + "The axemen are the body of every "
        "warband: they hold, they chop, and those who live long enough are given better iron.",
        {"soldier": "tan_militia_axe_0, 86, 0, 1.1, 0.4, 1.6", "armour_ug_models": M("axe"),
         "stat_pri_armour": "2, 6, 6, leather"}),
    "tan_militia_spear": ("Mutate Stabbas", "Mutate Stabbas", "Tanarukk Militia Spearmen", "Militia spearmen with shields",
        "Clan orcs with broad-headed spears and round shields." + ORCS + "The spearmen stand where horsemen are expected.",
        {"soldier": "tan_militia_spear_0, 86, 0, 1.1, 0.4, 1.6", "armour_ug_models": M("spear")}),
    "tan_militia_javelin": ("Mutate Arrer Boyz", "Mutate Arrer Boyz", "Tanarukk Militia Spear Throwers",
        "Militia with throwing spears and hand axes",
        "Clan orcs with a bundle of throwing spears and a hand axe." + ORCS + "An orc's arm sends a spear through a "
        "shield and the man behind it. When the spears are gone they draw their axes and join the rest.",
        {"soldier": "tan_militia_javelin_0, 86, 0, 1.1, 0.4, 1.6", "armour_ug_models": M("javelin"),
         "stat_pri": "9, 2, javelin, 60, 4, thrown, missile_mechanical, piercing, spear, 25, 1", "stat_pri_attr": "thrown",
         "stat_sec": "10, 4, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1"}),
    "tan_blackrock": ("Savage Mutates", "Savage Mutates", "Blackrock Tanarukks", "Professional orcs with an axe in each hand",
        "Blackrock orcs in black plate, an axe in each hand.\\n\\nThe Blackrock clan forged its own armour and fought "
        "its own wars long before it bent the knee to the Tanarukk. Its warriors drill, keep their gear and do not run "
        "ahead of the line, which makes them rare among orcs and expensive to lose.",
        {"class": "heavy", "soldier": "tan_blackrock_0, 62, 0, 1.6, 0.42, 1.8",
         "attributes": "sea_faring, can_withdraw, hide_forest, hardy, power_charge",
         "armour_ug_models": "tan_blackrock_0, tan_blackrock_1", "armour_ug_levels": "0, 1",
         "stat_pri": "14, 6, no, 0, 0, melee, melee_blade, slashing, axe, 25, 1", "stat_pri_attr": "ap",
         "stat_pri_armour": "6, 6, 0, metal", "stat_mental": "9, disciplined, trained"}),
    "tan_ballista": ("Orcs Ballista", "Mordor Ballista", "Tanarukk Ballista", "Peon-crewed bolt thrower",
        "A giant crossbow on a wheeled carriage, hauled and wound by orc peons. Its bolts pierce any armour.",
        {"soldier": "tan_ballista_crew, 24, 4, 0.95", "armour_ug_models": "tan_ballista_crew"}),
    "tan_catapult": ("Orcs Catapult", "Mordor Catapult", "Tanarukk Catapult", "Peon-crewed catapult",
        "A wooden catapult worked by orc peons. It throws stones that can crush a wall or a rank of men.",
        {"soldier": "tan_catapult_crew, 24, 4, 0.95", "armour_ug_models": "tan_catapult_crew"}),
}
ENGINES = ("Mordor Ballista", "Mordor Catapult")        # handed back to the uruks alone
KEEP_OFFICERS = ("ship",)                               # categories without officers
FIGURES = [("boss_black_orcs", "tan_general"), ("orc_mini_boss", "tan_officer")]   # descr_character: general, captain
MIN_RATE = .01                                          # weaker lines are placeholders for scripts
LINE = re.compile(r'^(\s*recruit_pool\s+)"([^"]+)"(\s+\S+\s+(\S+)\s.*?requires\s+factions\s+)(\{[^}]*\})(.*)$')


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, s, enc="latin-1"):
    open(p, "w", encoding=enc, newline="").write(s)


def edu_blocks(s):
    """[text before the first type, block, block ...]; joined they are the file"""
    return re.split(r"(?m)^(?=type[ \t])", s)


def typ(b):
    m = re.match(r"type[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else None


def get(b, key):
    m = re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def put(b, key, value):
    b, n = re.subn(rf"(?m)^{key}[ \t]+[^\r\n]*", lambda m: f"{key:<16} {value}", b, count=1)
    assert n == 1, key
    return b


def new_block(name, b):
    start, _twin, _shown, _short, _long, keys = UNITS[name]
    b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b.replace("\r\n", "\n")).rstrip("\n") + "\n\n"
    b = put(b, "type", name)
    b = put(b, "dictionary", f"{name}      ; tanarukk_orcs/install.py 2026-12-13")
    keys = {"armour_ug_levels": "0, 1, 2, 3", **keys} if "militia" in name else keys
    for k, v in keys.items():
        b = put(b, k, v)
    return put(b, "ownership", "tanarukk")


def one_officer(b):
    """the block with tan_officer as its only officer line, behind the soldier line"""
    b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b)
    return re.sub(r"(?m)^(soldier[ \t][^\n]*\n)", lambda m: m.group(1) + "officer          tan_officer\n", b, count=1)


def edit_edu(s, man):
    B = edu_blocks(s)
    at = {typ(b): i for i, b in enumerate(B)}
    man["officers"], man["owners"] = {}, {}
    for n in ENGINES:
        b = B[at[n]]
        man["owners"][n] = get(b, "ownership")
        B[at[n]] = put(b, "ownership", ", ".join(x for x in re.split(r",\s*", get(b, "ownership")) if x != "tanarukk"))
    new = [one_officer(new_block(n, B[at[UNITS[n][0]]])) for n in UNITS]
    for i, b in enumerate(B):
        if "tanarukk" in re.split(r",\s*", get(b, "ownership")) and get(b, "category") not in KEEP_OFFICERS:
            assert get(b, "soldier"), typ(b)
            man["officers"][typ(b)] = re.findall(r"(?m)^officer[ \t][^\n]*\n", b)
            B[i] = one_officer(b)
    return "".join(B).rstrip("\n") + "\n\n" + "".join(new)


def undo_edu(s, man):
    B = [b for b in edu_blocks(s) if typ(b) not in UNITS]
    for i, b in enumerate(B):
        t = typ(b)
        if t in man["owners"]:
            B[i] = b = put(b, "ownership", man["owners"][t])
        if t in man["officers"]:
            b = re.sub(r"(?m)^officer[ \t][^\n]*\n", "", b)
            B[i] = re.sub(r"(?m)^(soldier[ \t][^\n]*\n)", lambda m: m.group(1) + "".join(man["officers"][t]), b, count=1)
    return "".join(B)


def edit_edb(s, man):
    out, man["recruit"], man["engine_lines"] = [], [], []
    for l in s.split("\n"):
        m = LINE.match(l)
        mine = m and re.search(r"\btanarukk\b", m.group(5))
        if mine and m.group(2) in ENGINES:
            new = l.replace(m.group(5), re.sub(r"\btanarukk,\s*", "", m.group(5)))
            man["engine_lines"].append([new, l])
            out.append(new)
        else:
            out.append(l)
        if mine and float(m.group(4)) >= MIN_RATE:
            for n, u in UNITS.items():
                if u[1] == m.group(2):
                    out.append(f'{m.group(1)}"{n}"{m.group(3)}{{ tanarukk, }}{m.group(6)}')
                    man["recruit"].append(out[-1])
    return "\n".join(out)


def undo_edb(s, man):
    mine = re.compile(r'^\s*recruit_pool\s+"(' + "|".join(UNITS) + r')"')
    back = {a: b for a, b in man["engine_lines"]}
    return "\n".join(back.get(l, l) for l in s.split("\n") if not mine.match(l))


def figures(s, pairs):
    """the battle figures in the two faction blocks of the Tanarukk (named character, captain)"""
    for a, b in pairs:
        s, n = re.subn(rf"(?m)^(faction[ \t]+tanarukk[ \t]*\r?\n(?:(?!faction[ \t])[^\n]*\n)*?battle_model[ \t]+){a}(?=[ \t]*\r?$)", rf"\g<1>{b}", s)
        assert n == 1, (a, b, n)
    return s


def texts():
    out = []
    for n, u in UNITS.items():
        out += [(n, u[2]), (n + "_descr", u[4]), (n + "_descr_short", u[3])]
    return out


def strip_text(t):
    return "".join(l for l in t.splitlines(True) if not (re.match(r"\{(tan_\w+?)(_descr|_descr_short)?\}", l)
                   and re.match(r"\{(\w+?)(_descr|_descr_short)?\}", l).group(1) in UNITS))


def sheets(man):
    """{library model: (colour, normal map) in SS6.3}; copies come from the library (or are there already)"""
    tex = man.get("sheets") or {}
    need = {m[1] for m in MODELS.values()}
    files = {}
    if STAGE.exists():
        from unittransfer import modeldb as wdb
        E = {x.name.lower(): x for x in reversed(wdb.parse_text((WTW / "unit_models/battle_models.modeldb").read_text(encoding=wdb.ENCODING)).entries)}
        for n in need:
            t = E[n].main_textures[0]
            tex[n] = [f"{DIR}/textures/{Path(x).name}" for x in (t.texture, t.normal)]
            files |= {d: WTW / x for d, x in zip(tex[n], (t.texture, t.normal))}
        files |= {f"{DIR}/textures/{p.name}": p for p in STAGE.glob("*.texture")}
        files |= {f"{DIR}/{p.name}": p for p in STAGE.glob("*.mesh")}
    assert need <= set(tex)
    return tex, files


def entries(tex):
    out = []
    for n, (mesh, src, kit, rows, spr) in MODELS.items():
        t = tex[src]
        a = [f"{DIR}/textures/tan_arms.texture", f"{DIR}/textures/tan_arms_n.texture"] if kit else t
        facs = ("tanarukk", "slave", "merc")
        out.append(dict(name=n, flag="1", lods=[(f"{DIR}/{mesh}.mesh", d) for d in (121, 900, 2500, 6400)],
                        tex=[(f, *t, spr) for f in facs], att=[(f, *a, 0) for f in facs], mounts=rows,
                        torch=["16", "-0.090000004", "0", "0", "-0.34999999", "0.80000001", "0.60000002"]))
    return out


def edit_mdb(s, new):
    """battle_models.modeldb without our entries, then with the new ones"""
    count, (c0, c1), E = modeldb.parse(s)
    old = [e for e in E if e["name"] in MODELS]
    for e in sorted(old, key=lambda e: -e["span"][0]):
        a, b = e["span"]
        s = s[:a].rstrip(" \r\n") + " \r\n" + s[b:].lstrip(" \r\n")
    s = s[:c0] + str(count - len(old) + len(new)) + s[c1:]
    if new:
        s = s.rstrip(" \r\n") + " \r\n" + "".join(modeldb.emit(e) for e in new)
    c2, _, E2 = modeldb.parse(s)
    assert c2 == count - len(old) + len(new) and len(E2) == len(E) - len(old) + len(new)
    if new:
        got = {e["name"]: e for e in E2}
        for e in new:
            assert all(got[e["name"]][k] == e[k] for k in ("lods", "tex", "att", "mounts")), e["name"]
    return s


def cards(on=True):
    """small cards: the twin's as a stand-in until unit_cards/build_cards.py renders the real ones; large pictures:
    info/ (the source mod's paintings), the engines share the goblins'"""
    for n, u in UNITS.items():
        twin = {"tan_ballista": "Orcs_Ballista", "tan_catapult": "Orcs_Catapult"}.get(n, u[0].replace(" ", "_"))
        ui = DATA / "ui"
        own = HERE / "info" / f"{n}_info.tga"
        big = own if own.exists() else ui / "unit_info" / "goblins" / f"{twin}_info.tga"
        small = next(p for f in ("tanarukk", "goblins", "mercs") for p in [ui / "units" / f / f"#{twin}.tga"] if p.exists())
        for dst, src in ((ui / "units" / "tanarukk" / f"#{n}.tga", small), (ui / "units" / "mercs" / f"#{n}.tga", small),
                         (ui / "unit_info" / "tanarukk" / f"{n}_info.tga", big), (ui / "unit_info" / "merc" / f"{n}_info.tga", big)):
            if not on:
                dst.unlink(missing_ok=True)
            elif not dst.exists():
                shutil.copy2(src, dst)


def read_all():
    return {EDU: rd(EDU), EDB: rd(EDB), CHAR: rd(CHAR), MDB: rd(MDB), TXT: rd(TXT, "utf-16")}


def undo(F, man):
    F[EDU], F[EDB] = undo_edu(F[EDU], man), undo_edb(F[EDB], man)
    F[CHAR] = figures(F[CHAR], [(b, a) for a, b in FIGURES])
    F[TXT], F[MDB] = strip_text(F[TXT]), edit_mdb(F[MDB], [])


def save(F):
    for p, s in F.items():
        wr(p, s, "utf-16" if p == TXT else "latin-1")
    Path(str(TXT) + ".strings.bin").unlink(missing_ok=True)


def by_tier():
    """our recruit lines brought to the pool rates, faith gates and building levels of their tier (tier_rebalance's rules;
    the spear throwers twin a professional archer)"""
    from tier_rebalance import edb as X, table as T
    rows = {t: r for t, r in T.build_live().items() if t in UNITS}
    keep = {r["unit"] for r in json.loads(Path(X.STORE).read_text())}
    old = rd(EDB)
    new = X.regate(old, rows, keep)
    other = lambda t: [l for l in t.split("\n") if '"tan_' not in l]
    assert other(new) == other(old)
    wr(EDB, new)


def main():
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else None
    F = read_all()
    if old:
        undo(F, old)
    if "--remove" in sys.argv:
        save(F), cards(False), tags.write(False)
        shutil.rmtree(DATA / DIR, ignore_errors=True)
        MANIFEST.unlink()
        return print("removed")
    man = {}
    man["sheets"], files = sheets(dict(old or {}))
    F[EDU], F[EDB] = edit_edu(F[EDU], man), edit_edb(F[EDB], man)
    F[CHAR] = figures(F[CHAR], FIGURES)
    F[MDB] = edit_mdb(F[MDB], entries(man["sheets"]))
    F[TXT] = F[TXT].rstrip("\r\n") + "\r\n" + "".join(f"{{{k}}}{v}\r\n" for k, v in texts())
    print(f"{len(MODELS)} models, {len(UNITS)} units, {len(man['recruit'])} recruit lines, {len(man['engine_lines'])} engine "
          f"lines back to the uruks, {len(files)} files, officers changed on: {', '.join(man['officers'])}")
    if "--apply" not in sys.argv:
        new = edu_blocks(F[EDU])[-len(UNITS):]
        return print("".join(new), "\ndry run, nothing written")
    BACKUP.mkdir(exist_ok=True)
    for p in F:
        if not (BACKUP / p.name).exists():
            shutil.copy2(p, BACKUP / p.name)
    for d, s in files.items():
        (DATA / d).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, DATA / d)
    for n, m in MODELS.items():
        assert (DATA / DIR / f"{m[0]}.mesh").exists(), n
    save(F), cards(), tags.write()
    MANIFEST.write_text(json.dumps(man, indent=1))
    by_tier()
    print("applied; next: tag_visual, stat_generator --write --force, generators, cards, sounds")


if __name__ == "__main__":
    main()
