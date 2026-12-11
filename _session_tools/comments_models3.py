"""Viewer-comment batch 3, model side (2026-12-02 evening). Dry run by default (builds into the stage dir, writes nothing
under data/); --apply installs. Run after comments_batch3.py.

  * Albanian Heavy Spears: two round shields (groups 7, 8) had the flag decal projected over itself (front and back
    share one disc) -> both discs repainted flat with the Albanian flag, rim kept.
  * Lithuanian Pikes: shields dropped (hidden groups, shield stat 0).
  * Shields on the back (cosmetic, stats unchanged): Almohadi Light Halberds, Almohadi Pikes, Cilician Light Halberds,
    Milanese Light Halberds, Polish Pikes. Each arm shield is turned (pure rotation) so its painted face - the side away
    from the forearm - looks out of the back, top at the shoulders, bound to the chest bone.
  * Shield swaps (held, donor's own shield + art, own shields hidden): Milanese Heavy Swords <- Milanese Heavy Spears,
    Milanese Light Swords <- Milanese Light Halberds, Papal Heavy Spears <- Papal Heavy Swords, Polish Heavy Horse /
    Lancers / Swords <- Polonus Knights (Polish_Knight).
  * Almohadi Heavy Crossbows: rebuilt on the Almohadi Heavy Swords look with the MEDM crossbow (build_gunmen 'xbow').
  * Upgrade looks like their base units: Noble Archers = the 3 Polonus noble looks with the war bow, Polonus Knight
    Archers / Halberdiers = the 2 foot-knight looks; Polonus Mounted Nobles' 3rd look = CRPFR's mounted Greater Poland
    nobles (the foot nobles' 3rd look); Pospolite Ruszenie Mounted = the 4 sword Pospolite looks on horseback (swords).
Backup: SS6.3/_backup_comments3_models_2026-12-02 (+ created.txt). usage: python comments_models3.py [--apply]
"""
import json
import os
import re
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SS = os.path.dirname(HERE)
D = os.path.join(SS, "data")
GAME = os.path.dirname(os.path.dirname(SS))
TKIT = os.path.join(os.path.dirname(SS), "Medieval2-GUI-Toolkit")
BK = os.path.join(SS, "_backup_comments3_models_2026-12-02")
STAGE = os.path.join(HERE, "_stage_comments3_models")
CUSTOM = "unit_models/_Units/ss63_custom"
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models"), os.path.join(HERE, "me_build")]
import m2mesh  # noqa: E402
_orig_plausible = m2mesh._plausible
m2mesh._plausible = lambda s: _orig_plausible(s) or (0 < len(s) < 400 and all(32 <= ord(c) < 127 for c in s))
from modeldb import parse, emit  # noqa: E402
import build_gunmen as bg  # noqa: E402
import build_cw_power_units as cwp  # noqa: E402
import texio  # noqa: E402
import guns_models  # noqa: E402
import guns_mesh  # noqa: E402
from regional_batch import shields as S  # noqa: E402

EDU = os.path.join(D, "export_descr_unit.txt")
MDB = os.path.join(D, "unit_models", "battle_models.modeldb")
CHEST, ARM_BONES = 5, (15, 16)

ALBANIA = ("rg_tsar_albanian_spearmen_albania", [7, 8], "albania")
NO_SHIELD = ("Lithuanian Pikes", ["prot_ee_spear_militi1_lithuania_pike", "prot_ee_spear_militia_nw1_lithuania_pike"])
BACK = {"Almohadi Light Halberds": ["prot_andalusian_infantr2_moors_halberd"],
        "Almohadi Pikes": ["prot_andalusian_infantr2_moors_pike"],
        "Cilician Light Halberds": ["prot_armenian_militia_ug2_pisa_halberd", "prot_armenian_militia_ug3_pisa_halberd"],
        "Milanese Light Halberds": ["prot_italian_militia_ugp_portugal_halberd"],
        "Polish Pikes": ["prot_pol_spearmn_poland_pike", "prot_pol_spearm2_poland_pike"]}
SWAP = {  # target model -> donor model
    "rg_tsar_rotulari_milan": "prot_armored_milieant9_portugal",
    "prot_sergeant_infantr26_portugal": "prot_italian_militia_ugp_portugal_halberd",
    "prot_sergeant_infantr32_portugal": "prot_italian_militia_ugp_portugal_halberd",
    "rg_tsar_braccheschi_targonieri_spearmen_papal_states": "rg_tsar_cohorta_pontifica_guard_papal_states",
    "rg_tsar_braccheschi_targonieri_spearmen_ug1_papal_states": "rg_tsar_cohorta_pontifica_guard_ug1_papal_states",
    "prot_polish_guard_poland": "polish_knight", "prot_polish_knights_poland": "polish_knight",
    "prot_dismounted_polish_knights_poland": "polish_knight",
}
BUILD = {  # new model -> (look source, texture faction, donor)
    "cwp_almohadi_xbow": ("prot_nubian_swordmor_moors", "commonwealth", "xbow"),
    "cwp_noble_archers_ug1": ("Dismounted_Polish_Noble_ug1", "commonwealth", "bow_luk"),
    "cwp_noble_archers_ug2": ("crp_gp_nobles", "commonwealth", "bow_luk"),
    "cwp_knight_archers_ug1": ("Dismounted_Polish_Knight_ug1", "commonwealth", "bow_luk"),
    "cwp_knight_halberd_ug1": ("Dismounted_Polish_Knight_ug1", "commonwealth", "halberd"),
}
LOOKS = {  # unit -> (models, levels)
    "Almohadi Heavy Crossbows": (["cwp_almohadi_xbow"], None),
    "Luchniki": (["cwp_noble_archers", "cwp_noble_archers_ug1", "cwp_noble_archers_ug1", "cwp_noble_archers_ug2"], "2, 5, 8, 18"),
    "Polish Knight Archers": (["cwp_knight_archers", "cwp_knight_archers", "cwp_knight_archers_ug1"], "2, 4, 6"),
    "Polish Knight Halberdiers": (["cwp_knight_halberd", "cwp_knight_halberd", "cwp_knight_halberd_ug1"], "2, 4, 6"),
    "Polish Nobles": (["Polish_Noble", "Polish_Noble_ug1", "crp_gp_nobles_mounted"], None),
    "Polish Swordsmen of Empire mounted": (["pospolite_mounted_sw0", "pospolite_mounted_sw1", "pospolite_mounted_sw2",
                                            "pospolite_mounted_sw3"], "0, 3, 6, 9"),
}
GP = ("crp_gp_nobles_mounted", "greater_poland_nobles", "crp_gp_nobles", "polish_noble_ug1",
      "unit_models/_Units/crpfr_gp_nobles/_Units/LN_Gothic_RN_Plate")
POSPO = ("pospolite_swords", "pospolite_mounted_sw", "pospolite_mounted0")
SWORD_CAV = {"type": "Horse", "pskel": "MTW2_HR_Sword", "sskel": "", "pri": ["MTW2_Sword_Primary", "fs_test_shield"], "sec": []}
NO_SEC = "0, 0, no, 0, 0, no, melee_simple, blunt, none, 0, 1"
notes = []


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def load(rel):
    p = os.path.join(D, *rel.split("/"))
    try:
        m = m2mesh.Mesh(p)
    except AssertionError:
        m = guns_mesh.Mesh(p)
    assert m.tobytes() == open(p, "rb").read(), f"mesh does not round-trip: {p}"
    return m


def edu_block(edu, t):
    m = re.search(r"(?ms)^type[ \t]+" + re.escape(t) + r"[ \t]*\r?\n.*?(?=^type[ \t]|\Z)", edu)
    assert m, t
    return m


def edu_get(edu, t, key):
    mm = re.search(r"(?m)^" + key + r"[ \t]+([^\r\n;]*)", edu_block(edu, t).group(0))
    return mm.group(1).strip() if mm else ""


def edu_set(edu, t, key, value):
    m = edu_block(edu, t)
    b = m.group(0)
    mm = re.search(r"(?m)^(" + key + r"[ \t]+)([^\r\n]*)", b)
    assert mm, (t, key)
    b = b[:mm.start(2)] + value + b[mm.end(2):]
    return edu[:m.start()] + b + edu[m.end():]


def set_look(edu, t, models, levels=None):
    if levels:
        edu = edu_set(edu, t, "armour_ug_levels", levels)
    n = len([x for x in edu_get(edu, t, "armour_ug_levels").split(",") if x.strip()])
    models = (models + [models[-1]] * n)[:n]
    edu = edu_set(edu, t, "armour_ug_models", ", ".join(models))
    sold = edu_get(edu, t, "soldier").split(",")
    return edu_set(edu, t, "soldier", ", ".join([models[0]] + [s.strip() for s in sold[1:]]))


def shield_parts(m):
    """groups that are wholly shield (arm-held, found geometrically) -> list of groups"""
    P = m.positions().astype(np.float64)
    B = np.asarray(m.bone_idx())
    parts = {tuple(t) for p in S.all_shields(m, r"shield(active|passive)?\d*|scudo|s|att") for t in p.tris}
    out = []
    for g in m.groups:
        if len(g.tris) <= 1 or re.search(r"primary|secondary|strap|belt", g.cat, re.I):
            continue
        if all(tuple(t) in parts for t in g.tris):
            vs = sorted({i for t in g.tris for i in t})
            if np.isin(B[vs, 2], ARM_BONES).mean() >= 0.8:
                out.append(g)
    return out


def hide(g):
    v0 = g.tris[0][0]
    g.cat = "no" + g.cat
    g.tris = [(v0, v0, v0)]


def write_vertex(m, v, idx, data):
    rest = m.rest if isinstance(m.rest, bytearray) else bytearray(m.rest)
    a = m.arr_offs[idx] + 4 + m.strides[idx] * v
    assert len(data) == m.strides[idx]
    rest[a:a + len(data)] = data
    m.rest = rest


def to_back(m, name, long_up=False):
    """re-seat every arm shield group on the back (pure rotation): painted face (away from the forearm) outward = -z.
    long_up: the shield's long axis stands vertical (art direction only picks which end is the top) - legion scuta"""
    P = m.positions().astype(np.float64)
    B = np.asarray(m.bone_idx())
    W = np.frombuffer(m.array(1), "<f4").reshape(-1, 2)
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    gs = shield_parts(m)
    assert gs, f"{name}: no arm shield"
    shield_v = {i for g in gs for t in g.tris for i in t}
    used = sorted({i for g in m.groups for t in g.tris for i in t} - shield_v)
    chest = [i for i in used if B[i, 2] == CHEST and W[i, 0] > 0.99]
    torso = [i for i in chest if abs(P[i, 0]) < 0.2] or chest
    back_v = min(torso, key=lambda i: P[i, 2])
    shoulder = P[torso, 1].max()
    body = [i for i in used if B[i, 2] in (4, 5) and abs(P[i, 0]) < 0.15]
    fixed = {k: m.vertex_bytes(back_v)[k] for k in (1, 3, 4, 5, 6) if k < m.narr}
    done, n = set(), 0
    for g in gs:
        vs = sorted({i for t in g.tris for i in t})
        if frozenset(vs) in done:
            continue
        done.add(frozenset(vs))
        Sv = P[vs]
        c = Sv.mean(0)
        _, _, vt = np.linalg.svd(Sv - c, full_matrices=False)
        nrm = vt[2]
        arm = [i for i in used if B[i, 2] in ARM_BONES and np.linalg.norm(P[i] - c) < 0.35]
        ref = P[arm].mean(0) if arm else np.array([c[0] * 0.8, c[1], c[2]])
        front = nrm if np.dot(c - ref, nrm) > 0 else -nrm
        ez = -front
        up = S._tex_up([tuple(t) for t in g.tris], UV, P, front)
        ey = up if up is not None else np.array([0.0, 0.0, 1.0])     # arm shields: art up = forward in the rest pose
        if long_up:
            la = vt[0] - np.dot(vt[0], ez) * ez
            ey = la if np.dot(la, ey) >= 0 else -la
        ey = ey - np.dot(ey, ez) * ez
        if np.linalg.norm(ey) < 1e-6:
            ey = vt[0] - np.dot(vt[0], ez) * ez
        ey /= np.linalg.norm(ey)
        ex = np.cross(ey, ez)
        M = np.stack([ex, ey, ez])
        assert np.linalg.det(M) > 0.99
        out = (Sv - c) @ M.T
        out[:, 1] += (shoulder - 0.06) - out[:, 1].max()
        out[:, 0] -= (out[:, 0].max() + out[:, 0].min()) / 2
        y0, y1 = out[:, 1].min(), out[:, 1].max()
        zb = min((P[i, 2] for i in body if y0 <= P[i, 1] <= y1), default=P[back_v, 2])
        out[:, 2] += (zb - 0.015) - out[:, 2].max()
        for k, v in enumerate(vs):
            write_vertex(m, v, 2, out[k].astype("<f4").tobytes())
            for idx, b in fixed.items():
                write_vertex(m, v, idx, b)
        n += 1
    m.rest = bytes(m.rest)
    notes.append(f"  {name}: {n} shield(s) to the back (shoulder y {shoulder:.2f})")


def flag_disc(sheet, box, flag):
    """paint the flag (keeping shading) inside the disc inscribed in box, leaving the outer 3.5% (rim)"""
    x0, y0, x1, y1 = box
    reg = sheet.crop(box).convert("RGBA")
    # flat: the old (mangled) paint's light/dark pattern must not show through as shading
    painted = Image.eval(flag.resize(reg.size, Image.LANCZOS), lambda v: int(v * 0.9)).convert("RGBA")
    mask = Image.new("L", reg.size, 0)
    w, h = reg.size
    ImageDraw.Draw(mask).ellipse((w * 0.035, h * 0.035, w * 0.965, h * 0.965), fill=255)
    reg.paste(painted, (0, 0), mask)
    sheet.paste(reg.convert(sheet.mode), (x0, y0))


def main(apply):
    os.makedirs(STAGE, exist_ok=True)
    if not hasattr(texio, "_orig_save"):
        texio._orig_save = texio.save
    texio.save = guns_models._save_tex                 # texconv, not Pillow's posterising DXT5
    edu = rd(EDU)
    mdb_t = rd(MDB)
    count, _c, entries = parse(mdb_t)
    E = {e["name"].lower(): e for e in entries}
    E0 = {k: dict(v, lods=list(v["lods"]), att=list(v["att"]), tex=list(v["tex"])) for k, v in E.items()}   # before edits
    touched, new_entries, files = set(), [], []       # files: (dst rel under data, bytes or staged abs path)

    def stage_tex(rel, img, hdr):
        out = os.path.join(STAGE, os.path.basename(rel))
        texio.save(out, img, hdr)
        files.append((rel, out))

    def far(e):
        return max(d for _p, d in e["lods"])

    # 1. Albanian round shields
    mname, gids, nid = ALBANIA
    e = E[mname]
    m = load(e["lods"][0][0])
    att_rel = e["att"][0][1]
    assert all(r[1] == att_rel for r in e["att"])
    sheet, hdr = texio.load(os.path.join(D, *att_rel.split("/")))
    UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    flag = S.flag_image(nid)
    for gi in gids:
        vs = sorted({i for t in m.groups[gi].tris for i in t})
        u = UV[vs]
        assert (u[:, 0] >= 0.5).all(), "Albanian disc not on the attachment sheet"
        W_, H_ = sheet.size
        box = (int((2 * u[:, 0].min() - 1) * W_), int(u[:, 1].min() * H_), int(np.ceil((2 * u[:, 0].max() - 1) * W_)),
               int(np.ceil(u[:, 1].max() * H_)))
        flag_disc(sheet, box, flag)
        notes.append(f"Albanian Heavy Spears: disc {box} repainted (group {gi})")
    new_att = f"{CUSTOM}/{mname}_att_discfix.texture"
    stage_tex(new_att, sheet, hdr)
    e["att"] = [(r[0], new_att) + tuple(r[2:]) for r in e["att"]]
    touched.add(mname)

    # 2. Lithuanian Pikes: no shield
    unit, models = NO_SHIELD
    for mn in models:
        e = E[mn]
        m = load(e["lods"][0][0])
        gs = shield_parts(m)
        for g in gs:
            hide(g)
        rel = f"{CUSTOM}/{mn}_noshield_lod0.mesh"
        files.append((rel, m.tobytes()))
        e["lods"] = [(rel, far(e))]
        touched.add(mn)
        notes.append(f"{unit}: {mn} {len(gs)} shield groups hidden")
    arm = [x.strip() for x in edu_get(edu, unit, "stat_pri_armour").split(",")]
    arm[2] = "0"
    edu = edu_set(edu, unit, "stat_pri_armour", ", ".join(arm))

    # 3. shields on the back
    for unit, models in BACK.items():
        for mn in models:
            e = E[mn]
            m = load(e["lods"][0][0])
            to_back(m, mn)
            rel = f"{CUSTOM}/{mn}_backshield_lod0.mesh"
            files.append((rel, m.tobytes()))
            e["lods"] = [(rel, far(e))]
            touched.add(mn)

    # 4. shield swaps
    orig_sg = S.shield_groups
    for tgt, donor in SWAP.items():
        dm = guns_mesh.Mesh(S._p(E0[donor]["lods"][0][0]))
        dgs = [g for g in shield_parts(dm) if len(g.tris) >= 40]
        assert dgs, (donor, "no shield")
        orig_t = load(E[tgt]["lods"][0][0])
        own_idx = {k for k, g in enumerate(orig_t.groups) if g in shield_parts(orig_t)}
        assert own_idx, (tgt, "no own shield")
        S.shield_groups = lambda mesh, cat_re, _d=dgs, _p=os.path.normcase(dm.path): \
            _d if os.path.normcase(mesh.path) == _p else orig_sg(mesh, cat_re)
        try:
            tm, (A, ahdr), (N, nhdr), _placed = S.add_shield(E0, tgt, donor, "x", None, mode="held")
        finally:
            S.shield_groups = orig_sg
        for k in own_idx:
            hide(tm.groups[k])
        nh = len(own_idx)
        e = E[tgt]
        rel = f"{CUSTOM}/{tgt}_shieldswap_lod0.mesh"
        files.append((rel, tm.tobytes()))
        an, nn = f"{CUSTOM}/{tgt}_shieldswap_att.texture", f"{CUSTOM}/{tgt}_shieldswap_att_norm.texture"
        stage_tex(an, A, ahdr)
        stage_tex(nn, N, nhdr)
        e["lods"] = [(rel, far(e))]
        e["att"] = [(r[0], an, nn) + tuple(r[3:]) for r in e["att"]]
        touched.add(tgt)
        notes.append(f"shield swap: {tgt} <- {donor} ({len(dgs)} donor shields, {nh} own hidden)")

    # 5. new looks by weapon transplant (build_gunmen)
    for k, d in cwp.DONORS.items():
        de = E[d["model"].lower()]
        bg.GUNS[k] = dict(model=de["name"], mesh=de["lods"][0][0], group=d["group"],
                          **({"sec_group": d["sec_group"]} if d.get("sec_group") else {}),
                          **({"mount": d["mount"]} if d.get("mount") else {}))
    for n, (src, fac, gun) in BUILD.items():
        assert n not in E, n
        bg.TARGETS[n] = (E[src.lower()]["name"], fac, gun)
        r = bg.build(D, STAGE, n)
        for p_ in [r["mesh"]] + list(r["body"]) + list(r["att"]):
            if p_.startswith(CUSTOM + "/") and os.path.exists(os.path.join(STAGE, os.path.basename(p_))):
                files.append((p_, os.path.join(STAGE, os.path.basename(p_))))
        se = E[src.lower()]
        facs = ("commonwealth", "merc", "slave")
        new_entries.append({"name": n, "flag": se["flag"], "lods": [(r["mesh"], 6400)],
                            "tex": [(f, r["body"][0], r["body"][1], r["sprite"]) for f in facs],
                            "att": [(f, r["att"][0], r["att"][1], 0) for f in facs],
                            "mounts": [r["mount"]], "torch": se["torch"]})
        notes.append(f"built {n} from {src} + {gun}: mount {r['mount']['pskel']}/{r['mount']['sskel']}")

    # 6. mounted Greater Poland nobles from CRPFR (toolkit parser: the library file has no 'blank' entry)
    sys.path.insert(0, TKIT)
    from unittransfer import modeldb as tmdb
    from pathlib import Path
    lib = os.path.join(GAME, "UnitLibrary", "CRPFR", "data")
    le = tmdb.parse_text(Path(lib, "unit_models", "battle_models.modeldb").read_text(encoding=tmdb.ENCODING)).by_name()[GP[1]]
    lods = []
    for k, rel in enumerate(le.mesh_files()):
        rel = rel.replace("\\", "/")
        dst = f"{GP[4]}/{os.path.basename(rel)}"
        files.append((dst, os.path.join(lib, *rel.split("/"))))
        lods.append((dst, [121, 900, 2500, 6400][k] if k < 4 else 6400))
    ref, rider = E[GP[2]], E[GP[3]]
    new_entries.append({"name": GP[0], "flag": ref["flag"], "lods": lods,
                        "tex": [(r[0], r[1], r[2], rider["tex"][0][3]) for r in ref["tex"]],
                        "att": list(ref["att"]), "mounts": [dict(rider["mounts"][0])], "torch": ref["torch"]})
    notes.append(f"imported {GP[1]} as {GP[0]} ({len(lods)} LODs), textures of {GP[2]}, mount of {GP[3]}")

    # 7. Pospolite Ruszenie Mounted on the sword looks
    for k in range(4):
        se = E[f"{POSPO[0]}{k}"]
        n = f"{POSPO[1]}{k}"
        assert n not in E
        new_entries.append({"name": n, "flag": se["flag"], "lods": list(se["lods"]),
                            "tex": [(r[0], r[1], r[2], E[POSPO[2]]["tex"][0][3]) for r in se["tex"]],
                            "att": list(se["att"]), "mounts": [dict(SWORD_CAV)], "torch": se["torch"]})
    unit = "Polish Swordsmen of Empire mounted"
    pri = [x.strip() for x in edu_get(edu, unit, "stat_pri").split(",")]
    foot = [x.strip() for x in edu_get(edu, "Polish Swordsmen of Empire", "stat_pri").split(",")]
    pri[6:9] = foot[6:9]
    edu = edu_set(edu, unit, "stat_pri", ", ".join(pri))
    edu = edu_set(edu, unit, "stat_sec", NO_SEC)
    notes.append(f"{unit}: 4 sword looks on horseback, stat_pri {', '.join(pri[5:9])}, no secondary")

    for unit, (models, levels) in LOOKS.items():
        edu = set_look(edu, unit, models, levels)
        notes.append(f"look: {unit}: {edu_get(edu, unit, 'armour_ug_models')} @ {edu_get(edu, unit, 'armour_ug_levels')}")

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
    names = {x["name"].lower() for x in E3}
    for unit, (models, _l) in LOOKS.items():
        assert all(mm.lower() in names for mm in models), unit

    print("\n".join(notes))
    print(f"files: {len(files)}; modeldb +{len(new_entries)} entries, {len(touched)} edited")
    # staged copies for previews
    for rel_, data in files:
        if isinstance(data, bytes):
            open(os.path.join(STAGE, os.path.basename(rel_)), "wb").write(data)
    json.dump([f for f, _ in files], open(os.path.join(STAGE, "files.json"), "w"), indent=1)
    if not apply:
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
