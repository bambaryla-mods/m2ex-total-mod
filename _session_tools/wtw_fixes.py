"""The user's list of 2026-12-13 for UnitLibrary/WTW: what changes in the unit file, the modeldb and the source meshes.

    <toolkit>/runtime/python.exe wtw_fixes.py            apply (once; everything touched goes to a zip beside UnitLibrary first)
then wtw_polish.py --stage and --install: the polish is built from the originals this changes. How weapons and shields are
held is not here but in unit_models/wtw_grips.json.

- gone: Vargul Servants, Sindorei Swordmasters, the model skeleton_warriors (Ghoul and Skeleton Soldiers named it)
- helf_footmen, foot_knights, brightwing_vindicators: only the hungary / slave skin
- human_spear_militia plays MTW2_Spear instead of MTW2_Swordsman
- knights_of_tyr: a sword sat in a group the game never hides
- stormwind_marines: arquebus of SS6.3's Gondor arquebusiers; orc_skeletonsnewer: axe of SS6.3's Ungor Herd
"""
import re
import shutil
import sys
import zipfile
from array import array
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wtw_polish as W  # noqa: E402
from wtw_refit_install import bump, entry_span, rd, wr
from unittransfer import mesh, modeldb as mdb
from unitlib import yeet
from unitlib.paths import norm

DATA = W.DATA
SS = W.K.HERE.parent / "data"
EDU = DATA / "export_descr_unit.txt"
ZIP = DATA.parents[2] / "WTW_fixes_backup_2026-12-13.zip"
UNITS = {"Vargul Servants": "Vargul_Servants", "Sindorei Swordmasters": "sindorei_swordmasters"}
MODELS = ["vargul_servants", "sindorei_swordmasters", "skeleton_warriors"]
SOLDIER = {"Skeleton Soldiers": "skeleton_warriors_new", "Ghoul": "ghoulss"}
ONE_SKIN = {"helf footmen": "helf_footmen", "Foot Knights": "foot_knights", "Brightwing Vindicators": "brightwing_vindicators"}
KEEP = {"hungary", "slave"}
H = "unit_models/_Units/warcraft/human/"
TYR, MARINE, SKEL = H + "Knights_of_Tyr_lod0.mesh", H + "stormwind_marine_lod0.mesh", "unit_models/_Units/warcraft/troll/skeletonorc2_grunts_lod0.mesh"


def span(t, name):
    """entry_span, whatever the capitals"""
    hit = re.findall(rf"\n{len(name)} {re.escape(name)}(?=\s)", t, re.I)
    assert len(hit) == 1, (name, hit)
    return entry_span(t, hit[0].split(" ", 1)[1])


def sheet_rows(t, name, change):
    """texture tables of an entry rewritten: change(list of (faction, texture, normal, sprite), table 0|1) -> the new list"""
    a, b = span(t, name)
    e = t[a:b]
    x = next(x for x in mdb.parse_text(t).entries if x.name.lower() == name)
    pos = 0
    for k, tab in enumerate((x.main_textures, x.attach_textures)):
        s = lambda v: f"{len(v)} {v}"
        row = lambda r: rf"{re.escape(s(r[0]))}\s+{re.escape(s(r[1]))}\s+{re.escape(s(r[2]))}\s+{re.escape(s(r[3])) if r[3] else '0'}\s+"
        old = [(r.faction, r.texture, r.normal, r.sprite or "") for r in tab]
        m = re.compile(rf"(?<=\s){len(old)}\s+" + "".join(row(r) for r in old), re.I).search(e, pos)
        assert m, (name, "texture table", k)
        new = change(old, k)
        nl = "\r\n" if "\r\n" in e else "\n"
        txt = f"{len(new)} {nl}" + "".join(f"{s(r[0])} {nl}{s(r[1])} {nl}{s(r[2])} {s(r[3]) if r[3] else 0} {nl}" for r in new)
        e = e[:m.start()] + txt + e[m.end():]
        pos = m.start() + len(txt)
    return t[:a] + e + t[b:]


def db_fixes(t):
    for n in MODELS:
        a, b = span(t, n)
        t = bump(t[:a] + t[b:], -1)
    for n in ONE_SKIN.values():
        t = sheet_rows(t, n, lambda r, k: [x for x in r if x[0].lower() in KEEP])
    a, b = span(t, "human_spear_militia")
    e = t[a:b].replace("14 MTW2_Swordsman", "10 MTW2_Spear").replace("18 MTW2_Sword_Primary", "18 MTW2_Spear_primary")
    assert e.count("10 MTW2_Spear") == 1 == e.count("18 MTW2_Spear_primary"), "militia animation"
    t = t[:a] + e + t[b:]
    for n, (_m, _d, _g, stem, nrm) in GUNS.items():
        t = sheet_rows(t, n, lambda r, k: r if not k else [(x[0], NEW + stem, NEW + nrm, x[3]) for x in r])
    return t


NEW = "unit_models/_Units/warcraft/ss63/"
#          target model: mesh, donor mesh, donor group + bones it may hang on, sheet and normal map copied beside it
GUNS = {"stormwind_marines": (MARINE, "unit_models/_Units/ss63_custom/gondor_arquebusier_lod0.mesh", 31, "gondor_arq_att_diff.texture", "gondor_arq_att_norm.texture"),
        "orc_skeletonsnewer": (SKEL, "unit_models/_units/beast/gor/ungor_mace_lod0.mesh", 23, "gor_att.texture", "gor_att_norm.texture")}
SHEETS = {"gondor_arq_att_diff.texture": "unit_models/_Units/ss63_custom", "gondor_arq_att_norm.texture": "unit_models/_Units/ss63_custom",
          "gor_att.texture": "unit_models/_units/beast/gor", "gor_att_norm.texture": "unit_models/_units/beast/gor"}


def transplant(name):
    """every primary weapon of the model becomes the donor's; its own art moves to the first sheet, the second is the donor's"""
    rel, donor, gi, *_ = GUNS[name]
    path = W.src(DATA / rel)
    m, d = mesh.read_mesh(path, layout=True), mesh.read_mesh(SS / donor, layout=True)
    assert m.bones == d.bones
    uv = np.array(m.uvs, "f4").reshape(-1, 2)
    uv[:, 0] -= np.where(np.floor(uv[:, 0]) % 2 == 1, 1, 0)     # both halves were the same sheet
    raw = np.frombuffer(d.bone_ids, "u1").reshape(-1, 4)
    T = np.array(d.groups[gi].indices, int).reshape(-1, 3)
    T = T[(raw[T, 2] == d.bones.index("bone_rhand")).all(1)]     # not the powder flask on the belt
    v = np.unique(T)
    n = len(uv)
    to = {int(a): n + i for i, a in enumerate(v)}
    cut = lambda s, w: np.array(s, "f4").reshape(-1, w)[v]
    assert (np.floor(cut(d.uvs, 2)[:, 0]) == 1).all(), "weapon art not on the attachment sheet"
    m.uvs = array("f", np.concatenate([uv, cut(d.uvs, 2)]).ravel().tolist())
    m.positions = array("f", list(m.positions) + cut(d.positions, 3).ravel().tolist())
    m.normals = array("f", list(m.normals) + cut(d.normals, 3).ravel().tolist())
    m.weights = array("f", list(m.weights) + [1., 0.] * len(v))
    b = raw[v].copy()
    b[:, 1] = 255
    m.bone_ids = bytes(m.bone_ids) + b.tobytes()
    assert len(m.positions) // 3 < 65536
    new = array("H", [to[int(i)] for i in T.ravel()])
    for g in m.groups:
        if g.name.lower().startswith("primary"):
            g.indices = array("H", new)
    mesh.write_mesh(m, path)
    r = mesh.read_mesh(path, layout=True)
    assert len(r.positions) == len(m.positions), "does not read back"
    print(f"{name}: {len(v)} vertices of {Path(donor).name}")


def edu_fixes(t):
    for u in UNITS:
        t, n = re.subn(rf"^type +{u}[ \t]*\r?\n.*?(?=^type |\Z)", "", t, flags=re.S | re.M)
        assert n == 1, u
    def unit(u, f):
        nonlocal t
        m = re.search(rf"^type +{u}[ \t]*\r?\n.*?(?=^type |\Z)", t, re.S | re.M)
        t = t[:m.start()] + f(m.group(0)) + t[m.end():]
    for u, new in SOLDIER.items():
        unit(u, lambda b: re.sub(r"^(soldier +)Skeleton_Warriors", rf"\g<1>{new}", b, flags=re.M))
    for u, n in ONE_SKIN.items():
        unit(u, lambda b: re.sub(r"^(ownership +|era \d +)[^\r\n]+", r"\g<1>slave", b, flags=re.M))
    assert not re.search(r"^(soldier|officer|armour_ug_models)\s.*\b(" + "|".join(MODELS) + r")\b", t, re.M | re.I)
    return t


def files_of(entries):
    return {norm(r) for x in entries for r in list(x.mesh_files()) + list(x.texture_files()) if r and r != "0"}


def main():
    assert not ZIP.exists(), "already applied"
    dbs = [p for p in (W.DB_KEEP, W.DB) if p.exists()]
    assert dbs[0] == W.DB_KEEP, "the polish is not installed"
    old, edu = rd(dbs[0]), rd(EDU)
    new = {dbs[0]: db_fixes(old)}
    live = rd(W.DB)
    for n in MODELS:
        a, b = span(live, n)
        live = bump(live[:a] + live[b:], -1)
    new[W.DB] = live                                             # the rest comes with the next wtw_polish --install
    edu2 = edu_fixes(edu)
    before, after = mdb.parse_text(old).entries, mdb.parse_text(new[dbs[0]]).entries
    assert len(after) == len(before) - len(MODELS) and len(mdb.parse_text(live).entries) == len(after)
    still = files_of(after) | files_of(mdb.parse_text(live).entries)
    gone = [DATA / f for f in sorted(files_of([x for x in before if x.name.lower() in MODELS]) - still)]
    gone += [W.keep(p) for p in gone if W.keep(p).exists()]
    gone = [p for p in gone if p.exists()] + yeet._cards(DATA, {d.lower() for d in UNITS.values()})
    meshes = [W.src(DATA / MARINE), W.src(DATA / SKEL), DATA / TYR]
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in [*dbs, EDU, *meshes, *gone]:
            z.write(p, p.relative_to(DATA.parent))
    (DATA / NEW).mkdir(exist_ok=True)
    for f, d in SHEETS.items():
        shutil.copy2(SS / d / f, DATA / NEW / f)
    for n in GUNS:
        transplant(n)
    m = mesh.read_mesh(DATA / TYR, layout=True)
    hit = [g for g in m.groups if g.name == "secondaryweapon0"]
    assert len(hit) == 1
    hit[0].name = "secondaryactive0"
    mesh.write_mesh(m, DATA / TYR)
    for p, t in new.items():
        wr(p, t)
    wr(EDU, edu2)
    for p in gone:
        p.unlink()
    print(f"removed {len(UNITS)} units, {len(MODELS)} models, {len(gone)} files; kept in {ZIP.name}")


if __name__ == "__main__":
    main()
