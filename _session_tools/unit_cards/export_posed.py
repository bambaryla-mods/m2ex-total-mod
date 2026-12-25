"""Posed .glb of a battle model, built on the GUI Toolkit's library.

Run with the toolkit's python (runtime/python.exe). Unlike the toolkit's own
/api/model/export it poses with PACK animations (animview.read) and hangs the
weapon skeletons on, so weapons sit in the hands.

    export_posed(mod, entry_name, faction, action, out, mount="none", gear="melee")

gear: "missile" -> shield slung on the back (if the model has a slung copy);
      "melee"   -> shield on the arm.
Primary weapon in hand, sidearms sheathed - chosen by skin weights (groups_for).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TK = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Medieval2-GUI-Toolkit")
sys.path.insert(0, str(TK))

from unittransfer import animview, casanim, factions, mesh, modelexport  # noqa: E402
from unittransfer.icons import IconCache  # noqa: E402

_ICONS = None


def icons():
    global _ICONS
    if _ICONS is None:
        d = Path(__file__).resolve().parent / "_icon_cache"
        d.mkdir(exist_ok=True)
        _ICONS = IconCache(d)
    return _ICONS


class ExportFail(Exception):
    pass


def group_bone(m, g):
    """The bone most of a group's skin weight goes to (lower case)."""
    from collections import Counter
    c = Counter()
    ids, w = m.bone_ids, m.weights
    for v in set(g.indices):
        if v * 4 + 2 < len(ids):
            b = ids[v * 4 + 2]
            c[m.bones[b].lower() if b < len(m.bones) else "?"] += w[v * 2] if v * 2 < len(w) else 1
            b = ids[v * 4 + 1]
            c[m.bones[b].lower() if b < len(m.bones) else "?"] += w[v * 2 + 1] if v * 2 + 1 < len(w) else 0
    return c.most_common(1)[0][0] if c else ""


def shield_in_hand(m, g):
    """Shield groups come as a pair of variant sets - one carried on the arm
    (weighted to a shield/hand bone the weapon skeleton moves) and one slung on
    the back (weighted to the torso). Which NAME is which differs between models,
    so it is read off the weights."""
    b = group_bone(m, g)
    return "shield" in b or "hand" in b or "elbow" in b or "weapon" in b


def groups_for(m, gear):
    """Which groups to draw. Group NAMES (primaryactive/secondaryactive/...)
    are not used the same way by every model (KoJ crossbowmen: secondaryactive
    is the sheathed sword, shieldactive the slung shield), so every choice is
    read off what the group is weighted to: in the hand, or on the body."""
    names = [g.name for g in m.groups]
    low = [n.lower() for n in names]
    inhand = {i: shield_in_hand(m, m.groups[i]) for i, n in enumerate(low)
              if n.startswith(("primary", "secondary", "shield"))}
    prim = [i for i, n in enumerate(low) if n.startswith("primary")]
    prim_hand = [i for i in prim if inhand[i]]
    drop = set(prim) - set(prim_hand) if prim_hand else set()
    # sidearms: the sheathed copy, never the drawn one
    drop |= {i for i, n in enumerate(low) if n.startswith("secondary") and inhand[i]}
    if gear == "missile" and prim_hand:
        # a body-bound "sidearm" that is a copy of the gun in hand (Legion handgunners: a second arquebus slung on
        # the back, its stock standing up by the head read as an axe - user 2026-12-11) is not shown
        ph = max(len(m.groups[i].indices) for i in prim_hand)
        drop |= {i for i, n in enumerate(low) if n.startswith("secondary") and not inhand[i]
                 and abs(len(m.groups[i].indices) - ph) <= 0.05 * ph}
    keep = [i for i in range(len(names)) if i not in drop]
    shields = [i for i in keep if names[i].lower().startswith("shield")]
    if shields:
        arm = [i for i in shields if shield_in_hand(m, m.groups[i])]
        back = [i for i in shields if i not in arm]
        # missile units sling the shield (when they have a slung copy);
        # melee units carry it on the arm (when they have an arm copy)
        drop = arm if (gear == "missile" and back) else back if arm else []
        keep = [i for i in keep if i not in drop]
    # groups sharing a type are variants the game picks one of per soldier:
    # draw one of each (the first), as the toolkit's "One of each part" does
    seen, one = set(), []
    for i in sorted(keep):
        t = names[i].lower()
        if t not in seen:
            seen.add(t)
            one.append(i)
    return one


def drop_slung(m, chosen):
    """missile portraits: triangles of a PRIMARY group bound wholly to the torso are slung kit (the Legion lines keep
    their back shield in the shooting group, Dale Elite Longbowmen's trick) - in an aiming pose they fill the card"""
    import array
    ids = m.bone_ids
    torso = {i for i, b in enumerate(m.bones) if b.lower() in ("bone_torso", "bone_abs")}
    arm = {i for i, b in enumerate(m.bones) if b.lower() in ("bone_lhand", "bone_lelbow", "bone_shield", "bone_shield01")}
    for gi in chosen:
        g = m.groups[gi]
        n = g.name.lower()
        # primary: slung kit on the torso; secondary (kept = the stowed copy): the shield taken up on the arm, which
        # an aiming pose swings in front of the face
        drop = torso if n.startswith("primary") else arm if n.startswith("secondary") else None
        if drop is None:
            continue
        idx = list(g.indices)
        keep = []
        for k in range(0, len(idx) - 2, 3):
            tri = idx[k:k + 3]
            if not all(v * 4 + 2 < len(ids) and ids[v * 4 + 2] in drop for v in tri):
                keep += tri
        if len(keep) != len(idx) and keep:
            g.indices = array.array(g.indices.typecode, keep)


def skin_png(mod, entry, faction):
    view = mesh.entry_view(entry, Path(mod.data), mod)
    skins = view.get("skins") or []
    s = next((x for x in skins if faction in [f.lower() for f in x.get("factions", [])]), None)
    s = s or next((x for x in skins if "merc" in [f.lower() for f in x.get("factions", [])]), None)
    s = s or (skins[0] if skins else None)
    if not s or not s.get("exists"):
        raise ExportFail(f"{entry.name}: no texture for {faction}")
    case, uscale = modelexport.texture_case(s)

    def png_of(rel):
        src = factions.read_path(mod, rel)
        if src is None or not src.is_file():
            return None
        return icons().png_bytes(src, 0, strict=True)

    main = png_of(s["rel"])
    att = png_of(s["attach"]) if case == "pair" and s.get("attach") else None
    if main is None:
        raise ExportFail(f"{entry.name}: texture {s['rel']} unreadable")
    return modelexport.glue(main, att), uscale, s["rel"]


def pick_set(entry, mount):
    sets = list(entry.animations)
    want = (mount or "none").lower()
    a = next((x for x in sets if (x.mount_type or "none").lower() == want), None)
    if a is None and want != "none":
        a = next((x for x in sets if (x.mount_type or "none").lower() != "none"), None)
    return a or (sets[0] if sets else None)


def find_action(mod, skeleton, actions):
    """First of ``actions`` (exact names, in preference order) the skeleton plays.
    Returns (row, name)."""
    view = animview.sets_view(mod.data, [{"primary": skeleton}])
    sk = (view.get("skeletons") or {}).get(skeleton.lower())
    if not sk:
        raise ExportFail(f"skeleton {skeleton} not in packs")
    rows = [r for r in sk["actions"] if r.get("playable")]
    by = {}
    for r in rows:
        by.setdefault(r["action"].lower(), r)
    for a in actions:
        if a.lower() in by:
            return by[a.lower()], a
    raise ExportFail(f"{skeleton}: none of {actions}")


def read_action(mod, skeleton, row, weapons):
    if row.get("rel"):
        try:
            return animview.read(mod.data, skeleton, rel=row["rel"], weapons=weapons, slot=row.get("slot"))
        except casanim.AnimError:
            if not row.get("path"):
                raise
    # the packed copy (also when a loose file the slot names will not parse)
    return animview.read(mod.data, skeleton, path=row.get("path", ""), weapons=weapons, slot=row.get("slot"))


def export_posed(mod, entry_name, faction, actions, out, mount="none", gear="melee"):
    db = mod.modeldb.by_name()
    entry = db.get(entry_name.lower())
    if entry is None:
        raise ExportFail(f"no modeldb entry {entry_name}")
    rels = entry.mesh_files()
    src = factions.read_path(mod, rels[0]) if rels else None
    if src is None or not src.is_file():
        raise ExportFail(f"{entry_name}: mesh missing")
    m = mesh.read_mesh(src)
    png, uscale, tex = skin_png(mod, entry, faction)
    aset = pick_set(entry, mount)
    if aset is None:
        raise ExportFail(f"{entry_name}: no skeleton set")
    skel = aset.primary_skeleton
    weapons = list(aset.pri_weapons)
    row, act = find_action(mod, skel, actions)
    anim = read_action(mod, skel, row, weapons)
    g = groups_for(m, gear)
    if gear == "missile":
        drop_slung(m, g)
    blob = modelexport.export_glb(m, name=entry.name, groups=g, skeleton=anim,
                                  animations=[(act, anim)], texture_png=png, uscale=uscale)
    Path(out).write_bytes(blob)
    return {"entry": entry.name, "skeleton": skel, "action": act, "slot": row.get("slot"),
            "texture": tex, "weapons": weapons, "weapon_report": getattr(anim, "weapons", [])}


def _qmat(q):
    x, y, z, w = q
    n = (x * x + y * y + z * z + w * w) ** 0.5 or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mv(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def carry_matrix(anim, t, offset):
    """Where a rider goes: the viewer's v3aCarry. Every rider point p becomes
    hub.R (p + offset) + hub.p, hub = the mount's bone under the scene root at
    ``t``. Returned as a row-major 4x4 in the glTF export's space (x mirrored)."""
    local = casanim.sample(anim, t)
    world = []
    for i, tr in enumerate(anim.tracks):
        R = _qmat(local[i]["rot"])
        p = list(local[i]["pos"])
        if 0 <= tr.parent < i:
            PR, Pp = world[tr.parent]
            d = _mv(PR, p)
            world.append((_mm(PR, R), [Pp[k] + d[k] for k in range(3)]))
        else:
            world.append((R, p))
    hub = next((i for i, tr in enumerate(anim.tracks) if tr.parent == 0), 0)
    R, P = world[hub]
    M = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]
    A = _mm(_mm(M, R), M)
    t_ = [a + b for a, b in zip(_mv(A, _mv(M, offset)), _mv(M, P))]
    return [A[0] + [t_[0]], A[1] + [t_[1]], A[2] + [t_[2]], [0, 0, 0, 1]]


def mixed_mount_row(mod, mount_type):
    """An M2EX mixed mount pool (``models { skeleton X; m1 m2 .. }``, no
    ``model`` line), which the toolkit's mounts_for skips: its first model."""
    text = (Path(mod.data) / "descr_mount.txt").read_text(encoding="utf-8", errors="replace")
    for block in re.split(r"\n(?=type\s)", text):
        first = block.split("\n", 1)[0].split(";")[0]
        if re.sub(r"^type\s+", "", first).strip().lower() != mount_type.lower():
            continue
        m = re.search(r"^models\s*\{(.*?)\}", block, re.M | re.S)
        if not m:
            return None
        lines = [l.split(";")[0].strip() for l in m.group(1).splitlines()]
        skel = next((l.split()[1] for l in lines if l.lower().startswith("skeleton") and len(l.split()) > 1), "")
        models = [w for l in lines if l and not l.lower().startswith("skeleton") for w in l.split()]
        if not models:
            return None
        cls = re.search(r"^class\s+(\S+)", block, re.M)
        db = mod.modeldb.by_name()
        entry = db.get(models[0].lower())
        if entry is None:
            return None
        if entry.animations and entry.animations[0].primary_skeleton:
            skel = entry.animations[0].primary_skeleton
        off = animview.rider_offset(block) or [0.0, 0.0, 0.0]
        return {"type": mount_type, "class": cls.group(1) if cls else "horse", "entry": entry.name,
                "skeleton": skel, "offset": off}
    return None


def export_mount(mod, rider_entry, mount_type, faction, actions, out, frac=0.0):
    """The rider's mount, posed with the first of ``actions`` its skeleton
    plays. Returns its facts incl. ``carry``: the matrix that seats the rider."""
    db = mod.modeldb.by_name()
    rider = db.get(rider_entry.lower())
    rows = animview.mounts_for(mod, rider, mount_type)["mounts"]
    row = next((r for r in rows if r["type"].lower() == mount_type.lower()), None)
    if row is None:
        row = mixed_mount_row(mod, mount_type)
    if row is None:
        raise ExportFail(f"mount {mount_type} not found for {rider_entry}")
    entry = db[row["entry"].lower()]
    src = factions.read_path(mod, entry.mesh_files()[0])
    if src is None or not src.is_file():
        raise ExportFail(f"mount {entry.name}: mesh missing")
    m = mesh.read_mesh(src)
    png, uscale, tex = skin_png(mod, entry, faction)
    skel = row["skeleton"] or (entry.animations[0].primary_skeleton if entry.animations else "")
    arow, act = find_action(mod, skel, actions)
    anim = read_action(mod, skel, arow, [])
    g = groups_for(m, "melee")
    Path(out).write_bytes(modelexport.export_glb(m, name=entry.name, groups=g, skeleton=anim,
                                                 animations=[(act, anim)], texture_png=png, uscale=uscale))
    t = frac * (anim.key_times[-1] if len(anim.key_times) else 0.0)
    return {"entry": entry.name, "skeleton": skel, "action": act, "offset": row["offset"],
            "class": row.get("class") or "horse",
            "texture": tex, "carry": carry_matrix(anim, t, row["offset"])}


if __name__ == "__main__":
    import json
    from unittransfer.mod import Mod
    mod = Mod(Path(__file__).resolve().parents[2])
    entry, faction, out, gear = sys.argv[1:5]
    acts = sys.argv[5].split(",")
    mount = sys.argv[6] if len(sys.argv) > 6 else "none"
    print(json.dumps(export_posed(mod, entry, faction, acts, out, mount, gear), default=str, indent=1))
