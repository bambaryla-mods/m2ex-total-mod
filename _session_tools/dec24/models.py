"""Models of the 2026-12-24 batch (user: comments + the Britonus professional tier). Every one is build_gunmen's weapon swap.

    python -m dec24.models            build into dec24/_stage + preview sheets; writes no game file
    python -m dec24.models --apply    the files into ss63_custom, the entries into battle_models.modeldb
"""
import json, os, shutil, sys
from dec03.common import SD, ST, MODDB, FACS, rd
from dec03 import graft as G
import build_gunmen as bg
import guns_mesh
from modeldb import parse
import medm_import as mi
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(HERE, "_stage")
TMP = os.path.join(HERE, "_tmp")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")
BACKUP = os.path.join(SD, "_backup_dec24_2026-12-24")
HAND = ["MTW2_Sword_Primary"]


def foot(pri, pname, sec="", snames=()):
    return dict(type="None", pskel=pri, sskel=sec, pri=list(pname), sec=list(snames))


SPEAR = foot("MTW2_Spear", ["MTW2_Spear_primary", "fs_test_shield"])
# weapon -> donor model, its group, (its sidearm group), the skeletons
GUNS = {
    "d24_spear": ("triarii", "Short Spear_01", None, SPEAR),
    "d24_draby": ("d3_draby_arquebus", "\xec\xf3\xf8\xea\xe5\xf2", "\xf1\xe0\xe1\xeb\xff1",       # musket, sabre 1 (cp1251)
                  foot("MTW2_Fast_Musket", ["MTW2_Musket_Primary"], "MTW2_Non_Shield_Fast", HAND)),
    "d24_pike": ("noble_pikemen", None, None, foot("MTW2_Slow_Aggressive_Pike", ["MTW2_Pike_primary"], "MTW2_Non_Shield", HAND)),
    "d24_xbow": ("cwp_scot_crossbow", "gun_1", None,
                 foot("MTW2_Fast_Crossbow", ["MTW2_Crossbow_Primary"], "MTW2_Non_Shield_Fast", HAND)),
    "d24_twoh": ("oc_hospitaller_twoh", "gun_1", None, foot("MTW2_2HSwordsman", ["MTW2_2HSwordsman_Primary"])),
    "d24_lance": ("english_knights", "heavy lance_0", None,
                  dict(type="Horse", pskel="MTW2_HR_Lance", sskel="MTW2_HR_Sword",
                       pri=["MTW2_HR_Lance_Primary", "fs_test_shield"], sec=["MTW2_Sword_Primary", "fs_test_shield"])),
}
KEEP = {"keep_shields": True, "grip": True}
RIDER = {"keep_shields": True, "prim_to_sec": 1, "grip": True}
NOBLES = ("dismounted_polish_noble", "dismounted_polish_noble_ug1", "crp_gp_nobles")
MODELS = {      # new model: (body, weapon, build_gunmen options)
    **{f"d24_noble_guard_{i}": (b, "d24_spear", KEEP) for i, b in enumerate(NOBLES)},
    **{f"d24_noble_bandolet_{i}": (b, "d24_draby", {}) for i, b in enumerate(NOBLES)},
    "d24_brit_rider_0": ("medm_dismounted_mailed_knights9", "d24_lance", RIDER),
    "d24_brit_rider_1": ("medm_dismounted_feudal_knight9", "d24_lance", RIDER),
    "d24_scot_pike": ("cwp_scot_crossbow", "d24_pike", {}),
    "d24_scot_xbow_1": ("noble_pikemen", "d24_xbow", {}),
    "d24_scot_xbow_2": ("noble_pikemen_ug1", "d24_xbow", {}),
    "d24_uhlan_spear_0": ("privateer_hussars", "d24_spear", KEEP),
    "d24_uhlan_spear_1": ("privateer_hussars_upg", "d24_spear", KEEP),
    "d24_uhlan_xbow_0": ("privateer_hussars", "d24_xbow", {}),
    "d24_uhlan_xbow_1": ("privateer_hussars_upg", "d24_xbow", {}),
    "d24_cuir_twoh": ("pirate_mhswd", "d24_twoh", KEEP),
    "d24_cuir_gun": ("pirate_mhswd", "musket", {}),
}
# one weapon group and nothing to hold a second one: the 4th head variant becomes the place for the man's own sabre
SPARE = {"d24_uhlan_xbow_0": "Head04", "d24_uhlan_xbow_1": "Head04", "d24_cuir_gun": "Head04"}


def tmp_rel(name):
    return "../_session_tools/dec24/_tmp/" + name


def local(rel):
    """data-relative path of a file; one that only the base game's packs have is copied into _tmp"""
    if os.path.exists(bg.norm_path(SD, rel)):
        return rel
    name = rel.replace("\\", "/").replace("/", "__")
    p = os.path.join(TMP, name)
    if not os.path.exists(p):
        sys.path.insert(0, os.path.join(G.GAME, "mods", "Medieval2-GUI-Toolkit"))
        from unittransfer import gamepack
        from pathlib import Path
        data = gamepack.read_bytes(rel.replace("\\", "/"), Path(G.GAME))
        assert data, f"{rel}: neither loose nor in the packs"
        open(p, "wb").write(data)
    return tmp_rel(name)


def entries():
    E = {}
    for e in parse(rd(MODDB))[2]:
        E.setdefault(e["name"].lower(), e)
    return E


def loose(e):
    row = next((r for r in e["tex"] if r[0] == "commonwealth"), e["tex"][0])
    att = next((r for r in e["att"] if r[0] == "commonwealth"), e["att"][0])
    return dict(e, lods=[(local(e["lods"][0][0]), e["lods"][0][1])],
                tex=[("commonwealth", local(row[1]), local(row[2]), row[3])],
                att=[("commonwealth", local(att[1]), local(att[2]), 0)])


def roomier(name, e):
    """the body's 1024 attachment sheet in the corner of a 2048 one (its own UVs moved along), so that a weapon drawn on a
    2048 sheet fits at full size. PAD: a few UVs run a little over the sheet's edge and wrap"""
    import numpy as np
    import texio
    PAD = 32
    m = guns_mesh.Mesh(bg.norm_path(SD, e["lods"][0][0]))
    rest, a = bytearray(m.rest), m.arr_offs[0] + 4
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).copy()
    on = uv[:, 0] >= 0.5
    paths = []
    for rel, kind in zip(e["att"][0][1:3], ("att", "attn")):
        im, hdr = texio.load(bg.norm_path(SD, rel))
        W, H = im.size
        big = np.zeros((2 * H, 2 * W, 4), np.uint8)
        src = np.asarray(im.convert("RGBA"))
        k = PAD * H // 1024
        big[:H + 2 * k, :W + 2 * k] = np.pad(src, ((k, k), (k, k), (0, 0)), mode="wrap")
        texio.save(os.path.join(TMP, f"{name}_{kind}.texture"), Image.fromarray(big, "RGBA"), hdr)
        paths.append(tmp_rel(f"{name}_{kind}.texture"))
    uv[on, 0] = 0.5 + ((2 * uv[on, 0] - 1) * 1024 + PAD) / 2048 / 2
    uv[on, 1] = (uv[on, 1] * 1024 + PAD) / 2048
    rest[a:a + 8 * m.N] = uv.astype("<f4").tobytes()
    m.rest = bytes(rest)
    m.save(os.path.join(TMP, name + "_body.mesh"))
    return dict(e, lods=[(tmp_rel(name + "_body.mesh"), e["lods"][0][1])], att=[("commonwealth", *paths, 0)])


def build():
    for d in (STAGE, TMP):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    E, X = entries(), {}
    for name, (donor, group, sec, mount) in GUNS.items():
        e = loose(E[donor])
        X[f"donor_{donor}"] = dict(e, name=f"donor_{donor}")
        if group is None:
            group = next(g.name for g in guns_mesh.Mesh(bg.norm_path(SD, e["lods"][0][0])).groups
                         if g.cat.startswith("primaryactive"))
        g = dict(model=f"donor_{donor}", mesh=e["lods"][0][0], group=group, mount=mount)
        bg.GUNS[name] = dict(g, sec_group=sec) if sec else g
    mans = []
    for name, (body, gun, opts) in MODELS.items():
        e = loose(E[body])
        if name in SPARE:
            m = guns_mesh.Mesh(bg.norm_path(SD, e["lods"][0][0]))
            g, = [g for g in m.groups if g.name == SPARE[name]]
            v = g.tris[0][0]
            g.cat, g.tris = "shield0", [(v, v, v)]
            m.save(os.path.join(TMP, name + "_body.mesh"))
            e = dict(e, lods=[(tmp_rel(name + "_body.mesh"), e["lods"][0][1])])
        if gun == "d24_draby":
            e = roomier(name, e)
        X["body_" + name] = dict(e, name="body_" + name)
        bg.TARGETS[name] = ("body_" + name, "commonwealth", gun, opts)
        man = bg.build(SD, STAGE, name, X)
        man["base"] = body
        mans.append(man)
    return mans


def entry(man, E):
    """the game's own paths (never _tmp): a sheet the weapon did not need is the body's"""
    b = E[man["base"]]
    row = next((r for r in b["tex"] if r[0] == "commonwealth"), b["tex"][0])
    att = next((r for r in b["att"] if r[0] == "commonwealth"), b["att"][0])
    pick = lambda pair, own: tuple(pair) if man["name"] in pair[0] else own
    d, n = pick(man["body"], row[1:3])
    a, an = pick(man["att"], att[1:3])
    return {"name": man["name"], "flag": b["flag"], "lods": [(man["mesh"], 1000000)],
            "tex": [(f, d, n, "") for f in FACS], "att": [(f, a, an, 0) for f in FACS],
            "mounts": [man["mount"]], "torch": b["torch"]}


def preview(mans):
    import texpreview
    for man in mans:
        p = lambda rel: os.path.join(STAGE, os.path.basename(rel)) if man["name"] in rel else bg.norm_path(SD, rel)
        ims = []
        for mode in ("primary", "secondary") if man["mount"]["sskel"] else ("primary",):
            out = os.path.join(STAGE, f"{man['name']}_{mode}.png")
            texpreview.render(p(man["mesh"]), p(man["body"][0]), p(man["att"][0]), out, mode, 420)
            ims.append(Image.open(out).convert("RGB"))
        sheet = Image.new("RGB", (ims[0].width, 420 * len(ims)))
        for i, im in enumerate(ims):
            sheet.paste(im, (0, 420 * i))
        sheet.save(os.path.join(STAGE, man["name"] + ".png"))


def main(argv):
    mans = build()
    E = entries()
    new = [entry(m, E) for m in mans]
    json.dump(mans, open(os.path.join(STAGE, "manifest.json"), "w"), indent=1)
    if "--apply" not in argv:
        preview(mans)
        return
    os.makedirs(CUSTOM, exist_ok=True)
    for f in os.listdir(STAGE):
        if f.endswith((".mesh", ".texture")):
            shutil.copy2(os.path.join(STAGE, f), CUSTOM)
    print("modeldb entries now:", mi.install([e for e in new if e["name"] not in E], {}, BACKUP, False))


if __name__ == "__main__":
    main(sys.argv[1:])
