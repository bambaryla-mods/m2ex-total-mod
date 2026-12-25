"""Montesa's sergeants wear the order's old knights (om_montesa_dism_0, user 2026-12-14): its spear, bow, arquebus and
cavalry-spear swaps with the recipes of orders_build/convert.py. The old knights' crossbow swap stays as it is."""
import shutil
import sys

from wtw_orders.common import SS, STAGE, TOOLS, M, bg

BASE = "om_montesa_dism_0"
SWAPS = {"spear": "spear", "bow": "bow", "gun": "musket", "lcav": "rider_spear"}
CUSTOM = "unit_models/_Units/ss63_custom"


def build():
    """the four models into _stage/montesa; returns their modeldb entries (oc_montesa_<slot>, the old names)"""
    sys.path.append(str(TOOLS / "me_build"))
    import orders_build.common  # noqa: F401 - sets the paths of its imports
    from orders_build import convert as C
    from orders_build import shields as OS
    import guns_mesh
    E = {e["name"]: e for e in M.parse((SS / "unit_models/battle_models.modeldb").read_text("latin-1"))[2]}
    # the recipes' own donors went with the clean-ups: the same weapons from another order's swaps, and two donors still here
    ride = {"model": "oc_santiago_lcav", "group": "gun_1", "sec_group": "secondary_1"}
    for key, recipe, donor in (("ord_rider_spear", "rider_spear", ride), ("ord_bow", "bow", None), ("ord_spear", "spear", None)):
        d = {**(C.RECIPES[recipe][1] or {}), **(donor or {})}
        e = E[d["model"]]
        bg.GUNS[key] = {**d, "mesh": e["lods"][0][0], "mount": d.get("mount") or e["mounts"][0]}
    out = STAGE / "montesa"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    bg.TARGETS.clear()
    entries = []
    for slot, recipe in SWAPS.items():
        name = f"oc_montesa_{slot}"
        key, _, opts = C.RECIPES[recipe]
        bg.TARGETS[name] = (BASE, "commonwealth", key, opts)
        man = bg.build(str(SS), str(out), name)
        man["base"] = BASE
        if slot in ("gun", "bow"):
            f = out / f"{name}_lod0.mesh"
            m = guns_mesh.Mesh(str(f))
            if OS.strip_held(m):
                m.save(str(f))
        entries.append(C._entry(man, E))
    return entries
