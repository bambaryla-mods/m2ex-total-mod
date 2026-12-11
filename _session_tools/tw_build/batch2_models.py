"""TESTWUP batch 2 (user 2026-12-03): models, skeletons and the Akhulahan mount for the batch-2 units
(forest trolls/daedroths, Duergar Factotum/Imperfect/Aurorans/Akhulahan/Maormer, Hell Dremora, undead Worm Cult,
Elven Refugees (Aldmeri x4 colours), Orc Refugees (Orsinium), Pospolite top models (High Rock 'ever' look)).
usage: python batch2_models.py [--dry] | --remove
backup: data/_backup_tw_batch2_2026-12-03 (modeldb, descr_mount), anim backup data/_backup_tw_batch2_anim_2026-12-03.
--remove drops our modeldb entries and descr_mount block and reverts the skeleton merge (files stay: unused is harmless).
Model names: tw_<something>; the Aldmeri colours: black = aldmeri_X/altmer, red = aldmeri_X/byzantium,
blue = aldmeri_X1/altmer, green = aldmeri_X1/byzantium (user's mapping)."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tw_common as tc
mi = tc.mi
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
from m2mesh import Mesh

SD = tc.SD
BACKUP = os.path.join(SD, "_backup_tw_batch2_2026-12-03")
ANIM_BACKUP = os.path.join(SD, "_backup_tw_batch2_anim_2026-12-03")
MANIFEST = os.path.join(HERE, "batch2_models.json")
MOUNTS = os.path.join(SD, "descr_mount.txt")
SKELETONS = ["General_orc_scale1.6_Double_Axey", "Warhammer_krox_2H_axe", "Warhammer_Halberd_Primary_1",
             "Warhammer_Daemon_Prince"]
CW = ["commonwealth", "slave", "merc"]
DUE = ["duergar", "slave", "merc"]
COLOURS = {"black": ("", "altmer"), "red": ("", "byzantium"), "blue": ("1", "altmer"), "green": ("1", "byzantium")}

# (TESTWUP model, texture slot, new name, factions that get texture rows)
MODELS = [
    ("armoured_troll", "slave", "tw_armoured_troll", ["forest", "slave", "merc"]),
    ("daedroth", "slave", "tw_daedroth", ["forest", "slave", "merc"]),
    ("factotum_swords", "slave", "tw_factotum_swords", DUE),
    ("factotum_crossbows", "slave", "tw_factotum_crossbows", DUE),
    ("factotum_mage", "slave", "tw_factotum_mage", DUE),
    ("imperfect", "slave", "tw_imperfect", DUE),
    ("aurorians", "slave", "tw_aurorians", DUE),
    ("hero_crew", "slave", "tw_hero_crew", DUE),
    ("akhulahan", "slave", "tw_akhulahan", DUE),
    ("maormer_maa", "merc", "tw_maormer_maa", DUE),
    ("maormeri_archers", "merc", "tw_maormer_archers", DUE),
    ("maormeri_spears", "merc", "tw_maormer_spears", DUE),
    ("dremora_kinriv", "slave", "tw_dremora_kinriv", ["hell", "slave", "merc"]),
    ("daedric_general", "slave", "tw_daedric_general", ["hell", "slave", "merc"]),
    ("worm_cult", "slave", "tw_worm_cult", ["undead", "slave", "merc"]),
    ("orsinium_warriors", "slave", "tw_orsinium_warriors", CW),
    ("orsinium_heavy_warriors", "slave", "tw_orsinium_heavy_warriors", CW),
    ("orsinium_halberds", "slave", "tw_orsinium_halberds", CW),
    ("orsinium_bodyguard", "slave", "tw_orsinium_bodyguard", CW),
    ("dismounted_high_rock_knights", "ever", "tw_hr_swords_ever", CW),
    ("dismounted_high_rock_spearmen", "ever", "tw_hr_twohand_ever", CW),
    ("dismounted_high_rock_halberds", "ever", "tw_hr_halberds_ever", CW),
    ("high_rock_archers", "ever", "tw_hr_archers_ever", CW),
    ("high_rock_knights", "ever", "tw_hr_lancers_ever", CW),
]
for _u in ("swordsmen", "halberds", "archers", "cavalry"):
    for _c, (_suf, _slot) in COLOURS.items():
        MODELS.append((f"aldmeri_{_u}{_suf}", _slot, f"tw_aldmeri_{_u}_{_c}", CW))
# captains: black + green have their own captain sheets; red + blue wear the units' sheets on the captain mesh
CAPTAIN_SLOTS = {"black": "altmer", "green": "byzantium", "red": "byzantium", "blue": "altmer"}
CAPTAIN_BODY = {"red": "unit_models/_Units/aldmer/textures/aw_tx.texture",
                "blue": "unit_models/_Units/aldmer/textures/az_tx.texture"}
for _c, _slot in CAPTAIN_SLOTS.items():
    MODELS.append(("aldmeri_captain", _slot, f"tw_aldmeri_captain_{_c}", CW))
INVISIBLE = ("tw_hero_crew", "tw_invisible_crew")       # the Akhulahan's crew: every group one degenerate triangle


def mount_block():
    b = tc.tw_mount_block("Akhulahan")
    b = re.sub(r"(?m)^type(\s+)Akhulahan", r"type\1tw_akhulahan", b)
    b = re.sub(r"(?m)^model(\s+)akhulahan", r"model\1tw_akhulahan", b)
    return b.rstrip("\r\n")


def plan():
    import importlib.util as ilu
    spec = ilu.spec_from_file_location("tw_install", os.path.join(HERE, "install.py"))
    tw_install = ilu.module_from_spec(spec); spec.loader.exec_module(tw_install)
    respell_all = tw_install.respell_all
    files, warnings, entries = {}, [], []
    sk = tc.ss_skeletons() | set(SKELETONS)
    exact, case = sk, {s.lower(): s for s in sk}
    mi._skeletons = lambda: {s.lower() for s in sk}         # the merged skeletons count as present
    for src, slot, name, facs in MODELS:
        e = mi.import_model(tc.TW_MOD, src, slot, name, facs, tc.DEST, files, warnings)
        respell_all(e, exact, case)
        if name.startswith("tw_aldmeri_captain_") and name.rsplit("_", 1)[1] in CAPTAIN_BODY:
            body = CAPTAIN_BODY[name.rsplit("_", 1)[1]]
            new = mi._remap(tc.TW_MOD, body, tc.DEST, files, warnings)
            nm = mi._remap(tc.TW_MOD, body.replace("_tx.", "_nm."), tc.DEST, files, warnings)
            e["tex"] = [(r[0], new, nm, r[3]) for r in e["tex"]]
        entries.append(e)
    # invisible crew: the hero_crew entry pointing at collapsed meshes
    base = next(e for e in entries if e["name"] == INVISIBLE[0])
    inv = json.loads(json.dumps(base))
    inv["name"] = INVISIBLE[1]
    inv["lods"] = [(p.replace(".mesh", "_invisible.mesh"), d) for p, d in base["lods"]]
    # it rides an elephant-class mount (tw_akhulahan): an elephant row like SS6.3's own elephant crews (review)
    if not any(m["type"] == "elephant" for m in inv["mounts"]):
        inv["mounts"].append(dict(type="elephant", pskel="MTW2_Elephant_Crew", sskel="",
                                  pri=["MTW2_Sword_Primary"], sec=[]))
    entries.append(inv)
    return {"entries": entries, "files": files, "warnings": warnings}


def build_invisible(entries):
    inv = next(e for e in entries if e["name"] == INVISIBLE[1])
    # hero_crew's own mesh does not parse with m2mesh: the geometry is collapsed anyway, so any human crew mesh does
    src = os.path.join(SD, "unit_models/_Units/crpfr_burgher/_Units/LN_Lmail_Hmail/ne_basilisk_crew_ug1_lod0.mesh")
    for p, _d in inv["lods"]:
        m = Mesh(src)
        assert m.tobytes() == open(src, "rb").read(), src
        for g in m.groups:
            v = g.tris[0][0]
            g.tris = [(v, v, v)]
        m.save(os.path.join(SD, p))


def anims(dry):
    sys.path.insert(0, os.path.join(HERE, "..", "me_build"))
    import anim_merge_dac as am
    am.DA = os.path.join(tc.TD, "animations")
    am.BACKUP = ANIM_BACKUP
    have = {s.lower() for s in tc.ss_skeletons()}
    names = [n for n in SKELETONS if n.lower() not in have]
    mp = am.merge_plan(names) if names else {"skeletons": [], "clips": [], "missing_clips": []}
    print(f"anim merge: {mp['skeletons']} +{len(mp['clips'])} clips, missing {len(mp['missing_clips'])}")
    if names and not dry:
        am.apply(names)
    return am


def apply(dry):
    from modeldb import parse
    X = plan()
    for w in X["warnings"]:
        print("warn:", w)
    have = {e["name"].lower() for e in parse(tc.rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]}
    entries = [e for e in X["entries"] if e["name"].lower() not in have]
    import dac_import as di
    bad = di.dds_problems(X["files"])
    mounts = tc.rd(MOUNTS)
    has_mount = re.search(r"(?m)^type\s+tw_akhulahan\s*$", mounts) is not None
    print(f"new models {len(entries)}/{len(X['entries'])}, files {len(X['files'])}, bad textures {bad}, "
          f"mount present {has_mount}", "(dry)" if dry else "")
    anims(True)
    if dry:
        return
    if bad:
        raise SystemExit("refusing: bad textures")
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "descr_mount.txt")):
        shutil.copy2(MOUNTS, os.path.join(BACKUP, "descr_mount.txt"))
    anims(False)
    if entries:
        mi.install(entries, X["files"], BACKUP, False)
    inv = next(e for e in X["entries"] if e["name"] == INVISIBLE[1])
    if not all(os.path.exists(os.path.join(SD, p)) for p, _d in inv["lods"]):
        build_invisible(X["entries"])
    if not has_mount:
        nl = "\r\n" if "\r\n" in mounts else "\n"
        mounts = mounts.rstrip("\r\n") + nl + nl + mount_block().replace("\r\n", "\n").replace("\n", nl) + nl
        open(MOUNTS, "w", encoding="latin-1", newline="").write(mounts)
    # every model of the plan (review 2026-12-03: a first apply that died before this line left a re-run listing
    # only the entries it installed itself = none, and --remove then dropped nothing from the modeldb)
    old = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"models": []}
    json.dump({"models": sorted(set(old["models"]) | {e["name"] for e in X["entries"]}), "mount": "tw_akhulahan"},
              open(MANIFEST, "w"), indent=1)
    print("applied")


def remove():
    from modeldb import parse
    M = json.load(open(MANIFEST))
    mp = os.path.join(SD, "unit_models", "battle_models.modeldb")
    st = tc.rd(mp)
    count, (c0, c1), E = parse(st)
    drop = [e for e in E if e["name"].lower() in {n.lower() for n in M["models"]}]
    for e in sorted(drop, key=lambda e: -e["span"][0]):          # cut from the end so earlier spans stay valid
        s, t = e["span"]
        st = st[:s].rstrip(" \r\n") + " \r\n" + st[t:].lstrip(" \r\n")
    st = st[:c0] + str(count - len(drop)) + st[c1:]
    c2, _, E2 = parse(st)
    assert c2 == count - len(drop) and len(E2) + 1 == c2, (c2, len(E2))
    print("modeldb: dropped", len(drop))
    open(mp, "w", encoding="latin-1", newline="").write(st)
    mounts = tc.rd(MOUNTS)
    mounts = re.sub(r"\r?\n\r?\ntype\s+tw_akhulahan\b.*?(?=\r?\n\r?\ntype\s|\Z)", "", mounts, flags=re.S)
    open(MOUNTS, "w", encoding="latin-1", newline="").write(mounts)
    am = anims(True)
    if os.path.exists(os.path.join(ANIM_BACKUP, "state.json")):
        am.revert()
    os.remove(MANIFEST)
    print("removed")


if __name__ == "__main__":
    remove() if "--remove" in sys.argv else apply("--dry" in sys.argv)
