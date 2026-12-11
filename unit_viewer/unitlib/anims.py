"""A model's animations, for the viewer's picker, out of the source's packs.

A modeldb entry names, per mount type, a primary and a secondary body
skeleton; each compiled skeleton (``animations/skeletons.dat``) fills some of
the engine's 687 slots with a ``pack.dat`` path. The picker lists the filled
slots by name (:mod:`unittransfer.skelslots`), and one animation is decoded
with the skeleton's bones (:func:`unittransfer.casanim.read_packed_bytes`) at
the skeleton's scale, as the game plays it (:func:`animpack.resolve_slot`).
"""
from __future__ import annotations

from typing import List, Optional

from unittransfer import animpack, casanim, skelslots

from .sources import Source


class AnimMissing(LookupError):
    pass


def _packs(src: Source):
    packs, _whose = animpack.packs_for(src.mod.data)
    return packs


def actions(src: Source, entry) -> dict:
    """``{"sets": [{mount, role, skeleton, scale, actions: [{slot, name, path}]}]}``"""
    packs = _packs(src)
    out: List[dict] = []
    seen = set()
    for a in entry.animations:
        for role, name in (("primary", a.primary_skeleton), ("secondary", a.secondary_skeleton)):
            if not name or (a.mount_type, name.lower()) in seen:
                continue
            seen.add((a.mount_type, name.lower()))
            sk = packs.skeleton(name) if packs is not None else None
            acts = []
            if sk is not None:
                for i, s in sk.filled():
                    acts.append({"slot": i, "name": skelslots.label(i), "path": s.path})
            out.append({"mount": a.mount_type, "role": role, "skeleton": name,
                        "found": sk is not None, "scale": sk.scale if sk else 1.0,
                        "actions": acts})
    return {"sets": out, "packs": packs is not None}


def animation(src: Source, skeleton: str, slot: int) -> dict:
    """One slot's animation as the viewer plays it (casanim's view)."""
    packs = _packs(src)
    sk = packs.skeleton(skeleton) if packs is not None else None
    if sk is None:
        raise AnimMissing(f"no skeleton {skeleton!r} in {src.name}'s animation packs")
    if not 0 <= slot < len(sk.slots) or sk.slots[slot] is None:
        raise AnimMissing(f"{skeleton} has nothing in slot {slot}")
    path = sk.slots[slot].path
    hit = packs.animation_for(path, sk.scale)
    if hit is None:
        raise AnimMissing(f"{path} is not in {src.name}'s pack.dat")
    data, rescale = hit
    anim = casanim.read_packed_bytes(data, path, sk.bone_table(), skeleton, rescale)
    view = anim.view()
    view["slot"], view["name"], view["path"] = slot, skelslots.label(slot), path
    view["stand_height"] = _stand_height(packs, sk, skeleton)
    return view


def _stand_height(packs, sk, skeleton: str) -> float:
    """The root's height at rest: frame 0 of the skeleton's first filled slot
    (stand_a_idle on a soldier). Meshes are modelled with the pelvis at the
    origin; animations carry it at standing height, feet on the ground."""
    for i, s in sk.filled():
        hit = packs.animation_for(s.path, sk.scale)
        if hit is None:
            continue
        try:
            a = casanim.read_packed_bytes(hit[0], s.path, sk.bone_table(), skeleton, hit[1])
        except Exception:
            continue
        root = next((t for t in a.tracks[1:] if t.parent == 0), None)
        if root is not None and root.pos_keys:
            return float(root.pivot[1] + root.pos[1])
        return 0.0
    return 0.0
