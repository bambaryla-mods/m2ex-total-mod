"""Viewer-comment batch 2, model side (2026-12-02). Dry run by default (builds into the stage dir, writes nothing under
data/); --apply installs. Run after comments_batch2.py.

  * dale_captain: foot stance MTW2_Swordsman -> MTW2_Non_Shield. The model has no upper-arm mesh (only a cloak) and
    carries its shield on the back, so the sword-and-shield stance held the bare left forearm out in front, apparently
    detached (user's viewer shot). northern_captain, the same body, already uses MTW2_Non_Shield.
  * me_nothrim_warriors: its 7 weapon variants are Lindar's (same geometry + UVs) but 3 are axes and the first one is
    an axe; the three axe slots now hold Lindar's swords (sword_01, sword_03, sword_02) - every Nothrim carries a sword.
  * Rhovanion Spearmen: DaC's own look pair (rhovanion_spearmen + rhovanion_spearmen_upg @ 2, 3); the upgrade entry
    and its files come from UnitLibrary/Divide_and_Conquer_EUR.
  * Citadel Guard Archers: a spear like their upgrades (White Company, Naru n'Aru Sentinels): White Company's spear
    replaces the sword (secondary) and its slung spear the sheathed sword shown while shooting; the bow stays. New model
    citadel_guard_archers_spear (bow + MTW2_Spear secondary skeleton); the unit's sidearm becomes a spear.
  * Dol Amroth Riflemen (gun_dol_amroth_rifle): rebuilt on the Amrothian Squires look (amroth_knights) with the rifle
    + bayonet of the other ME riflemen (build_gunmen 'rifle'; mount as gun_amroth_rifle).
Backup: SS6.3/_backup_comments2_models_2026-12-02 (+ created.txt). usage: python comments_models2.py [--apply]
"""
import json
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
LIB = os.path.join(os.path.dirname(os.path.dirname(SS)), "UnitLibrary", "Divide_and_Conquer_EUR", "data")
BK = os.path.join(SS, "_backup_comments2_models_2026-12-02")
STAGE = os.path.join(SS, "_session_tools", "_stage_comments2_models")
CUSTOM = "unit_models/_Units/ss63_custom"
sys.path[:0] = [os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import m2mesh  # noqa: E402
_orig_plausible = m2mesh._plausible
# NGU meshes carry a modelling tool's prompt as a group category ("For the mesh named: cloak_1, enter a group ...")
m2mesh._plausible = lambda s: _orig_plausible(s) or (0 < len(s) < 400 and all(32 <= ord(c) < 127 for c in s))
from m2mesh import Mesh  # noqa: E402
from modeldb import parse, emit  # noqa: E402
import build_gunmen as bg  # noqa: E402
import texio  # noqa: E402
import guns_models  # noqa: E402  (texconv saving)
import guns_mesh  # noqa: E402

EDU = os.path.join(D, "export_descr_unit.txt")
MDB = os.path.join(D, "unit_models", "battle_models.modeldb")
NOTHRIM_SWAP = {"sword_07": "sword_01", "sword_06": "sword_03", "sword_05": "sword_02"}   # by name stem
CGA = ("Citadel Guard Archers", "citadel_guard_archers", "citadel_guard_archers_spear", "me_white_company",
       {"secondaryactive0": "spear", "shieldactive0": "weapon_slinged"})
CGA_MOUNT = {"type": "None", "pskel": "MTW2_Fast_Longbowman_String", "sskel": "MTW2_Spear",
             "pri": ["MTW2_Bowman_Primary"], "sec": ["MTW2_Spear_primary"]}
RIFLE = ("gun_dol_amroth_rifle", "amroth_knights", "gun_amroth_rifle")       # unit/model, look source, mount source
RHOV = ("Rhovanion Spearmen", ["rhovanion_spearmen", "rhovanion_spearmen_upg"], "2, 3")
notes, created = [], []


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def check_mesh(path):
    try:
        m = Mesh(path)
    except AssertionError:
        m = guns_mesh.Mesh(path)                       # empty group names (DaC GAW meshes)
    assert m.tobytes() == open(path, "rb").read(), f"mesh does not round-trip: {path}"
    return m


def edu_block(edu, t):
    m = re.search(r"(?ms)^type[ \t]+" + re.escape(t) + r"[ \t]*\r?\n.*?(?=^type[ \t]|\Z)", edu)
    assert m, t
    return m


def edu_set(edu, t, key, value):
    m = edu_block(edu, t)
    b = m.group(0)
    mm = re.search(r"(?m)^(" + key + r"[ \t]+)([^\r\n]*)", b)
    assert mm, (t, key)
    b = b[:mm.start(2)] + value + b[mm.end(2):]
    return edu[:m.start()] + b + edu[m.end():]


def edu_get(edu, t, key):
    mm = re.search(r"(?m)^" + key + r"[ \t]+([^\r\n;]*)", edu_block(edu, t).group(0))
    return mm.group(1).strip() if mm else ""


def set_look(edu, t, models, levels=None):
    if levels:
        edu = edu_set(edu, t, "armour_ug_levels", levels)
    n = len([x for x in edu_get(edu, t, "armour_ug_levels").split(",") if x.strip()])
    models = (models + [models[-1]] * n)[:n]
    edu = edu_set(edu, t, "armour_ug_models", ", ".join(models))
    sold = edu_get(edu, t, "soldier").split(",")
    return edu_set(edu, t, "soldier", ", ".join([models[0]] + [s.strip() for s in sold[1:]]))


def transplant(tm, sm, pairs, t_tex, t_att, s_tex, s_att, name):
    """Copy source groups into target groups (target category -> source group name): source vertices appended (hand-
    bound ones shifted by the hand-centroid difference), their texture islands packed 1:1 into free texels of copies of
    the target sheets (the UV rule: u<0.5 body @2u, u>=0.5 att @2u-1). Returns the changed sheet copies."""
    SB = sm.bone_idx()
    SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
    TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2).copy()
    delta = (bg.rhand_centroid(tm) - bg.rhand_centroid(sm)).astype("<f4")
    src = {g.name: g for g in sm.groups}
    moved = [tr for sname in pairs.values() for tr in src[sname].tris]
    need = sorted({i for tr in moved for i in tr})
    S = {0: (texio.load(os.path.join(D, *s_tex[0].split("/")))[0], texio.load(os.path.join(D, *s_tex[1].split("/")))[0]),
         1: (texio.load(os.path.join(D, *s_att[0].split("/")))[0], texio.load(os.path.join(D, *s_att[1].split("/")))[0])}
    T = {}
    for half, (dp, np_) in ((0, t_tex), (1, t_att)):
        dimg, hdr = texio.load(os.path.join(D, *dp.split("/")))
        nimg, nhdr = texio.load(os.path.join(D, *np_.split("/")))
        T[half] = dict(diff=dimg, norm=nimg, hdr=hdr, nhdr=nhdr, src=(dp, np_), used=False,
                       free=bg.coverage(tm, TUV, half, *dimg.size))
    rects = {0: [], 1: []}
    for tr in moved:
        uv = SUV[list(tr)]
        half = int(uv[0, 0] >= 0.5)
        assert ((uv[:, 0] >= 0.5) == bool(half)).all(), "triangle straddles u=0.5"
        W, H = S[half][0].size
        x = (2 * uv[:, 0] - half) * W
        y = uv[:, 1] * H
        rects[half].append([x.min(), y.min(), x.max(), y.max(), set(tr)])
    PAD, place = 3, {}
    todo = [(h, r) for h in (0, 1) for r in bg.islands(rects[h])]
    for sh, r in sorted(todo, key=lambda hr: -(hr[1][3] - hr[1][1]) * (hr[1][2] - hr[1][0])):
        sdiff, snorm = S[sh]
        sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
        sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
        spot = None
        for s in (1.0, 0.75, 0.6, 0.5):
            w, h = int(np.ceil((sx1 - sx0) * s)), int(np.ceil((sy1 - sy0) * s))
            for th in (1, 0):
                free = T[th]["free"]
                TW, TH = T[th]["diff"].size
                if w >= TW or h >= TH:
                    continue
                for y in range(0, TH - h, 4):
                    for x in range(TW - w - 1, -1, -4):
                        if free[y:y + h, x:x + w].all():
                            spot = (th, x, y)
                            break
                    if spot:
                        break
                if spot:
                    break
            if spot:
                break
        assert spot, (name, "no room for an island even at 50%")
        th, dx, dy = spot
        tt = T[th]
        tt["used"] = True
        tt["free"][dy:dy + h, dx:dx + w] = False
        piece = sdiff.crop((sx0, sy0, sx1, sy1))
        tt["diff"].paste(piece.resize((w, h), Image.LANCZOS) if s != 1.0 else piece, (dx, dy))
        bg.paste_norm(snorm, (sx0, sy0, sx1, sy1), sdiff.size, tt["norm"], (dx, dy), tt["diff"].size, s)
        if s != 1.0:
            notes.append(f"  {name}: island {sx1 - sx0}x{sy1 - sy0} packed at {int(s * 100)}%")
        for v in r[4]:
            place[v] = (sh, sx0, sy0, th, dx, dy, s)
    arrays = [bytearray() for _ in range(tm.narr)]
    for v in need:
        parts = sm.vertex_bytes(v)[:tm.narr]
        u, vv = np.frombuffer(parts[0], "<f4")
        sh, sx0, sy0, th, dx, dy, s = place[v]
        SW, SH = S[sh][0].size
        TW, TH = T[th]["diff"].size
        px, py = (2 * u - sh) * SW, vv * SH
        parts[0] = np.array([(th + (dx + (px - sx0) * s) / TW) / 2.0, (dy + (py - sy0) * s) / TH], "<f4").tobytes()
        if SB[v, 2] in (12, 20) or SB[v, 1] == 12:
            parts[2] = (np.frombuffer(parts[2], "<f4") + delta).astype("<f4").tobytes()
        for i in range(tm.narr):
            arrays[i] += parts[i]
    first = tm.append_vertices([bytes(x) for x in arrays], len(need))
    remap = {v: first + k for k, v in enumerate(need)}
    assert tm.N < 65536
    done = []
    for g in tm.groups:
        if g.cat in pairs:
            g.tris = [tuple(remap[i] for i in tr) for tr in src[pairs[g.cat]].tris]
            done.append(f"{g.cat}/{g.name} <- {pairs[g.cat]}")
    notes.append(f"  {name}: +{len(need)} verts, {len(todo)} islands; {'; '.join(done)}; delta {np.round(delta, 3)}")
    return T


def main(apply):
    os.makedirs(STAGE, exist_ok=True)
    if not hasattr(texio, "_orig_save"):
        texio._orig_save = texio.save
    texio.save = guns_models._save_tex                 # texconv, not Pillow's posterising DXT5
    edu = rd(EDU)
    mdb_t = rd(MDB)
    count, _c, entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    touched, new_entries, files = set(), [], []      # files: (dst rel path under data, bytes or src abs path)

    # 1. dale captain stance
    e = E["dale_captain"]
    assert e["mounts"][0]["pskel"] == "MTW2_Swordsman", e["mounts"][0]
    e["mounts"][0]["pskel"] = "MTW2_Non_Shield"
    touched.add("dale_captain")
    notes.append("dale_captain: foot stance MTW2_Swordsman -> MTW2_Non_Shield")

    # 2. nothrim swords
    e = E["me_nothrim_warriors"]
    assert len(e["lods"]) == 1
    m = check_mesh(os.path.join(D, *e["lods"][0][0].split("/")))
    stem = {g.name.split(".")[0]: g for g in m.groups if g.cat.startswith("primaryactive")}
    for a, b in NOTHRIM_SWAP.items():
        stem[a].tris = list(stem[b].tris)
    rel = f"{CUSTOM}/me_nothrim_warriors_swords_lod0.mesh"
    files.append((rel, m.tobytes()))
    e["lods"] = [(rel, e["lods"][0][1])]
    touched.add("me_nothrim_warriors")
    notes.append(f"me_nothrim_warriors: axe slots -> swords {NOTHRIM_SWAP}")

    # 3. Rhovanion Spearmen: DaC's upgrade look
    lib_t = rd(os.path.join(LIB, "unit_models", "battle_models.modeldb"))
    LE = {x["name"].lower(): x for x in parse(lib_t)[2]}
    up = dict(LE[RHOV[1][1]])
    up.pop("span", None)
    for p in {up["lods"][0][0]} | {x[1] for x in up["tex"]} | {x[2] for x in up["tex"]} | {x[1] for x in up["att"]} | {x[2] for x in up["att"]}:
        if p and not os.path.exists(os.path.join(D, *p.split("/"))):
            files.append((p, os.path.join(LIB, *p.split("/"))))
    up["tex"] = [x for x in up["tex"]]
    have = {x[0] for x in up["tex"]}
    for f in ("dale", "slave", "merc"):
        if f not in have:
            up["tex"].append((f,) + tuple(up["tex"][0][1:]))
            up["att"].append((f,) + tuple(up["att"][0][1:]))
    assert RHOV[1][1] not in E
    new_entries.append(up)
    edu = set_look(edu, RHOV[0], RHOV[1], RHOV[2])
    notes.append(f"Rhovanion Spearmen: {RHOV[1]} @ {RHOV[2]} (imported {RHOV[1][1]}, {sum(1 for f in files if isinstance(f[1], str))} files)")

    # 4. Citadel Guard Archers spear
    unit, tmod, nmod, smod, pairs = CGA
    te, se = E[tmod], E[smod]
    tm = check_mesh(os.path.join(D, *te["lods"][0][0].split("/")))
    sm = check_mesh(os.path.join(D, *se["lods"][0][0].split("/")))
    trow = next(x for x in te["tex"] if x[0] == "gondor")
    arow = next(x for x in te["att"] if x[0] == "gondor")
    srow = se["tex"][0]
    sarow = se["att"][0]
    T = transplant(tm, sm, pairs, trow[1:3], arow[1:3], srow[1:3], sarow[1:3], nmod)
    rel = f"{CUSTOM}/{nmod}_lod0.mesh"
    files.append((rel, tm.tobytes()))
    paths = {}
    for th, key in ((0, "body"), (1, "att")):
        tt = T[th]
        if tt["used"]:
            dn, nn = f"{CUSTOM}/{nmod}_{key}_diff.texture", f"{CUSTOM}/{nmod}_{key}_norm.texture"
            for p_, img, hdr in ((dn, tt["diff"], tt["hdr"]), (nn, tt["norm"], tt["nhdr"])):
                out = os.path.join(STAGE, os.path.basename(p_))
                texio.save(out, img, hdr)
                files.append((p_, out))
            paths[key] = (dn, nn)
        else:
            paths[key] = tt["src"]
    ne = {"name": nmod, "flag": te["flag"], "lods": [(rel, te["lods"][0][1])],
          "tex": [(x[0], paths["body"][0], paths["body"][1], x[3]) for x in te["tex"]],
          "att": [(x[0], paths["att"][0], paths["att"][1], x[3]) for x in te["att"]],
          "mounts": [dict(CGA_MOUNT)], "torch": te["torch"]}
    new_entries.append(ne)
    ms = [x.strip() for x in edu_get(edu, unit, "armour_ug_models").split(",")]
    assert ms[0].lower() == tmod, ms
    edu = set_look(edu, unit, [nmod] + ms[1:])
    sec = edu_get(edu, unit, "stat_sec")
    assert ", sword," in sec, sec
    edu = edu_set(edu, unit, "stat_sec", sec.replace(", sword,", ", spear,"))
    notes.append(f"{unit}: {nmod} (bow kept, spear + slung spear from {smod}); sidearm -> spear")

    # 5. Dol Amroth Riflemen on the Amrothian Squires look
    rname, rsrc, rmount = RIFLE
    bg.TARGETS[rname] = (rsrc, "amroth", "rifle", {})
    r = bg.build(D, STAGE, rname)
    for p_ in [r["mesh"]] + list(r["body"]) + list(r["att"]):
        if p_.startswith(CUSTOM + "/") and os.path.exists(os.path.join(STAGE, os.path.basename(p_))):
            files.append((p_, os.path.join(STAGE, os.path.basename(p_))))
    se2 = E[rsrc]
    facs = ("amroth", "merc", "slave", "commonwealth")
    re_ = {"name": rname, "flag": se2["flag"], "lods": [(r["mesh"], 14000)],
           "tex": [(f, r["body"][0], r["body"][1], r["sprite"]) for f in facs],
           "att": [(f, r["att"][0], r["att"][1], 0) for f in facs],
           "mounts": [dict(E[rmount]["mounts"][0])], "torch": se2["torch"]}
    assert rname not in E
    new_entries.append(re_)
    edu = set_look(edu, rname, [rname])
    notes.append(f"{rname}: built on {rsrc} (rifle + bayonet), mount {re_['mounts'][0]['pskel']}/{re_['mounts'][0]['sskel']}")

    # modeldb text
    parts, pos = [], 0
    for e in sorted((x for x in entries if x["name"].lower() in touched), key=lambda x: x["span"][0]):
        parts += [mdb_t[pos:e["span"][0]], emit(e).rstrip("\r\n") + " "]
        pos = e["span"][1]
    body = "".join(parts) + mdb_t[pos:]
    c2, (d0, d1), _ = parse(body)
    body = body[:d0] + str(c2 + len(new_entries)) + body[d1:]
    if not body.endswith("\r\n"):
        body += " \r\n"
    body += "".join(emit(x) for x in new_entries)
    c3, _, E3 = parse(body)
    assert c3 == count + len(new_entries) and len(E3) == len(entries) + len(new_entries)

    print("\n".join(notes))
    print(f"files: {len(files)}; modeldb +{len(new_entries)} entries, {len(touched)} edited")
    if not apply:
        json.dump([f for f, _ in files], open(os.path.join(STAGE, "files.json"), "w"), indent=1)
        print("dry run - staged in", STAGE)
        return
    os.makedirs(BK, exist_ok=True)
    for p in (EDU, MDB):
        if not os.path.exists(os.path.join(BK, os.path.basename(p))):
            shutil.copy2(p, os.path.join(BK, os.path.basename(p)))
    with open(os.path.join(BK, "created.txt"), "a", encoding="utf-8") as f:
        for rel_, data in files:
            dst = os.path.join(D, *rel_.split("/"))
            assert not os.path.exists(dst), f"would overwrite {dst}"
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if isinstance(data, bytes):
                open(dst, "wb").write(data)
            else:
                shutil.copy2(data, dst)
            f.write(dst + "\n")
    for p, t in ((EDU, edu), (MDB, body)):
        tmp = p + ".tmp"
        open(tmp, "wb").write(t.encode("latin-1"))
        os.replace(tmp, p)
    print("written; backup in", BK)


if __name__ == "__main__":
    main("--apply" in sys.argv)
