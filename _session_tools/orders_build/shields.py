"""Knightly orders, shields area (round 2, user 2026-11-29): a held shield transplanted onto a tier body.
roster.py `shields`: {key: ((order, slot or body) of the donor, donor shield category, hide the body's own shield)}.
  - Red Cross sergeants: the spearmen take the knights' shield, their own hidden ('give them the knights' shield');
  - Hunters' Order: the pikemen body takes the Hunters' cavalry shield ('shorter spears and shields').
Each level model of the key -> os_<order>_<key>_<k> (mesh + attachment sheet copies under _Units/orders, 2x sheets),
built with regional_batch.shields.add_shield (held mode, no flag). Runs after models, before convert: the conversions
of that key start from the shielded body (models.names() answers with these names). apply(dry) / remove()."""
import os, re
import numpy as np
from orders_build.common import SD, MODDB, rd, wr, load_manifest, save_manifest
from orders_build import roster as RS, models as MD
import guns_mesh
import medm_import as mi
from modeldb import parse
from regional_batch import shields as SH
from regional_batch.models import strip_entries
from build_officer_flags_lib import save_tc

OUT = "unit_models/_Units/orders/shields"
# round 3 (user 2026-11-29): a shield in hand = shield-category groups (MEDM calls them 'kite') or shields baked into
# other groups, bound mainly to the shield-arm bones; slung ones (back bones) are decoration and stay
HELD_CAT = r"shield(active|passive)?\d*|kite|hild"   # round 4: MEDM's German 'Hild' (Schild) on Templar sergeants


def _companions(mesh, part, B, P):
    """round 4: the other pieces of a baked shield (the Oathkeepers' board has a 10-vertex back face, under the baked
    check's 12): islands of the same group bound to the shield arm whose centre lies inside the shield's box"""
    vs = sorted({i for t in part.tris for i in t})
    lo, hi = P[vs].min(0) - 0.05, P[vs].max(0) + 0.05
    have = {tuple(t) for t in part.tris}
    extra = []
    for g in mesh.groups:
        if g.cat != part.cat or len(g.tris) <= 1:
            continue
        for tris in SH._islands([tuple(t) for t in g.tris]):
            if have & set(tris):
                continue
            ws = sorted({i for t in tris for i in t})
            c = P[ws].mean(0)
            if np.isin(B[ws, 2], SH.SHIELD_BONES).mean() >= 0.8 and (lo <= c).all() and (c <= hi).all():
                extra += tris
    return extra


def held_parts(mesh):
    """the shields this mesh carries in hand (groups or baked pieces with .cat / .tris)"""
    B = np.asarray(mesh.bone_idx())
    P = mesh.positions().astype(np.float64)
    out = []
    for part in SH.all_shields(mesh, HELD_CAT):
        is_group = any(g is part for g in mesh.groups)
        if not is_group and re.fullmatch(HELD_CAT, part.cat, re.I):
            continue                                     # a piece of a shield group already listed whole ('kite')
        vs = sorted({i for t in part.tris for i in t})
        if len(part.tris) > 1 and np.isin(B[vs, 2], SH.SHIELD_BONES).mean() >= 0.5:
            if not is_group:
                part = SH._Part(part.cat, list(part.tris) + _companions(mesh, part, B, P))
            out.append(part)
    return out


def strip_held(mesh):
    """held shields out ('crossbowmen and twohanders and halberdiers shouldnt have shields'): a whole shield group is
    hidden (category renamed, one degenerate triangle - groups are never removed), a baked piece leaves its group.
    -> number of pieces removed"""
    parts = held_parts(mesh)
    for part in parts:
        g = next((g for g in mesh.groups if g is part), None)
        if g is None:                                    # baked inside other group(s) of that category
            drop = {tuple(t) for t in part.tris}         # (a piece may already have gone with another's companions)
            for g in [g for g in mesh.groups if g.cat == part.cat and drop & {tuple(t) for t in g.tris}]:
                keep = [t for t in g.tris if tuple(t) not in drop]
                if keep:
                    g.tris = keep
                else:
                    v0 = g.tris[0][0]
                    g.cat, g.tris = "no" + g.cat, [(v0, v0, v0)]
            continue
        v0 = g.tris[0][0]
        g.cat, g.tris = "no" + g.cat, [(v0, v0, v0)]
    return len(parts)


def far(e):
    """one LOD that reaches as far as the source's last one (lod0's own 121 m made the engine draw sprites - white
    blobs - beyond it, round 3)"""
    return max(d for _, d in e["lods"])


def strip_jobs(E):
    """[(order, slot, level k, model)] for the non-converted models of no-shield slots that hold a shield (the
    conversions are stripped by the convert area)"""
    n = MD.plan()["names"]
    out = []
    for o in RS.ALL:
        for slot in RS.pool_slots(o):
            if slot not in RS.NO_SHIELD or o["slots"][slot][0][0] == "conv":
                continue
            for k, m in enumerate(n[(o["id"], slot)]):
                out.append((o["id"], slot, k, m))
    return out


def jobs():
    """[(order, key, level k, target model, donor model, donor category, hide own)]"""
    n = MD.plan()["names"]
    out = []
    for o in RS.ALL:
        for key, (donor, cat, hide) in o.get("shields", {}).items():
            dn = n[donor][0]
            for k, target in enumerate(n[(o["id"], key)]):
                out.append((o["id"], key, k, target, dn, cat, hide))
    return out


def _hide_own(tm, n_before):
    """the body's own shield groups out (category renamed, one degenerate triangle) - the added shield lives in the body
    groups, at vertex indices >= n_before"""
    for g in tm.groups:
        if re.fullmatch(SH.SHIELD_RE, g.cat, re.I) and len(g.tris) > 1:
            g.cat = "no" + g.cat
            v0 = g.tris[0][0]
            g.tris = [(v0, v0, v0)]


def plan():
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    built = []
    for oid, key, k, target, donor, cat, hide in jobs():
        n0 = guns_mesh.Mesh(SH._p(E[target]["lods"][0][0])).N
        tm, (A, ah), (N, nh), _ = SH.add_shield(E, target, donor, cat, None, "held")
        if hide:
            _hide_own(tm, n0)
        name = f"os_{oid}_{key}_{k}"
        te = dict(E[target])
        arel, nrel = te["att"][0][1], te["att"][0][2]
        files = {f"{OUT}/{name}_lod0.mesh": tm, f"{OUT}/{name}_att.texture": (A, ah), f"{OUT}/{name}_att_norm.texture": (N, nh)}
        e = {"name": name, "flag": te["flag"], "lods": [(f"{OUT}/{name}_lod0.mesh", far(te))],
             "tex": list(te["tex"]),
             "att": [(f, f"{OUT}/{name}_att.texture" if d == arel else d, f"{OUT}/{name}_att_norm.texture" if nn == nrel else nn, s)
                     for f, d, nn, s in te["att"]],
             "mounts": te["mounts"], "torch": te["torch"]}
        built.append({"order": oid, "key": key, "name": name, "entry": e, "files": files})
    for oid, slot, k, target in strip_jobs(E):
        tm = guns_mesh.Mesh(SH._p(E[target]["lods"][0][0]))
        if not strip_held(tm):
            built.append({"order": oid, "key": slot, "name": target, "entry": None, "files": {}})   # kept as is
            continue
        te = dict(E[target])
        name = f"os_{oid}_{slot}_{k}"
        e = {"name": name, "flag": te["flag"], "lods": [(f"{OUT}/{name}_lod0.mesh", far(te))], "tex": list(te["tex"]),
             "att": list(te["att"]), "mounts": te["mounts"], "torch": te["torch"]}
        built.append({"order": oid, "key": slot, "name": name, "entry": e, "files": {f"{OUT}/{name}_lod0.mesh": tm}})
    return built


def apply(dry):
    B = plan()
    msg = f"{len(B)} shielded bodies: {', '.join(b['name'] for b in B)}"
    if dry:
        return msg + " (dry)"
    if load_manifest().get("shields"):
        remove()
    for b in B:
        for rel, obj in b["files"].items():
            p = os.path.join(SD, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if rel.endswith(".mesh"):
                obj.save(p)
            else:
                save_tc(p, obj[0], obj[1])
    tail_added = not rd(MODDB).endswith("\r\n")
    mi.install([b["entry"] for b in B if b["entry"]], {}, os.path.join(SD, "_backup_orders_2026-11-29", "shields"), False)
    M = load_manifest()
    names = {}
    for b in B:
        names.setdefault(f"{b['order']}|{b['key']}", []).append(b["name"])
    M["shields"] = {"names": names, "entries": [b["name"] for b in B if b["entry"]], "tail_added": tail_added,
                    "files": [rel for b in B for rel in b["files"]]}
    save_manifest(M)
    return msg + "; installed"


def remove():
    M = load_manifest()
    ms = M.get("shields")
    if not ms:
        return "nothing to remove"
    wr(MODDB, strip_entries(rd(MODDB), ms["entries"], ms.get("tail_added")))
    for rel in ms["files"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p)
    M.pop("shields")
    save_manifest(M)
    return f"removed {len(ms['entries'])} shielded bodies"
