"""Pike wall + sword for the Commonwealth's pikemen (user 2026-12-23: "if my pikemen have long pikes, give them the pike
wall ability and the animation to go with it. Also give them a secondary sword for close range").

    python pike_walls.py [--preview DIR]     builds the models into data/<OUT>, changes no game file
    python pike_walls.py --apply             + modeldb entries, the unit blocks, the stat generator's numbers for these units
    python pike_walls.py --remove            puts back exactly those

WALL units had only a shield wall: they get the phalanx formation, start_phalanxing and long_pike, like the Heavy Pikes.
Every unit in WALL + HAVE_WALL gets a sword. Not touched: Milanese (a glaive), Serbian (2.7 m spear and shield) and Aragonese
Pikes (3.2 m spear): no long pikes, and their skeletons have no pike-wall animations.
A mesh keeps its number of groups: the sword goes into a spare pike variant, else a group freed by joining two that every
man wears, else one variant of the category with the most.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import numpy as np
from dec03 import graft as G
from dec03.common import SD, EDU, MODDB, rd, edu_block, set_line
import build_gunmen as bg
import guns_mesh
from modeldb import parse, emit
from stat_generator import __main__ as SG, baseline as BL, mercs as MC, prices, tables, write as W
from tier_rebalance import edu as TE

OUT = "unit_models/_Units/ss63_pike_swords"
PREP = OUT + "/_prep"
STATE = os.path.join(HERE, "pike_walls.json")
BACKUP = os.path.join(SD, "_backup_pike_walls_2026-12-23")
WALL = [n + " Pikes" for n in (
    "Almohadi", "English", "Bulgarian", "Byzantine", "Cilician", "French", "Georgian", "Imperial", "Hungarian", "Kievan",
    "Kipchak", "Lithuanian", "Norse", "Pskovian", "Scottish", "Sicilian", "Toulousian", "Venetian", "Vladimir",
    "Volga Bulgar", "Polish", "Austrian", "Romanian", "Croatian", "Genoese", "Florentine")] + ["Ostland spearman",
    "Byzantine Light Spears", "Venetian Light Spears"]                   # light spearmen by name, with pikes of 4 to 6 m
HAVE_WALL = ["First Legion", "European Pikemen", "Noble Pikemen", "Dunedain Heavy Infantry A", "Toulousian Heavy Spears",
             "me_galadhrim_pikes", "me_iron_pikemen", "me_gabilgathol_pikemen", "me_lindon_longspears",
             "tw_cascadian_legion_phalanx", "tw_republican_guard_pikemen", "Austrian Heavy Pikes", "Florentine Heavy Pikes",
             "French Line Pikemen", "Toulousian Line Pikemen"]
UNITS = WALL + HAVE_WALL
FORMATION = "1.2, 1.2, 1.2, 1.2, 8, square, phalanx"
SEC = "10, 3, no, 0, 0, melee, melee_blade, piercing, sword, 0, 1"        # the numbers are the stat generator's
# model -> (donor model, donor group): the sword half of the protectorate pikemen already carry, else the people's own
SWORD = ("d3_pos_swords1_pike", "secondary_1")
GONDOR, DWARF = ("me_gondor_archers", "sword_01"), ("dwarven_wanderers", "sword primary_27")
SWORDS = {"gondor_pikemen": GONDOR, "gondor_pikemen_ug1": GONDOR, "gondor_pikemen_ug2": GONDOR,
          "dol_amroth_pikemen": GONDOR, "dol_amroth_pikemen_ug1": GONDOR,
          "me_galadhrim_pikes": ("lorien_archer", 0),
          "me_lindon_longspears": ("me_lindar_bowmen", "sword_01"), "me_lindon_longspears_upg": ("me_lindar_bowmen", "sword_01"),
          "me_nothrim_longspears": ("me_lindar_bowmen", "sword_01"),
          "khazad_elite": DWARF, "me_dwarven_pikemen_ug2": DWARF, "me_nogrod_elite_pikemen": DWARF,
          "me_nogrod_elite_pikemen_upg": DWARF,
          "tw_elite_falanx": ("tw_elite_archers", "Sword01"),
          "tw_dismounted_daggerfall_pikemen": ("tw_dismounted_daggerfall_bowmen", "sword primary_29")}
OWN_SHEATH = {"prot_andalusian_infantr2_moors_pike", "prot_brabansones_toul", "prot_brabansones_ug1_toul",
              "rg_tsar_landsknecht_pikemen_austria", "rg_tsar_provisionati_pikemen_venice"}     # under other group names
DAGGER = {"rg_tsar_provisionati_pikemen_venice"}         # its sidearm is a dagger: a sword in its place
PIKE_MOUNT = {"type": "None", "pskel": "MTW2_Pike", "sskel": "MTW2_Non_Shield", "pri": ["MTW2_Pike_primary"], "sec": ["MTW2_Sword_Primary"]}
NOT_WORN = re.compile("primary|secondary|active|shield|weapon|sword|axe|lance|flag", re.I)
real = lambda g: len(g.tris) > 2


def entries(text=None):
    out = {}
    for e in parse(text or rd(MODDB))[2]:
        out.setdefault(e["name"].lower(), e)              # the game uses the first of two
    return out


def unit_models(edu):
    """the models the units of UNITS show, in lower case (their `soldiers` blocks too)"""
    out = {}
    for u in UNITS:
        s, e = edu_block(edu, u)
        b = edu[s:e]
        ug = re.search(r"(?m)^armour_ug_models[ \t]+([^;\r\n]*)", b)
        if ug:
            names = ug[1].split(",") + [re.search(r"(?m)^soldier[ \t]+([^,\r\n]*)", b)[1]]
        else:
            names = [n for blk in re.findall(r"(?:default|armour \d+)\s*\{([^{}]*)\}", b) for n in blk.split()]
        for n in names:
            out.setdefault(n.strip().lower(), u)
    return out


def load(rel):
    """a mesh the mod has loose, else the base game's out of its packs"""
    p = G._p(rel)
    if not os.path.exists(p):
        G._tex.__globals__["sys"].path.insert(0, os.path.join(G.GAME, "mods", "Medieval2-GUI-Toolkit"))
        from pathlib import Path
        from unittransfer import gamepack
        data = gamepack.read_bytes(rel.replace("\\", "/"), Path(G.GAME))
        assert data, rel + ": not loose and not in the packs"
        p = os.path.join(G._p(PREP), os.path.basename(rel))
        with open(p, "wb") as f:
            f.write(data)
    return guns_mesh.Mesh(p)


def bones(m):
    return [n.lower() for n in bg.bone_names(m)]


def hand(m):
    """centre of the right hand, without what it holds"""
    B, r = m.bone_idx(), bones(m).index("bone_rhand")
    v = sorted({i for g in m.groups if not NOT_WORN.search(g.cat) for t in g.tris for i in t if B[i, 2] == r})
    assert v, "no right hand"
    return m.positions()[v].mean(0)


def free_group(m, name):
    """a group for the sword; says what it was"""
    pikes = [g for g in m.groups if g.cat == "primaryactive0" and real(g)]
    assert pikes, name
    if name in DAGGER:
        return next(g for g in m.groups if g.cat == "secondaryactive0"), "the dagger"
    if len(pikes) > 1:
        return min(reversed(pikes), key=lambda g: len(g.tris)), "1 of %d pikes" % len(pikes)
    cats = {}
    for g in m.groups:
        if real(g) and not NOT_WORN.search(g.cat):
            cats.setdefault(g.cat, []).append(g)
    worn = sorted((v[0] for v in cats.values() if len(v) == 1), key=lambda g: len(g.tris))
    if len(worn) > 1:
        a, b = worn[:2]
        b.tris = b.tris + a.tris
        a.tris = [a.tris[0][:1] * 3] * 3
        return a, f"{a.cat} joined to {b.cat}"
    cat, v = max(cats.items(), key=lambda kv: len(kv[1]))
    return v[-1], f"1 of {len(v)} {cat}"


def prepare_target(e, name):
    m = load(e["lods"][0][0])
    for g in m.groups:
        if g.cat == "primary" and real(g):               # Gondor's: a category that is drawn whatever weapon is out
            g.cat = "primaryactive0"
    pikes = [g for g in m.groups if g.cat == "primaryactive0" and real(g)]
    for f in [g for g in m.groups if g.cat == "pikeflag" and real(g)]:       # the pennant goes with the pike
        for g in pikes:
            g.tris = g.tris + f.tris
        f.tris = [f.tris[0][:1] * 3]
    host, what = free_group(m, name)
    host.cat = "swordslot"
    return m, what


def prepare_donor(E, donor, group, target, sheath):
    """the donor's sword alone (hand-held pieces, and the scabbard if wanted), bone numbers as in the target's list"""
    m = load(E[donor]["lods"][0][0])
    pick = [g for g in m.groups if g.cat in ("primaryactive0", "secondaryactive0") and real(g)]
    g = pick[group] if isinstance(group, int) else next(g for g in pick if g.name == group)
    S, T, B = bones(m), bones(target), m.bone_idx().copy()
    keep = {"bone_rhand", "bone_weapon01"} | ({"bone_pelvis"} if sheath else set())
    g.tris = [t for t in g.tris if all(S[B[i, 2]] in keep for i in t)]
    assert len(g.tris) > 20, (donor, len(g.tris))
    for o in m.groups:
        o.cat = "swordsrc" if o is g else "x"
    to = np.array([T.index(n) if n in T else T.index("bone_rhand") if n == "bone_weapon01" else 0 for n in S] + [0] * 256, "u1")
    for i in {i for t in g.tris for i in t}:
        B[i] = to[B[i]]
    a = m.arr_offs[3] + 4
    m.rest = m.rest[:a] + B.tobytes() + m.rest[a + B.size:]
    return m


def build(edu, E):
    os.makedirs(G._p(PREP), exist_ok=True)
    G.OUT = OUT
    made = {}
    try:
        for name, unit in unit_models(edu).items():
            e = E[name]
            src = load(e["lods"][0][0])
            mount = e["mounts"][0]
            assert len(e["mounts"]) == 1, name
            new = dict(mount, sskel=mount["sskel"] or "MTW2_Non_Shield", sec=mount["sec"] or ["MTW2_Sword_Primary"])
            if mount["pskel"] == "MTW2_Swordsman":        # Lindon's last armour level: a pike held like a sword
                new = PIKE_MOUNT
            if new["sskel"] == "MTW2_Swordsman" and not any(re.search("shield", g.cat + g.name, re.I) and real(g) for g in src.groups):
                new = dict(new, sskel="MTW2_Non_Shield", pri=new["pri"][:1], sec=new["sec"][:1])      # no shield to hold up
            if any(g.cat.startswith("secondaryactive") and real(g) for g in src.groups) and name not in DAGGER:
                if new != mount:
                    made[name] = dict(e, mounts=[new])
                print(f"{name:52} has its sword" + ("" if new == mount else ", mount changed"))
                continue
            donor, group = SWORDS.get(name, SWORD)
            tm, what = prepare_target(e, name)
            own = name in OWN_SHEATH or any(re.search("sword|weapon|scab", g.cat + g.name, re.I) and real(g) and g.cat != "swordslot" for g in tm.groups)
            dm = prepare_donor(E, donor, group, tm, sheath=not own)
            trel, drel = f"{PREP}/{name}_t.mesh", f"{PREP}/{name}_d.mesh"
            tm.save(G._p(trel)), dm.save(G._p(drel))
            shift = hand(tm) - hand(load(E[donor]["lods"][0][0]))
            assert abs(shift).max() < 0.08, (name, shift)
            pair = {"t": dict(e, lods=[(trel, 0)]), "d": dict(E[donor], lods=[(drel, 0)])}
            ne = G.graft("t", "d", [("swordslot", "swordsrc", "secondaryactive0")], name, mount=[new], delta=shift, E=pair)
            made[name] = dict(ne, name=e["name"], lods=[(ne["lods"][0][0], max(d for _, d in e["lods"]))])
            print(f"{name:52} sword of {donor}, in {what}, {'own sheath' if own else 'with sheath'}, shift {shift.round(3)}, {len(tm.groups)} groups")
    finally:
        shutil.rmtree(G._p(PREP), ignore_errors=True)
    return made


def edit_modeldb(text, new):
    found = [e for e in parse(text)[2]]
    first = {}
    for e in found:
        first.setdefault(e["name"].lower(), e)
    for name in sorted(new, key=lambda n: -first[n]["span"][0]):
        a, b = first[name]["span"]
        tail = len(text[a:b]) - len(text[a:b].rstrip())
        text = text[:a] + emit(new[name]).rstrip() + text[b - tail:b] + text[b:]
    return text


KEYS = ("attributes", "formation", "stat_pri_attr", "stat_sec", "stat_sec_attr")


def lines(block):
    return {k: re.search(r"(?m)^" + k + r"[ \t]+([^\r\n]*)", block)[1] for k in KEYS}


def edit_units(edu, values=None):
    """the unit blocks with pike wall and sidearm; `values` {unit: lines} puts those lines back instead"""
    for u in UNITS:
        s, e = edu_block(edu, u)
        b, now = edu[s:e], lines(edu[s:e])
        want = dict(values[u]) if values else dict(now)
        if not values:
            if u in WALL:
                at = [x.strip() for x in now["attributes"].split(",")]
                if "pike" not in at:
                    at.append("pike")
                if "start_phalanxing" not in at:
                    at.insert(at.index("pike") + 1, "start_phalanxing")
                pa = [x.strip() for x in now["stat_pri_attr"].split(",") if x.strip() not in ("light_spear", "spear", "long_pike")]
                want.update(attributes=", ".join(at), formation=FORMATION, stat_pri_attr=", ".join(["spear", "long_pike"] + pa))
            assert "phalanx" in want["formation"] and "long_pike" in want["stat_pri_attr"], u
            if now["stat_sec"].split(",")[5].strip() == "no":
                want.update(stat_sec=SEC, stat_sec_attr="no")
        for k in KEYS:
            if want[k] != now[k]:
                b = set_line(b, k, want[k])
        edu = edu[:s] + b + edu[e:]
    return edu


def generator():
    """the stat generator's numbers and prices, for these units alone (a full --write would undo hand-edited ones)"""
    data, mdata, base, written = W._read(W.EDU_PATH), W._read(W.MERC_PATH), BL.load(W.BASELINE), W._load_written()
    tb = tables.load()
    rule = prices.fit(TE.read(SG.VANILLA), tb)
    now = TE.read_fields(data)
    ch, mch, _ = W.changes(SG.build(data, base, rule, tb)[0], base, rule, now)
    ch = {u: ch[u] for u in UNITS if u in ch}
    mch = {k: v for k, v in mch.items() if base["mercs"][k][0] in ch and k in MC.read_costs(mdata)}
    missing = [u for u in UNITS if u not in ch]
    if missing:
        print("the generator has no numbers for:", missing)
    for u, f in ch.items():
        d = {k: (now[u].get(k), v) for k, v in f.items() if now[u].get(k) != v}
        print(f"  {u:30}", ", ".join(f"{k} {a} -> {b}" for k, (a, b) in d.items()))
    W._replace(W.EDU_PATH, TE.write_fields(data, ch))
    W._replace(W.MERC_PATH, MC.write_costs(mdata, mch))
    if written:
        written["edu"].update(ch), written["mercs"].update(mch)
        W._save_json(W.WRITTEN, written)


def baseline_slot(sec):
    """the generator asks the baseline whether a unit has a sidearm; `sec` {unit: [attack, charge, raw line]}"""
    base = BL.load(W.BASELINE)
    for u, (atk, chg, raw) in sec.items():
        base["edu"][u].update(sec_atk=atk, sec_chg=chg)
        base["raw"][u]["stat_sec"] = raw
    BL.save(base, W.BASELINE)


def put(path, text):
    with open(path + ".tmp", "w", encoding="latin-1", newline="") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def apply(edu, mdb, made):
    base, fields = BL.load(W.BASELINE), TE.read_fields(W._read(W.EDU_PATH))
    new_edu, new_mdb = edit_units(edu), edit_modeldb(mdb, made)
    assert len(parse(new_mdb)[2]) == len(parse(mdb)[2])
    state = {k: {} for k in ("models", "lines", "fields", "mercs", "written", "baseline")}
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            state = json.load(f)
    else:
        os.makedirs(BACKUP, exist_ok=True)
        for p in (EDU, MODDB, W.BASELINE, W.WRITTEN, W.MERC_PATH):
            shutil.copy2(p, BACKUP)
    E, fresh = entries(mdb), [u for u in UNITS if u not in state["lines"]]      # what an earlier run changed keeps its originals
    for n in made:
        state["models"].setdefault(n, {k: v for k, v in E[n].items() if k != "span"})
    wrote = (W._load_written() or {"edu": {}})["edu"]
    for u in fresh:
        state["lines"][u], state["fields"][u] = lines(edu[slice(*edu_block(edu, u))]), fields[u]
        state["written"][u] = wrote.get(u)
        state["baseline"][u] = [base["edu"][u]["sec_atk"], base["edu"][u]["sec_chg"], base["raw"][u]["stat_sec"]]
    state["mercs"].update({k: v[1] for k, v in MC.read_costs(W._read(W.MERC_PATH)).items()
                           if k in base["mercs"] and base["mercs"][k][0] in fresh})
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(STATE + ".tmp", STATE)
    put(EDU, new_edu), put(MODDB, new_mdb)
    baseline_slot({u: [10, 3, "stat_sec         " + SEC] for u in UNITS if base["edu"][u]["sec_atk"] == 0})
    generator()


def remove():
    with open(STATE, encoding="utf-8") as f:
        st = json.load(f)
    put(MODDB, edit_modeldb(rd(MODDB), st["models"]))
    put(EDU, edit_units(rd(EDU), st["lines"]))
    written = W._load_written()
    owned = {u: {k: st["fields"][u][k] for k in f if not k.startswith("sec_")}       # stat_sec came back with the lines
             for u, f in written["edu"].items() if u in st["fields"]}
    W._replace(W.EDU_PATH, TE.write_fields(W._read(W.EDU_PATH), owned))
    W._replace(W.MERC_PATH, MC.write_costs(W._read(W.MERC_PATH), st["mercs"]))
    baseline_slot(st["baseline"])
    for u, f in st["written"].items():
        if f:
            written["edu"][u] = f
        else:
            written["edu"].pop(u, None)
    written["mercs"].update(st["mercs"])
    W._save_json(W.WRITTEN, written)
    os.remove(STATE)
    print("put back", len(st["models"]), "models,", len(st["lines"]), "units")


def main(argv):
    if argv and "M2EX.exe" in subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout:
        sys.exit("stopped: the game is running, close it first")
    if argv == ["--remove"]:
        return remove()
    edu, mdb = rd(EDU), rd(MODDB)
    E = entries(mdb)
    if os.path.exists(STATE):                            # a second run builds from the originals, not from its own models
        with open(STATE, encoding="utf-8") as f:
            E.update(json.load(f)["models"])
    made = build(edu, E)
    edit_units(edu)                                       # its checks, also in a dry run
    if argv[:1] == ["--preview"]:
        os.makedirs(argv[1], exist_ok=True)
        for n, e in made.items():
            for which in ("primary", "secondary"):
                G.preview(e, os.path.join(argv[1], f"{n}_{which}.png"), which)
    elif argv == ["--apply"]:
        apply(edu, mdb, made)
    print(len(made), "models,", len(UNITS), "units")


if __name__ == "__main__":
    main(sys.argv[1:])
