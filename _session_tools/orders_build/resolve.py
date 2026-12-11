"""Resolve the roster specs (roster.py) against the source mods and SS6.3 (2026-11-29)."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import medm_import as mi
from modeldb import parse
from orders_build import roster as RS

SD = mi.SD
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
RECIPES = {"musket", "halberd", "xbow", "bow", "bow_macesec", "twoh", "spear",
           "sword", "rider_lance", "rider_spear", "lance_pl"}           # round 2 (2026-11-29)
# primary skeleton patterns a slot's model must match (lower case, substring)
SKEL_OK = {
    "spear": ("spear", "pike"), "sword": ("sword", "mace", "axe"), "bow": ("bow",), "lcav": ("hr_",), "gun": ("arquebus", "musket", "handgun", "gun"),
    "knights": ("hr_",), "dism": ("sword", "mace", "axe"), "xbow": ("crossbow",), "twoh": ("2h",), "halb": ("halberd", "poleaxe"),
}
RECIPE_SLOT = {"musket": {"gun"}, "halberd": {"halb"}, "xbow": {"xbow"}, "bow": {"bow"}, "bow_macesec": {"bow"}, "twoh": {"twoh"},
               "spear": {"spear"}, "sword": {"sword", "dism"}, "rider_lance": {"lcav", "knights"}, "rider_spear": {"lcav"},
               "lance_pl": {"knights"}}
_ss = None


def ss_entries():
    global _ss
    if _ss is None:
        _ss = {e["name"].lower(): e for e in parse(open(MODDB, encoding="latin-1", newline="").read())[2]}
    return _ss


def exists(mod, rel):
    rel = rel.replace("\\", "/")
    return (mod != "SS6.3" and os.path.exists(os.path.join(mi.MODS, mod, "data", rel))) or os.path.exists(os.path.join(SD, rel))


def skel_of(spec):
    """(primary skeleton, mount type) of a non-conv spec."""
    if spec[0] in ("ss", "clone"):
        e = ss_entries()[spec[1].lower()]
    else:
        e = mi.first_entry(spec[1], spec[2])
    m = e["mounts"][0]
    p = m["pskel"]
    if p and p.lower() not in mi._skeletons():
        p = mi.SKEL_MAP.get(p, p)
    return p, m["type"]


def check_spec(order, slot, spec):
    """List of problems (empty = fine)."""
    bad = []
    k = spec[0]
    if k == "ss" or k == "clone":
        e = ss_entries().get(spec[1].lower())
        if e is None:
            return [f"no SS6.3 entry {spec[1]}"]
        if k == "ss" and not any(r[0] == "commonwealth" for r in e["tex"]):
            bad.append(f"{spec[1]}: no commonwealth row")
        if not exists("SS6.3", e["lods"][0][0]):
            bad.append(f"{spec[1]}: mesh missing")
        if k == "clone":
            c = spec[2]
            if not exists(c.get("mod", "SS6.3"), c["tex"]):
                bad.append(f"coat missing {c['tex']}")
    elif k == "imp":
        _, mod, entry, row, c = spec
        e = mi.first_entry(mod, entry)
        if e is None:
            return [f"{mod}: no entry {entry}"]
        if not exists(mod, e["lods"][0][0]):
            bad.append(f"{mod} {entry}: mesh missing")
        for q in e["mounts"]:
            for sk in (q["pskel"], q["sskel"]):
                if sk and sk.lower() not in mi._skeletons() and (mi.SKEL_MAP.get(sk) or "").lower() not in mi._skeletons():
                    bad.append(f"{mod} {entry}: skeleton {sk} unknown")
        if c:
            for key in ("tex", "att"):
                if c.get(key) and not exists(c.get("mod", "SS6.3"), c[key]):
                    bad.append(f"coat missing {c[key]}")
    elif k == "conv":
        if spec[1] not in RECIPES:
            bad.append(f"recipe {spec[1]} unknown")
        lv = spec[3] if len(spec) > 3 else 0
        bl = order["slots"].get(spec[2]) or order.get("bodies", {}).get(spec[2]) or []   # a slot or a body
        base = bl[lv] if lv < len(bl) else None
        if base is None or base[0] == "conv":
            bad.append(f"conv base slot {spec[2]} is missing or itself converted")
        if slot not in RECIPE_SLOT.get(spec[1], set()):
            bad.append(f"recipe {spec[1]} does not make a {slot}")
    else:
        bad.append(f"unknown spec kind {k}")
    if not bad and k != "conv":
        p, mt = skel_of(spec)
        want = SKEL_OK[slot]
        if not any(w in (p or "").lower() for w in want):
            bad.append(f"{spec[1] if k != 'imp' else spec[2]}: skeleton {p} does not fit {slot}")
        if (slot in ("lcav", "knights")) != (mt.lower() == "horse"):
            bad.append(f"mount type {mt} does not fit {slot}")
    return bad


def problems():
    out = []
    for o in RS.ALL:
        for key, specs in o.get("bodies", {}).items():       # bodies: any non-conv model (checked loosely)
            for s in specs:
                if s[0] == "conv":
                    out.append(f"{o['id']}.{key}: a body cannot be converted")
                elif s[0] == "imp" and mi.first_entry(s[1], s[2]) is None:
                    out.append(f"{o['id']}.{key}: {s[1]} has no {s[2]}")
                elif s[0] in ("ss", "clone") and s[1].lower() not in ss_entries():
                    out.append(f"{o['id']}.{key}: no SS6.3 entry {s[1]}")
        for key, (donor, cat, _hide) in o.get("shields", {}).items():
            if donor[1] not in o["slots"] and donor[1] not in o.get("bodies", {}):
                out.append(f"{o['id']}: shield donor {donor} unknown")
        for slot in RS.SLOT_IDS:
            specs = o["slots"].get(slot)
            if not specs:
                out.append(f"{o['id']}.{slot}: empty")
                continue
            for s in specs:
                out.extend(f"{o['id']}.{slot}: {p}" for p in check_spec(o, slot, s))
    return out


if __name__ == "__main__":
    ps = problems()
    print("\n".join(ps) if ps else "all 100 slots resolve")
