"""Sidearms for the seven knightly-order shooters that had none (user 2026-12-14: "i noticed templar raquebusiers have 0 melee").

    python order_sidearms.py             dry run: builds into _stage_order_sidearms, writes no game file
    python order_sidearms.py --apply     the models, their modeldb weapon rows, the units' stat_sec, the generator's baseline
    python order_sidearms.py --remove    puts back exactly those

build_gunmen puts a sidearm into the body's shield groups but only knows groups called "shield..."; these bodies call them
Hild, Shild and kite, so orders_build built them with the gun alone and zeroed stat_sec. orders_build itself can't run any
more (its source mod MEDM_1185 left UnitLibrary): this works from the bodies installed in the mod.
Afterwards: python -m stat_generator --write (it sets the attack, charge, skill and prices). The generator asks baseline.json
whether a unit has a sidearm, hence the baseline edit.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
from orders_build.common import EDU, SD, MODDB, rd, wr  # noqa: E402
from orders_build import shields  # noqa: E402
from orders_build.convert import RECIPES  # noqa: E402
import build_gunmen as bg  # noqa: E402
import guns_mesh  # noqa: E402
from modeldb import emit, parse  # noqa: E402

BASELINE = os.path.join(HERE, "stat_generator", "baseline.json")
BACKUP = os.path.join(SD, "_backup_order_sidearms_2026-12-14")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")
STAGE = os.path.join(HERE, "_stage_order_sidearms")
HILD, SHILD, KITE = ({"cats": {c: "shield"}} for c in ("Hild", "Shild", "kite"))
SANTIAGO = "prot_dismounted_knights_of_santiago%s_spain"
MODELS = {       # model -> (body, gun, build_gunmen options)
    "oc_templar_bow": ("om_templar_sword_0", "side_bow", HILD),         # had its maces, but also the bow's hatchet on the hip
    "oc_templar_gun": ("om_templar_sword_0", "musket", HILD),
    "oc_templar_xbow": ("om_templar_dism_0", "side_xbow", KITE),
    "oc_santiago_bow": ("oc_santiago_sword", "side_bow", HILD),
    "oc_santiago_gun": ("oc_santiago_sword", "musket", HILD),
    "oc_santiago_xbow": (SANTIAGO % "", "side_xbow", SHILD),
    "oc_santiago_xbow_1": (SANTIAGO % "_ug1", "side_xbow", SHILD),
    "oc_santiago_xbow_2": (SANTIAGO % "_ug2", "side_xbow", SHILD),
    "oc_oathkeepers_bow": ("os_oathkeepers_xbow_0", "side_bow", {}),        # no shield group: the crossbowman has a sword
    "oc_oathkeepers_gun": ("os_oathkeepers_xbow_0", "musket", {}),
}
# the scabbard of these bodies is part of the sword: it goes into a group every man always draws. The sergeants of Santiago
# wear a sheathed sword anyway, so theirs is dropped
SCABBARD = dict.fromkeys(("oc_santiago_xbow", "oc_santiago_xbow_1", "oc_santiago_xbow_2",
                          "oc_montesa_bow", "oc_montesa_gun", "oc_montesa_xbow"), "hands_02")
# the other orders' shooters had sidearms, but the same pieces on the hip (user 2026-12-14): only those go, the installed
# mesh is edited. A re-run of wtw_orders/install.py builds Montesa's three anew: run this again after it
HIP = ["oc_dawnguard_bow", "oc_dawnguard_gun", "oc_hunters_gun",
       "oc_montesa_bow", "oc_montesa_gun", "oc_montesa_xbow"]
# these drew their body's own glaive or spear as if it were a sword: the sword of the order's swordsmen / dismounted knights
SWORDS = {"oc_hospitaller_bow": "oc_hospitaller_sword", "oc_hospitaller_gun": "oc_hospitaller_sword",
          "oc_hospitaller_xbow": "oc_hospitaller_dism"}
GUNS = {"side_bow": ("luchniki", "luk_01", "bow"), "side_xbow": ("tw_oath_xbow", "gun_1", "xbow")}   # model, group, mount of


def hip_pieces(m, name):
    """hip-bound triangles out of the weapon groups, which are drawn only while that weapon is out: the gun's or bow's own
    hilt or hatchet goes, the first sidearm's scabbard moves into SCABBARD's group. A mesh without any stays as it is"""
    bones, scabbards = m.bone_idx(), []
    for g in (g for g in m.groups if g.cat in ("primaryactive0", "secondaryactive0")):
        hip = [all(bones[i, 2] == 0 for i in t) for t in g.tris]
        if g.cat == "secondaryactive0":
            scabbards.append([t for t, h in zip(g.tris, hip) if h])
        if any(hip):
            g.tris = [t for t, h in zip(g.tris, hip) if not h]
    if name in SCABBARD and scabbards[0]:
        into = [g for g in m.groups if g.name == SCABBARD[name]]
        assert len(into) == 1, (name, SCABBARD[name])
        into[0].tris = into[0].tris + scabbards[0]


def build(out):
    """the nine models into `out`; returns build_gunmen's manifests"""
    E = bg.load_db(SD)
    for key, (model, group, recipe) in GUNS.items():
        bg.GUNS[key] = dict(model=model, mesh=E[model]["lods"][0][0], group=group, mount=RECIPES[recipe][1]["mount"])
    mans = []
    for name, (body, gun, opts) in MODELS.items():
        # gun_hip: the guns' and bows' own hilt and hatchet on the hip are not these men's sidearm
        bg.TARGETS[name] = (body, "commonwealth", gun, {**opts, "gun_hip": False})
        mans.append(bg.build(SD, out, name, E))
        p = os.path.join(out, f"{name}_lod0.mesh")
        m = guns_mesh.Mesh(p)
        shields.strip_held(m)
        hip_pieces(m, name)
        m.save(p)
    return mans


def original(f):
    """data-relative path of a model file as it was before this tool: the backup's, else (not changed yet) the installed"""
    kept = os.path.join(BACKUP, f)
    return os.path.relpath(kept if os.path.exists(kept) else os.path.join(CUSTOM, f), SD).replace("\\", "/")


def build_swords(out):
    """SWORDS' models into `out`: from the original files, so a second run builds the same"""
    E, mans = bg.load_db(SD), []
    for name, donor in SWORDS.items():
        own = lambda rel: original(os.path.basename(rel)) if os.path.basename(rel).startswith(name + "_") else rel
        e = E[name]
        base = dict(e, lods=[(own(p), d) for p, d in e["lods"]], att=[(f, own(a), own(b), z) for f, a, b, z in e["att"]])
        bg.GUNS[f"sword_{donor}"] = dict(model=donor, mesh=E[donor]["lods"][0][0], group="gun_1", mount=e["mounts"][0])
        # build_gunmen swaps the groups it takes for the main weapon: here those of the sidearm
        bg.TARGETS[name] = (name, "commonwealth", f"sword_{donor}", {
            "cats": {"secondaryactive0": "pri", "primaryactive0": "keep"}, "keep_shields": True, "gun_hip": False})
        mans.append(bg.build(SD, out, name, {**E, name: base}))
        p = os.path.join(out, f"{name}_lod0.mesh")
        m, was = guns_mesh.Mesh(p), guns_mesh.Mesh(os.path.join(SD, base["lods"][0][0]))
        for g, o in zip(m.groups, was.groups):
            g.cat, g.name = o.cat, o.name
        hip_pieces(m, name)
        m.save(p)
    return mans


_SWORD = "10, 3, no, 0, 0, melee, melee_blade, piercing, sword, %d, 1"       # 10, 3: until stat_generator --write
SEC = {          # unit -> stat_sec, stat_sec_attr; the delay (90 for bows, 0 else) as in the other orders
    "ord_templar_gun": ("9, 4, no, 0, 0, melee, melee_blade, slashing, axe, 0, 1", "ap"),   # the Templar Bowmen's maces
    "ord_templar_xbow": (_SWORD % 0, "no"),
    "ord_santiago_bow": (_SWORD % 90, "no"),
    "ord_santiago_gun": (_SWORD % 0, "no"),
    "ord_santiago_xbow": (_SWORD % 0, "no"),
    "ord_oathkeepers_bow": (_SWORD % 90, "no"),
    "ord_oathkeepers_gun": (_SWORD % 0, "no"),
    "ord_hospitaller_bow": (_SWORD.replace("10, 3", "9, 4") % 90, "no"),                    # its axe's numbers until then
}
_SEC = re.compile(r"(?m)^(stat_sec[ \t]+)([^;\r\n]*?)([ \t]*(?:;[^\r\n]*)?)(?=\r?$)")
_ATTR = re.compile(r"(?m)^(stat_sec_attr[ \t]+)([^;\r\n]*?)([ \t]*(?:;[^\r\n]*)?)(?=\r?$)")


def _blocks(edu):
    return re.split(r"(?m)^(?=type[ \t])", edu)


def _type(block):
    m = re.match(r"type[ \t]+([^;\r\n]*)", block)
    return m and m[1].strip()


def old_sec(edu):
    """{unit: (stat_sec, stat_sec_attr)} as the text has them"""
    return {_type(b): (_SEC.search(b)[2], _ATTR.search(b)[2]) for b in _blocks(edu) if _type(b) in SEC}


def edit_edu(edu, sec, force=False):
    """the units' weapon lines set to `sec`; a unit that has that weapon keeps its line (the numbers are the generator's)"""
    kind = lambda line: [x.strip() for x in line.split(",")][2:]
    out, seen = [], set()
    for b in _blocks(edu):
        t = _type(b)
        if t in sec:
            seen.add(t)
            if force or kind(_SEC.search(b)[2]) != kind(sec[t][0]):
                b = _SEC.sub(lambda m: m[1] + sec[t][0] + m[3], b, count=1)
                b = _ATTR.sub(lambda m: m[1] + sec[t][1] + m[3], b, count=1)
        out.append(b)
    assert seen == set(sec), ("not in the unit file", set(sec) - seen)
    return "".join(out)


def mounts(mans):
    return {m["name"]: [m["mount"]] for m in mans}


def old_mounts(mdb):
    return {e["name"]: e["mounts"] for e in parse(mdb)[2] if e["name"] in MODELS}


def edit_mdb(mdb, new):
    """the entries of `new` {model: mounts} with those weapon rows, all other text as it is"""
    found = [e for e in parse(mdb)[2] if e["name"] in new]
    assert len(found) == len(new), ("not in the modeldb", set(new) - {e["name"] for e in found})
    for e in reversed(found):
        if e["mounts"] != new[e["name"]]:
            a, b = e["span"]
            text = emit(dict(e, mounts=new[e["name"]]))
            tail = len(mdb[a:b]) - len(mdb[a:b].rstrip())
            mdb = mdb[:a] + text.rstrip() + mdb[b - tail:b] + mdb[b:]
    return mdb


def edit_baseline(base):
    """stat_generator reads from here whether a unit has a sidearm at all"""
    for t, (sec, _attr) in SEC.items():
        atk, chg = (int(x) for x in sec.split(",")[:2])
        base["edu"][t].update(sec_atk=atk, sec_chg=chg)
        base["raw"][t]["stat_sec"] = "stat_sec         " + sec
    return base


def _baseline(change):
    from stat_generator import baseline as BL
    old = BL.load(BASELINE)
    new = change(json.loads(json.dumps(old)))
    if new != old:
        BL.save(new, BASELINE)
    return new != old


def _set(path, text):
    """write only a changed text; True if it was"""
    if rd(path) == text:
        return False
    wr(path, text)
    return True


def _files(folder):
    ours = re.compile(r"(%s)_(lod0\.mesh|(att|body)_(diff|norm)\.texture)|(%s)_lod0\.mesh" % ("|".join([*MODELS, *SWORDS]), "|".join(HIP)))
    return sorted(f for f in os.listdir(folder) if ours.fullmatch(f))


def _copy(src, dst):
    n = 0
    for f in _files(src):
        a, b = os.path.join(src, f), os.path.join(dst, f)
        if not os.path.exists(b) or open(a, "rb").read() != open(b, "rb").read():
            shutil.copy2(a, b)
            n += 1
    return n


def _backup(folder=BACKUP):
    """the originals; what is already in the backup stays (a model added to MODELS later is added)"""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "old.json")
    old = {"mounts": {}, "sec": {}, "baseline": {}}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = json.load(f)
    for f in _files(CUSTOM):
        if not os.path.exists(os.path.join(folder, f)):
            shutil.copy2(os.path.join(CUSTOM, f), folder)
    old["mounts"] = {**old_mounts(rd(MODDB)), **old["mounts"]}
    with open(BASELINE, encoding="utf-8") as f:
        base = json.load(f)
    old["sec"] = {**old_sec(rd(EDU)), **old["sec"]}
    old["baseline"] = {**{t: {"sec_atk": base["edu"][t]["sec_atk"], "sec_chg": base["edu"][t]["sec_chg"],
                              "raw": base["raw"][t]["stat_sec"]} for t in SEC}, **old["baseline"]}
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(old, f, indent=1)
    os.replace(path + ".tmp", path)


def apply(mans):
    edu, mdb = edit_edu(rd(EDU), SEC), edit_mdb(rd(MODDB), mounts(mans))     # both checked before anything is written
    _backup()
    print("files copied:", _copy(STAGE, CUSTOM))
    print("modeldb changed:", _set(MODDB, mdb))
    print("unit file changed:", _set(EDU, edu))
    print("baseline changed:", _baseline(edit_baseline))


def remove():
    with open(os.path.join(BACKUP, "old.json"), encoding="utf-8") as f:
        old = json.load(f)

    def back(base):
        for t, v in old["baseline"].items():
            base["edu"][t].update(sec_atk=v["sec_atk"], sec_chg=v["sec_chg"])
            base["raw"][t]["stat_sec"] = v["raw"]
        return base
    edu, mdb = edit_edu(rd(EDU), old["sec"], force=True), edit_mdb(rd(MODDB), old["mounts"])
    print("files put back:", _copy(BACKUP, CUSTOM))
    print("modeldb changed:", _set(MODDB, mdb))
    print("unit file changed:", _set(EDU, edu))
    print("baseline changed:", _baseline(back))
    print("now run: python -m stat_generator --write   It stops and lists the attack and charge of the units in SEC (up to "
          "16 values). If it lists nothing else, run it again with --force; anything else is somebody's later edit.")


def main(argv):
    if argv not in ([], ["--apply"], ["--remove"]):
        print(__doc__)
        return 64
    if argv and "M2EX.exe" in subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout:
        print("stopped: the game is running, close it first")
        return 1
    if argv == ["--remove"]:
        remove()
        return 0
    shutil.rmtree(STAGE, ignore_errors=True)
    os.makedirs(STAGE)
    mans = build(STAGE)
    build_swords(STAGE)                     # their weapon rows are right already
    for name in HIP:
        m = guns_mesh.Mesh(os.path.join(CUSTOM, f"{name}_lod0.mesh"))
        hip_pieces(m, name)
        m.save(os.path.join(STAGE, f"{name}_lod0.mesh"))
    if argv:
        apply(mans)
    else:
        edit_edu(rd(EDU), SEC), edit_mdb(rd(MODDB), mounts(mans))
        print(f"dry run: {len(mans) + len(HIP) + len(SWORDS)} models in {STAGE}, {len(SEC)} units; no game file written")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
