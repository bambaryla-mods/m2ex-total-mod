"""The knights (the orders' Warcraft footmen with the weapons of every slot), their banner carriers and horses, and the
special units: green Marines, Vanguard and Royal Guard for the Lazarites, Knights of Tyr and the Silver Hand for the Tau,
Paladins for the Eagle Watch."""
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import lazarus_units as U
import order_footmen as O
from wtw_orders import meshes as X
from wtw_orders import paint as P
from wtw_orders.common import DIR, LIB, ORDERS, STAGE, TOOLS, WARCRAFT, F, Mesh, bones, empty, group, lib_entries, texio, uv

# what a Lazarite footman wears (his library model holds the other kingdoms' gear too, hidden by see-through paint)
STORM = {"BODY1", "STORMhelm", "SHOULDERstorm", "shoulderSTORM", "SHIELDstorm", "CLOAK", "TABARD", "SWORD", "SWORD2",
         "STORMbanner", "STORMsigil"}
LEVELS = {"knights": (2, 3, 4), "dism": (2, 3, 4), "xbow": (1, 2, 3, 4), "twoh": (2, 3, 4), "halb": (1, 2, 3, 4)}
WEAPON = {"xbow": ["xbow"], "twoh": ["twoh1", "twoh2"], "halb": ["halb1", "halb2", "halbs1", "halbs2"], "knights": ["lance"]}


def footman(order, level):
    """the mesh, its shield's group, its sword groups, and the empty groups"""
    if order == "lazarus":
        m = Mesh(str(LIB / F.HUMAN / f"refit_warcraft_footman_{O.BODIES[level]}_lod0.mesh"))
        X.keep_only(m, STORM)
    else:
        m = Mesh(str(LIB / O.OUT / f"{order}_{level}_lod0.mesh"))
    on = [g for g in m.groups if len(g.tris) > 1]
    shield = [g for g in on if "shield" in g.cat.lower()]
    assert len(shield) == 1, (order, level)
    return m, shield[0], [g for g in on if g.name.startswith("SWORD")], [g for g in m.groups if len(g.tris) == 1]


def ride_cape(path):
    """the footmen's cape hangs to the calves: down the rider's back instead (unit_models/wtw_capes.py)"""
    sys.path.append(str(TOOLS.parents[1] / "Medieval2-GUI-Toolkit"))
    import wtw_grips
    from unittransfer import mesh
    m = mesh.read_mesh(path, layout=True)
    wtw_grips.GRIPS["rider"] = [{"cape": "rider"}]
    wtw_grips.apply(m, "rider")
    mesh.write_mesh(m, path)


def knight(order, level, slot):
    m, shield, swords, free = footman(order, level)
    shield.cat = "shield0"
    new = [X.give(m, k) for k in WEAPON.get(slot, [])]
    if slot in ("xbow", "twoh", "halb"):
        empty(shield)
        free.append(shield)
    if slot in ("xbow", "knights"):
        for i, g in enumerate(swords):
            g.cat, g.name = "secondaryactive0", f"secondary_{i + 1}"
    elif slot in ("twoh", "halb"):
        for g in swords:
            empty(g)
            free.append(g)
    cats = {"halb": ["primaryactive0", "primaryactive1", "secondaryactive0", "secondaryactive1"]}.get(slot, ["primaryactive0"] * 2)
    for i, (cat, t) in enumerate(zip(cats, new)):
        X.use(free.pop(), cat, f"{cat[:-7]}_{i + 1}", t)
    for i, g in enumerate(free):
        empty(g, f"no{i}")
    return m


def build(orders=ORDERS):
    for o in orders:
        for slot, levels in LEVELS.items():
            for k in levels:
                out = STAGE / f"{o}_{slot}_{k}.mesh"
                knight(o, k, slot).save(str(out))
                if slot == "knights" and k == 4:
                    ride_cape(out)
        for k in (1, 3):
            src = LIB / (F.OUT + f"footmen_lazarus_{k}_body.texture" if o == "lazarus" else O.OUT + f"{o}_{k}_body.texture")
            shutil.copy2(src, STAGE / f"{o}_{k}_body.texture")
        P.arms(o)
    for k in (1, 3):
        shutil.copy2(LIB / O.OUT / f"orders_{k}_normal.texture", STAGE / f"orders_{k}_normal.texture")
        shutil.copy2(LIB / F.OUT / f"footmen_lazarus_{k}_normal.texture", STAGE / f"lazarus_{k}_normal.texture")
