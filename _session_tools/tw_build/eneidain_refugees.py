"""Eneidain Refugees (user 2026-12-07): variants of the Polish-Gondor Rifles man (gun_amroth_rifle, with the back hair
of amroth_back_hair.py) as elite Commonwealth refugee units, following the Elven / Orc Refugees of batch 2
(batch2_units.py, batch2_recruit.py, script/ss63/refugees.nut):
  Halberdiers   halberd (both grips) of Polonus Knight Halberdiers (cwp_knight_halberd)
  Archers       bow + sword of Polonus Knight Archers (cwp_knight_archers)
  Crossbowmen   crossbow + sword + scabbard of Order Crossbowmen (cwp_order_xbow; Polonus has no crossbow)
  Swordsmen     sword + heater shield of Polonus Knights (Polish_Knight, foot skeletons of Polonus Foot Knights)
  Lancers       lance, sword, heater shield of Polonus Knights, mounted
  Mounted Arquebusiers  rifle of Dragoons (d3_dragoons_new) + sword of Polonus Knights, mounted
Weapons replace the rifle in every primary group and the bayonet in the secondary group; shields go into the three
collar variants (3 heater designs, one per man), extras (scabbard) into the single sidebag group: no group is added.
Donor islands are packed into free texels of copies of the Amroth sheets. 5-array donors get tangents computed.
Units: Commonwealth-wide ELITE averages (cw_average; Eneidain are no CW school), 60 men / 30 cav, their own banner
held by the Amroth man (bearer_amroth_eneidain_refugee: black field, gold bend sinister, eagle + White Tree, a full
rectangle on the no-tail knightfit cloth; art from _session_tools/unit_models/eneidain_flag.py) as the only officer, limited pools (one per castle, one every 10 turns)
in every CW castle once the Commonwealth has bordered an Eneidain realm (event_counter REFUGEE_ENEIDAIN).
usage: python eneidain_refugees.py            stage models + previews (_stage_eneidain), print the EDU blocks
       python eneidain_refugees.py --apply    install models, units, text, placeholder cards, recruit lines
       python eneidain_refugees.py --remove   take everything out again
CASTLE_KEEP RERUN WIPES the recruit twins (like batch 2): rerun this with --apply after castle_keep.py."""
import os, re, sys, json, shutil
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
sys.path[:0] = [HERE, ST, os.path.join(ST, "unit_models"), os.path.join(ST, "me_build")]
import tw_common as tc
from m2mesh import Mesh
from modeldb import parse
import texio
import build_gunmen as bg
import headview
import ep_common as ep
import batch2_units as bu
import batch2_recruit as br
from batch2_polish import drop_models
from dec03 import bearers as B

mi = tc.mi
SD = tc.SD
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
OUT = "unit_models/_Units/ss63_eneidain"
STAGE = os.path.join(HERE, "_stage_eneidain")
BACKUP = os.path.join(SD, "_backup_eneidain_refugees_2026-12-07")
STATE = os.path.join(HERE, "eneidain_refugees.json")
BASE = "gun_amroth_rifle"
COUNTER = "REFUGEE_ENEIDAIN"

KN = "Polish_Knight"
SWORD = (KN, "sword primary_2")
SHIELDS = [(KN, f"heater teutonic knight_{k}") for k in (67, 68, 69)]
# model: pri / sec = [(donor, group)], shields -> the collar variants, extra -> sidebag, mount = donor whose skeletons
MODELS = {
    "ene_ref_m_halberd": dict(pri=[("cwp_knight_halberd", "gun_1")], sec=[("cwp_knight_halberd", "secondary_1")],
                              mount="cwp_knight_halberd"),
    "ene_ref_m_archer": dict(pri=[("cwp_knight_archers", "gun_1")], sec=[("cwp_knight_archers", "secondary_1")],
                             mount="cwp_knight_archers"),
    "ene_ref_m_xbow": dict(pri=[("cwp_order_xbow", "gun_1")], sec=[("cwp_order_xbow", "secondary_1")],
                           extra=[("cwp_order_xbow", "new_scabbard_1")], mount="cwp_order_xbow"),
    "ene_ref_m_sword": dict(pri=[SWORD], sec=None, shields=SHIELDS, mount="Dismounted_Polish_Knight"),
    "ene_ref_m_lancer": dict(pri=[(KN, "cav spear_76")], sec=[SWORD], shields=SHIELDS, mount=KN),
    # the dragoon's musket without its own pistol/rapier at the hip, + the knight's sheathed sword (lance group, hip part)
    "ene_ref_m_horse_gun": dict(pri=[("d3_dragoons_new", "mushket1", "hand"), (KN, "cav spear_76", "hip")], sec=[SWORD],
                                mount="d3_dragoons_new"),
}
HAND_BONES = {12, 16, 20}
SHIELD_HOSTS = ("collar1", "collar2", "collar3")
EXTRA_HOST = "kashelek_01"
BEARER_TAG, FLAG = "amroth", "eneidain_refugee"     # own banner (user 2026-12-07); was kingdom_poland
OLD_BEARERS = ["bearer_amroth_kingdom_poland"]      # earlier builds' bearer entries, dropped on remove
BEARER = f"bearer_{BEARER_TAG}_{FLAG}"

COST_INF = "3, 2250, 450, 100, 100, 2250, 4, 450"
COST_CAV = "3, 3000, 550, 100, 100, 3000, 4, 550"
# key, displayed noun, model, live EDU block it starts from, role (cw_tiers), men, shield kept
UNITS = [
    ("swordsmen", "Swordsmen", "ene_ref_m_sword", "Dismounted Polish Knights", "sword", 60, True),
    ("halberdiers", "Halberdiers", "ene_ref_m_halberd", "Polish Knight Halberdiers", "halberd", 60, False),
    ("archers", "Archers", "ene_ref_m_archer", "Polish Knight Archers", "bow", 60, False),
    ("crossbowmen", "Crossbowmen", "ene_ref_m_xbow", "Order Crossbowmen", "xbow", 60, False),
    ("lancers", "Lancers", "ene_ref_m_lancer", "Polish Knights", "cav", 30, True),
    ("mounted_arquebusiers", "Mounted Arquebusiers", "ene_ref_m_horse_gun", "Swordsmen of Empire mounted",
     "cav_missile", 30, False),
]
TYPES = [f"ene_ref_{u[0]}" for u in UNITS]
DROP_ATTR = bu.DROP_ATTR | {"knight"}


def p(rel):
    return os.path.join(SD, *rel.replace("\\", "/").split("/"))


def entries():
    return {e["name"].lower(): e for e in parse(tc.rd(MDB))[2]}


def row(rows, fac="commonwealth"):
    return next((r for r in rows if r[0] == fac), rows[0])


# ---------------------------------------------------------------------------------------------------------- models
def enc(v):
    """unit vectors -> the mesh's 4-byte form (z, y, x, 0), byte = (c + 1) * 127.5"""
    b = np.clip(np.round((v + 1) * 127.5), 0, 255).astype(np.uint8)
    return np.stack([b[:, 2], b[:, 1], b[:, 0], np.zeros(len(b), np.uint8)], 1)


def tangents(m, tris, vids):
    """arrays 5/6 for a 5-array donor: array 5 = -tangent (du), array 6 = bitangent (dv), Gram-Schmidt on the normal
    (convention measured on gun_amroth_rifle: stored vs geometric agree 0.67 / 0.999)"""
    P = m.positions().astype(float); UV = np.frombuffer(m.array(0), "<f4").reshape(-1, 2).astype(float)
    Nr = np.frombuffer(m.array(4), "u1").reshape(-1, 4)[:, :3].astype(float) / 127.5 - 1
    N = Nr[:, ::-1]
    T = np.zeros_like(P); Bt = np.zeros_like(P)
    for t in tris:
        a, b, c = P[list(t)]
        (u0, v0), (u1, v1), (u2, v2) = UV[list(t)]
        du1, dv1, du2, dv2 = u1 - u0, v1 - v0, u2 - u0, v2 - v0
        r = du1 * dv2 - du2 * dv1
        if abs(r) < 1e-12:
            continue
        e1, e2 = b - a, c - a
        T[list(t)] += (e1 * dv2 - e2 * dv1) / r
        Bt[list(t)] += (e2 * du1 - e1 * du2) / r
    out5, out6 = {}, {}
    for v in vids:
        n = N[v] / (np.linalg.norm(N[v]) + 1e-9)
        t = T[v] - n * (n @ T[v]); t = t / (np.linalg.norm(t) + 1e-9) if np.linalg.norm(t) > 1e-9 else np.array([1., 0, 0])
        bb = Bt[v] - n * (n @ Bt[v]) - t * (t @ Bt[v])
        bb = bb / np.linalg.norm(bb) if np.linalg.norm(bb) > 1e-9 else np.cross(n, t)
        out5[v] = enc(-t[None])[0].tobytes(); out6[v] = enc(bb[None])[0].tobytes()
    return out5, out6


def centroid(m, bone):
    """mean of the body vertices bound to `bone` that a drawn non-weapon group references (gun_amroth_rifle keeps the
    old pikes' vertices unreferenced in its buffer: bg.rhand_centroid counted them and put the hand 0.67 forward)"""
    Bi, P = m.bone_idx(), m.positions()
    used = {i for g in m.groups if len(g.tris) > 1 and not g.cat.lower().startswith(bg.WEAPON_CATS + ("no",))
            for t in g.tris for i in t}
    vs = [i for i in sorted(used) if Bi[i, 2] == bone]
    return P[vs].mean(0) if len(vs) > 20 else None


def free_spot(free, mask):
    """first (x, y) where `mask` fits into `free` (FFT overlap count)"""
    hits = fftconvolve((~free).astype(np.float32), mask[::-1, ::-1].astype(np.float32), mode="valid")
    ys, xs = np.nonzero(hits < 0.5)
    return (int(xs[0]), int(ys[0])) if len(xs) else None


def build_model(name, spec, E):
    te = E[BASE.lower()]
    tm = Mesh(p(te["lods"][0][0]))
    tex, att = row(te["tex"]), row(te["att"])
    T = {}
    for half, (dpath, npath) in ((1, att[1:3]), (0, tex[1:3])):
        dimg, hdr = texio.load(p(dpath)); nimg, nhdr = texio.load(p(npath))
        TUV = np.frombuffer(tm.array(0), "<f4").reshape(-1, 2)
        T[half] = dict(diff=dimg.convert("RGBA"), norm=nimg.convert("RGBA"), hdr=hdr, nhdr=nhdr, src=(dpath, npath),
                       used=False, free=bg.coverage(tm, TUV, half, *dimg.size))
    dR = {}                                                     # target - donor centroid per bone (hands, forearm)
    pieces = {"pri": spec["pri"], "sec": spec.get("sec") or [], "shield": spec.get("shields") or [],
              "extra": spec.get("extra") or []}
    donors = sorted({x[0] for v in pieces.values() for x in v})
    new_tris = {k: [] for k in pieces}
    for dn in donors:
        de = E[dn.lower()]
        sm = Mesh(p(de["lods"][0][0]))
        SB = sm.bone_idx(); SUV = np.frombuffer(sm.array(0), "<f4").reshape(-1, 2)
        shift = {}
        for bone, ref in ((12, 12), (20, 12), (16, 16), (15, 15)):
            a, b = centroid(tm, ref), centroid(sm, ref)
            if a is not None and b is not None:
                shift[bone] = (a - b).astype("<f4")
        dR[dn] = {k: np.round(v, 3).tolist() for k, v in shift.items()}
        groups = {}
        for role, lst in pieces.items():
            for d, gname, *filt in lst:
                if d != dn:
                    continue
                g = [g for g in sm.groups if g.name == gname]
                assert g, (name, dn, gname)
                tris = g[0].tris
                if filt:                          # "hand": only the held part, "hip": only the pelvis-bound part
                    keep = HAND_BONES if filt[0] == "hand" else {0}
                    tris = [t for t in tris if all(int(SB[i, 2]) in keep for i in t)]
                    assert tris, (name, dn, gname, filt)
                groups.setdefault(role, []).append(tris)
        moved = [t for lst in groups.values() for tris in lst for t in tris]
        need = sorted({i for t in moved for i in t})
        # donor sheets (diffuse + normal) per half
        S = {}
        for half, rows in ((0, de["tex"]), (1, de["att"])):
            if not rows:
                continue
            r = row(rows)
            S[half] = (texio.load(p(r[1]))[0].convert("RGBA"), texio.load(p(r[2]))[0].convert("RGBA"))
        rects = {0: [], 1: []}
        for t in moved:
            uv = SUV[list(t)]; half = int(uv[0, 0] >= 0.5)
            assert ((uv[:, 0] >= 0.5) == bool(half)).all(), (name, dn, "triangle straddles u=0.5")
            W, H = S[half][0].size
            x = (2 * uv[:, 0] - half) * W; y = uv[:, 1] * H
            rects[half].append([x.min(), y.min(), x.max(), y.max(), set(t)])
        PAD = 3; place = {}
        todo = [(h, r) for h in (0, 1) for r in bg.islands(rects[h])]
        for sh, r in sorted(todo, key=lambda hr: -(hr[1][3] - hr[1][1]) * (hr[1][2] - hr[1][0])):
            sdiff, snorm = S[sh]
            sx0, sy0 = int(np.floor(r[0])) - PAD, int(np.floor(r[1])) - PAD
            sx1, sy1 = int(np.ceil(r[2])) + PAD, int(np.ceil(r[3])) + PAD
            spot = None
            for s in (1.0, 0.75, 0.6, 0.5):
                w, h = int(np.ceil((sx1 - sx0) * s)), int(np.ceil((sy1 - sy0) * s))
                for th in (1, 0):
                    xy = free_spot(T[th]["free"], np.ones((h, w), bool))
                    if xy:
                        spot = (th, *xy); break
                if spot:
                    break
            assert spot, (name, dn, "no room for island", sx1 - sx0, sy1 - sy0)
            th, dx, dy = spot; tt = T[th]; tt["used"] = True
            tt["free"][dy:dy + h, dx:dx + w] = False
            piece = sdiff.crop((sx0, sy0, sx1, sy1))
            tt["diff"].paste(piece.resize((w, h), Image.LANCZOS) if s != 1.0 else piece, (dx, dy))
            bg.paste_norm(snorm, (sx0, sy0, sx1, sy1), sdiff.size, tt["norm"], (dx, dy), tt["diff"].size, s)
            if s != 1.0:
                print(f"  {name}: {dn} island {sx1 - sx0}x{sy1 - sy0} packed at {int(s * 100)}%")
            for v in r[4]:
                place[v] = (sh, sx0, sy0, th, dx, dy, s)
        t5 = tangents(sm, moved, need) if sm.narr == 5 else None
        arrays = [bytearray() for _ in range(tm.narr)]
        for v in need:
            parts = sm.vertex_bytes(v)
            if t5:
                parts = parts + [t5[0][v], t5[1][v]]
            u, vv = np.frombuffer(parts[0], "<f4")
            sh, sx0, sy0, th, dx, dy, s = place[v]
            SW, SH = S[sh][0].size; TW, TH = T[th]["diff"].size
            px, py = (2 * u - sh) * SW, vv * SH
            parts[0] = np.array([(th + (dx + (px - sx0) * s) / TW) / 2.0, (dy + (py - sy0) * s) / TH], "<f4").tobytes()
            b = int(SB[v, 2])
            if b in shift:
                parts[2] = (np.frombuffer(parts[2], "<f4") + shift[b]).astype("<f4").tobytes()
            for i in range(tm.narr):
                arrays[i] += parts[i]
        first = tm.append_vertices([bytes(x) for x in arrays], len(need))
        remap = {v: first + k for k, v in enumerate(need)}
        assert tm.N < 65536
        for role, lst in groups.items():
            for tris in lst:
                new_tris[role].append([tuple(remap[i] for i in t) for t in tris])

    def hide(g):
        g.cat = "no" + g.cat; v0 = g.tris[0][0]; g.tris = [(v0, v0, v0)]

    pri = [g for g in tm.groups if g.cat.lower().startswith("primaryactive")]
    sec = [g for g in tm.groups if g.cat.lower().startswith("secondaryactive")]
    assert len(pri) == 4 and len(sec) == 1, (len(pri), len(sec))
    pri_tris = [t for tris in new_tris["pri"] for t in tris]
    for k, g in enumerate(pri):
        g.cat, g.name, g.tris = "primaryactive0", f"primary_{k + 1}", pri_tris
    if new_tris["sec"]:
        sec[0].cat, sec[0].name, sec[0].tris = "secondaryactive0", "secondary_1", [t for x in new_tris["sec"] for t in x]
    else:
        hide(sec[0])
    if new_tris["shield"]:
        hosts = [g for g in tm.groups if g.name in SHIELD_HOSTS]
        assert len(hosts) == len(SHIELD_HOSTS)
        for k, g in enumerate(hosts):
            g.tris = list(g.tris) + new_tris["shield"][k % len(new_tris["shield"])]
    if new_tris["extra"]:
        host = [g for g in tm.groups if g.name == EXTRA_HOST]
        assert len(host) == 1
        host[0].tris = list(host[0].tris) + [t for x in new_tris["extra"] for t in x]
    me = E[spec["mount"].lower()]
    mount = {k: (list(v) if isinstance(v, list) else v) for k, v in me["mounts"][0].items()}
    return dict(tm=tm, T=T, tex=tex, att=att, mount=mount, shift=dR)


def write_model(name, r, root):
    """files under root (data or stage) at OUT/...; returns the modeldb entry"""
    out = os.path.join(root, *OUT.split("/"))
    os.makedirs(out, exist_ok=True)
    mesh = f"{OUT}/{name}_lod0.mesh"
    r["tm"].save(os.path.join(root, *mesh.split("/")))
    m2 = Mesh(os.path.join(root, *mesh.split("/")))
    assert m2.tobytes() == open(os.path.join(root, *mesh.split("/")), "rb").read()
    assert max(max(t) for g in m2.groups for t in g.tris) < m2.N
    paths = {}
    for th, key in ((0, "body"), (1, "att")):
        tt = r["T"][th]
        if tt["used"]:
            d, n = f"{OUT}/{name}_{key}_diff.texture", f"{OUT}/{name}_{key}_norm.texture"
            texio.save(os.path.join(root, *d.split("/")), tt["diff"], tt["hdr"])
            texio.save(os.path.join(root, *n.split("/")), tt["norm"], tt["nhdr"])
            paths[key] = (d, n)
        else:
            paths[key] = tt["src"]
    E = entries()
    te = E[BASE.lower()]
    return {"name": name, "flag": te["flag"], "lods": [(mesh, te["lods"][0][1])],
            "tex": [(f, paths["body"][0], paths["body"][1], s) for f, _, _, s in te["tex"]],
            "att": [(f, paths["att"][0], paths["att"][1], i) for f, _, _, i in te["att"]],
            "mounts": [r["mount"]], "torch": te["torch"]}


def preview(entry, root, out):
    """front/side/back of one soldier: primary (top) and secondary (bottom) weapon sets"""
    mesh = os.path.join(root, *entry["lods"][0][0].split("/"))
    body = os.path.join(root if entry["tex"][0][1].startswith(OUT) else SD, *entry["tex"][0][1].split("/"))
    att = os.path.join(root if entry["att"][0][1].startswith(OUT) else SD, *entry["att"][0][1].split("/"))
    m = Mesh(mesh)
    rows = []
    for mode in ("primary", "secondary"):
        seen, names = set(), []
        for g in m.groups:
            c = g.cat.lower()
            if len(g.tris) <= 1 or c.startswith("no") or c in seen:
                continue
            if c.startswith("primaryactive" if mode == "secondary" else "secondaryactive"):
                continue
            seen.add(c); names.append(g.name)
        f = out[:-4] + f"_{mode}.png"
        headview.render(mesh, body, att, names, f, box=(-1.3, -1.0, 1.3, 1.6), size=420)
        rows.append(Image.open(f))
    sheet = Image.new("RGB", (rows[0].width, rows[0].height * 2))
    for k, im in enumerate(rows):
        sheet.paste(im, (0, k * im.height))
    sheet.save(out)
    for mode in ("primary", "secondary"):
        os.remove(out[:-4] + f"_{mode}.png")


def models(apply):
    E = entries()
    root = SD if apply else STAGE
    out = []
    for name, spec in MODELS.items():
        r = build_model(name, spec, E)
        e = write_model(name, r, root)
        print(f"{name}: mount {r['mount']['pskel']}/{r['mount']['sskel']}, sheets "
              f"{'+'.join(k for k, i in (('body', 0), ('att', 1)) if r['T'][i]['used']) or 'own'}, shift {r['shift']}")
        if not apply:
            os.makedirs(STAGE, exist_ok=True)
            preview(e, root, os.path.join(STAGE, f"{name}.png"))
        out.append(e)
    B.BODIES[BEARER_TAG] = BASE
    B.OUT = OUT + "/bearers"
    out += B.build({BEARER_TAG: {(FLAG, False)}}, write=apply)
    return out


# ----------------------------------------------------------------------------------------------------------- units
def live_blocks():
    edu = tc.rd(EDU).replace("\r\n", "\n")
    out = {}
    for b in re.split(r"\n(?=type\s)", edu):
        m = re.match(r"type\s+(.+?)\s*$", b.split("\n")[0])
        if m:
            out[m.group(1)] = b.rstrip("\n")
    return out


def unit_block(key, noun, model, base, role, men, shield, blocks):
    b = "\n".join(l for l in blocks[base].split("\n")
                  if (l.split() or [""])[0] not in ("officer", "armour_ug_models", "armour_ug_levels")
                  and not l.strip().startswith(";"))
    typ = f"ene_ref_{key}"
    s = ep.cw_average(role, "elite")
    sw = ep.cw_average("sword", "elite")
    b = bu.set_key(b, "type", typ)
    b = bu.set_key(b, "dictionary", f"{typ}      ; Eneidain Refugee {noun} (tw_build/eneidain_refugees.py 2026-12-07)")
    sol = [x.strip() for x in bu.get_key(b, "soldier").split(",")]
    sol[0], sol[1] = model, str(men)
    b = bu.set_key(b, "soldier", ", ".join(sol))
    at = [a for a in tc.nums(bu.get_key(b, "attributes")) if a and a not in DROP_ATTR]
    b = bu.set_key(b, "attributes", ", ".join(at))
    b = bu.set_stats(b, s)
    arm = [x.strip() for x in bu.get_key(b, "stat_pri_armour").split(",")]
    if not shield:
        arm[2] = "0"
    arm[3] = "metal"                                    # the Amroth man wears mail (halberd/xbow donors say flesh)
    b = bu.set_key(b, "stat_pri_armour", ", ".join(arm))
    if role in ("bow", "xbow"):
        b = bu.set_key(b, "stat_sec", bu.SEC(round(sw["atk"] * 0.6), 3))
    if role == "cav_missile":
        b = bu.set_key(b, "stat_sec", bu.SEC(round(ep.cw_average("cav", "elite")["atk"] * 0.8), 6))
    b = bu.set_key(b, "stat_cost", COST_CAV if role.startswith("cav") else COST_INF)
    b = bu.set_key(b, "ownership", "commonwealth")
    lines = b.split("\n")
    si = next(i for i, l in enumerate(lines) if l.startswith("soldier"))
    lines.insert(si + 1, f"officer          {BEARER}")
    oi = next(i for i, l in enumerate(lines) if l.startswith("ownership"))
    lines[oi:oi] = ["armour_ug_levels 0", f"armour_ug_models {model}"]
    descr = (f"Eneidain Refugee {noun}. When the Eneidain realms broke apart, some of their best companies would not "
             f"serve the new lords and came to the Commonwealth instead. They keep their own harness and fight with "
             f"Commonwealth arms. Few in number, they come to any castle of the Commonwealth, and only once it has "
             f"bordered an Eneidain realm.")
    return typ, "\n".join(lines), [(typ, f"Eneidain Refugee {noun}"), (typ + "_descr", descr),
                                   (typ + "_descr_short", descr.split(". ")[0] + ".")]


def card_for(base, blocks):
    dic = tc.get(blocks[base], "dictionary").split(";")[0].strip()
    return (os.path.join(SD, "ui", "units", "commonwealth", f"#{dic}.tga"),
            os.path.join(SD, "ui", "unit_info", "commonwealth", f"{dic}_info.tga"))


def strip_units(edu, t):
    parts = re.split(r"(\r?\n)(?=type\s)", edu)
    edu = "".join(x for x in parts if not (re.match(r"type\s+(\S+)", x) and re.match(r"type\s+(\S+)", x).group(1) in TYPES))
    t = "".join(l for l in t.splitlines(True)
                if not (re.match(r"\{([^}]+)\}", l) and re.sub(r"_descr(_short)?$", "", re.match(r"\{([^}]+)\}", l).group(1)) in TYPES))
    return edu, t


def units(apply, state):
    blocks = live_blocks()
    built = [unit_block(*u, blocks) for u in UNITS]
    if not apply:
        for _, b, _ in built:
            print(b, "\n")
        return
    edu = tc.rd(EDU)
    t = open(TXT, encoding="utf-16", newline="").read()
    edu, t = strip_units(edu, t)
    nl = "\r\n" if "\r\n" in edu else "\n"
    edu = edu.rstrip("\r\n") + nl + nl + "".join(b.replace("\n", nl) + nl + nl for _, b, _ in built)
    t = t.rstrip("\r\n") + "\r\n" + "".join("{" + k + "}" + v + "\r\n" for _, _, tx in built for k, v in tx)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    cards = []
    for (typ, _, _), u in zip(built, UNITS):
        uc, ic = card_for(u[3], blocks)
        for src, dst in ((uc, os.path.join(SD, "ui", "units", "commonwealth", f"#{typ}.tga")),
                         (ic, os.path.join(SD, "ui", "unit_info", "commonwealth", f"{typ}_info.tga"))):
            if os.path.exists(src) and not bu.rendered(dst):
                shutil.copy2(src, dst)
            cards.append(dst)
    state["cards"] = cards


# --------------------------------------------------------------------------------------------------------- recruit
def recruit(apply, state):
    lines = [l for l in tc.rd(EDB).split("\n") if l not in set(state.get("edb", []))]
    req = f"requires factions {{ commonwealth, }} and event_counter {COUNTER} 1"
    br.RULES = [(t, dict(rule, requires=req)) for rule in (br.KEEP, br.CASTLE) for t in TYPES]
    out, added = br.plan(lines)
    print("recruit lines:", len(added))
    if apply:
        new = "\n".join(out)
        open(EDB, "w", encoding="latin-1", newline="").write(new)
        state["edb"] = added


# ------------------------------------------------------------------------------------------------------------ main
def backup():
    os.makedirs(BACKUP, exist_ok=True)
    for f in (MDB, EDU, TXT, EDB):
        dst = os.path.join(BACKUP, os.path.basename(f))
        if not os.path.exists(dst):
            shutil.copy2(f, dst)


def remove(state):
    drop_models(list(MODELS) + [BEARER] + OLD_BEARERS)
    edu, t = strip_units(tc.rd(EDU), open(TXT, encoding="utf-16", newline="").read())
    open(EDU, "w", encoding="latin-1", newline="").write(edu)
    open(TXT, "w", encoding="utf-16", newline="").write(t)
    if os.path.exists(TXT + ".strings.bin"):
        os.remove(TXT + ".strings.bin")
    drop = set(state.get("edb", []))
    lines = [l for l in tc.rd(EDB).split("\n") if l not in drop]
    new = "\n".join(lines)
    open(EDB, "w", encoding="latin-1", newline="").write(new)
    for c in state.get("cards", []):
        if os.path.exists(c):
            os.remove(c)


def main():
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if "--remove" in sys.argv:
        remove(state)
        os.remove(STATE)
        print("removed (model files under", OUT, "left on disk)")
        return
    apply = "--apply" in sys.argv
    if apply:
        backup()
        remove(state)
        state = {}
    es = models(apply)
    if apply:
        mi.install(es, {}, BACKUP, False)
    print("models:", [e["name"] for e in es], "" if apply else f"(staged in {STAGE})")
    units(apply, state)
    recruit(apply, state)
    if apply:
        json.dump(state, open(STATE, "w"), indent=0)
        print("applied")


if __name__ == "__main__":
    main()
