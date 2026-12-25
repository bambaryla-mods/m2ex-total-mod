"""Pospolite Ruszenie Mounted: spear + sword on every armour level (user 2026-12-23).
The first three looks (d3_polnobles_sw, d3_polretainer2_sw, pr_polguard) had their lances hidden by dec03 round3's
`promote` (sword became the only weapon). The originals were deleted in the 12-05 model cleanup, except the Polish
Guard's (kept in _stage_comments3_models), so:
  * pr_polguard: its vertex arrays still start with the original guard's, so the lance triangles are copied back.
  * d3_polnobles_sw / d3_polretainer2_sw: the guard's lance is grafted into their hidden lance groups (dec03.graft,
    shifted by the right-hand difference).
Every look: lance = primaryactive0, sword = secondaryactive0, mount = the High Rock lancer's (MTW2_HR_Lance + sword).
New models posm_lance0..2; the old entries stay in the modeldb.
usage: python pospolite_lances.py [--preview DIR] [--apply]"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
from dec03 import graft as G
from dec03.common import rd, edu_block, set_line
from modeldb import parse
from m2mesh import Mesh
from build_gunmen import rhand_centroid
import medm_import as mi

SD = os.path.join(os.path.dirname(HERE), "data")
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
BACKUP = os.path.join(SD, "_backup_pospolite_lances_2026-12-23")
DEST = "unit_models/_Units/ss63_pospolite_lance"
G.OUT = DEST
GUARD_SRC = "../_session_tools/_stage_comments3_models/prot_polish_guard_poland_shieldswap"
UNIT = "Polish Swordsmen of Empire mounted"
LOOKS = [("posm_lance0", "d3_polnobles_sw"), ("posm_lance1", "d3_polretainer2_sw"), ("posm_lance2", "pr_polguard")]
MODELS = ["posm_lance0", "posm_lance1", "posm_lance2", "tw_hr_lancers_ever"]
LANCER = "tw_hr_lancers_ever"           # mount donor


def P(rel):
    return os.path.normpath(os.path.join(SD, *rel.replace("\\", "/").split("/")))


def entries():
    return {e["name"]: e for e in parse(rd(MDB))[2]}


def guard_entry(E):
    g = E["pr_polguard"]
    return dict(g, name="_guard_src", lods=[(GUARD_SRC + "_lod0.mesh", 18000)],
                att=[(f, GUARD_SRC + "_att.texture", GUARD_SRC + "_att_norm.texture", x) for f, _, _, x in g["att"]])


def swap_sword(m):
    n = 0
    for g in m.groups:
        if g.cat == "primaryactive0" and len(g.tris) > 1:
            g.cat = "secondaryactive0"; n += 1
    assert n, "no sword"


def stage(E, src, out):
    """src with its swords as sidearms and the hidden lance groups as 2-triangle graft hosts ('nolance')"""
    m = Mesh(P(E[src]["lods"][0][0]))
    swap_sword(m)
    hosts = [g for g in m.groups if g.cat == "noprimary"]
    assert hosts, src
    for g in hosts:
        v = g.tris[0][0]
        g.tris = [(v, v, v), (v, v, v)]
        g.cat = "nolance"
    rel = f"{DEST}/stage/{out}_pre_lod0.mesh"
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True)
    m.save(P(rel))
    E[out + "_pre"] = dict(E[src], name=out + "_pre", lods=[(rel, E[src]["lods"][0][1])])
    return out + "_pre"


def restore_guard(E, out):
    """pr_polguard + the original guard's lance triangles (same vertex prefix, lance texels on the untouched body sheet)"""
    m = Mesh(P(E["pr_polguard"]["lods"][0][0]))
    src = Mesh(P(GUARD_SRC + "_lod0.mesh"))
    for i in range(src.narr):
        assert m.array(i)[:len(src.array(i))] == src.array(i), "vertex prefix differs"
    assert len(m.groups) == len(src.groups)
    k = 0
    for g, s in zip(m.groups, src.groups):
        if g.cat == "noprimary" and s.cat == "primaryactive0":
            g.tris, g.cat = list(s.tris), "primaryactive0"; k += 1
        elif g.cat == "primaryactive0" and s.cat == "secondaryactive0":
            g.cat = "secondaryactive0"
    assert k == 4, k
    rel = f"{DEST}/{out}_lod0.mesh"
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True)
    m.save(P(rel))
    assert Mesh(P(rel)).tobytes() == open(P(rel), "rb").read()
    return dict(E["pr_polguard"], name=out, lods=[(rel, E["pr_polguard"]["lods"][0][1])])


def build():
    E = entries()
    E["_guard_src"] = guard_entry(E)
    mount = [dict(m) for m in E[LANCER]["mounts"]]
    gm = Mesh(P(GUARD_SRC + "_lod0.mesh"))
    out = []
    for name, src in LOOKS:
        if src == "pr_polguard":
            e = restore_guard(E, name)
        else:
            pre = stage(E, src, name)
            d = tuple(float(x) for x in rhand_centroid(Mesh(P(E[src]["lods"][0][0]))) - rhand_centroid(gm))
            e = G.graft(pre, "_guard_src", [("nolance", "primaryactive0", "primaryactive0")], name, None, d, E=E)
        e["mounts"] = [dict(m) for m in mount]
        e.pop("span", None)
        out.append(e)
    return out


def apply(models):
    E = entries()
    drop = [n for n, _ in LOOKS if n in E]
    assert not drop, ("already installed", drop)
    os.makedirs(BACKUP, exist_ok=True)
    if not os.path.exists(os.path.join(BACKUP, "export_descr_unit.txt")):
        shutil.copy2(EDU, os.path.join(BACKUP, "export_descr_unit.txt"))
    mi.install(models, {}, BACKUP, False)
    t = rd(EDU)
    s, e = edu_block(t, UNIT)
    b = t[s:e]
    rest = re.search(r"(?m)^soldier[ \t]+[^,\r\n]+,([^\r\n]*)", b).group(1)
    b = set_line(b, "soldier", MODELS[0] + "," + rest)
    b = set_line(b, "armour_ug_models", ", ".join(MODELS))
    t = t[:s] + b + t[e:]
    open(EDU, "w", encoding="latin-1", newline="").write(t)
    print("installed", [m["name"] for m in models])


if __name__ == "__main__":
    a = sys.argv[1:]
    models = build()
    if "--preview" in a:
        d = a[a.index("--preview") + 1]
        os.makedirs(d, exist_ok=True)
        for m in models:
            for w in ("primary", "secondary"):
                G.preview(m, os.path.join(d, f"{m['name']}_{w}.png"), w)
    if "--apply" in a:
        apply(models)
