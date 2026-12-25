"""Province -> new faction (areas.json), built once from areas_draft.json (province centroids on map_regions.tga,
2026-12-11) by the family rule of the approved map; areas.json is the single source afterwards.
usage: python -m horde_split.areas --build"""
import os, re, sys, json, collections
from . import common as C

AREAS = os.path.join(C.HERE, "areas.json")
DRAFT = os.path.join(C.HERE, "areas_draft.json")
H = 987                                   # map_regions.tga height (draft y is flipped)
EGYPT = {"Gaza", "Alexandria", "Damietta", "Cairo", "Luxor", "Tobruk"}
MOVES = {"Nicosia_Province": "ratswarm"}  # strays tidied by hand (Cyprus sits off Anatolia, not in Middle-earth)


def family(p):
    x, y, n = p["x"], H - 1 - p["y"], p["r"][:-len("_Province")]
    if p["o"] == "forest":
        if x < 420:                       # the Americas (drawn rotated: small x = north, small y = east)
            if x >= 284:
                return "marshkin"
            return "lizards" if y < 430 else "saurians"
        if y > 440:
            return "forest"               # Middle-earth forests (+ Bengal)
        return "ratclans" if x < 700 else "ratswarm"
    if x < 420:
        return "deadelves"
    if y > 740:
        return "drowned"
    if n in EGYPT or (x < 900 and y < 560):
        return "undead"
    if x > 1590 and y < 460:
        return "cairndead"
    if x > 1440:
        return "ironbound"
    if x < 1050:
        return "marshknights"
    return "undead"


def build():
    d = json.load(open(DRAFT, encoding="utf-8"))
    out = {p["r"]: MOVES.get(p["r"], family(p)) for p in d}
    json.dump(dict(sorted(out.items())), open(AREAS, "w", encoding="utf-8"), indent=0)
    return out


def load():
    with open(AREAS, encoding="utf-8") as fh:
        return json.load(fh)


def strat_path(pre_split=True):
    """descr_strat before the split (the backup once strat.apply ran)."""
    live = os.path.join(C.STRAT_DIR, "descr_strat.txt")
    bak = os.path.join(C.BACKUP, os.path.relpath(live, C.SS))
    return bak if pre_split and os.path.exists(bak) else live


def owners(path):
    """region -> owner faction, from the settlement blocks (first owner wins)."""
    out, f = {}, None
    for l in C.rd(path).splitlines():
        m = re.match(r"faction\s+(\w+)", l)
        if m:
            f = m.group(1)
        m = re.match(r"\s*region\s+(\S+)", l)
        if m and f:
            out.setdefault(m.group(1), f)
    return out


def old_owner():
    return owners(strat_path(True))


if __name__ == "__main__":
    if "--build" in sys.argv:
        print(collections.Counter(build().values()))
