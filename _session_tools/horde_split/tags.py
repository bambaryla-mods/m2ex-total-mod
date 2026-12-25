"""Role tags for family units (spec: Tags). tags.json = Claude's per-role table with the user's armour rulings; it
beats the guesses (tag_prefill.py applies ruled() last, so a later `tag_prefill.py --apply` keeps it) and the user's
own picks in the viewer still win. apply() writes the table into the viewer's guesses file now, keeping each unit's
previous entry in the manifest; remove() puts those entries back (only these units)."""
import os, json
from . import common as C

JSON = os.path.join(C.HERE, "tags.json")
TOOLKIT = os.path.join(os.path.dirname(C.SS), "Medieval2-GUI-Toolkit")
OUT = os.path.join(TOOLKIT, "config", "tag_prefill.json")
GROUPS = ("social", "kind", "level", "armour", "helmet", "homeland", "species", "nation")


def table():
    """{type: {group: value}}"""
    with open(JSON, encoding="utf-8") as fh:
        d = json.load(fh)
    roles = d["_roles"]
    out = {}
    for t, (role, armour, helmet, homeland, nation) in d["units"].items():
        social, kind, level = roles[role]
        species = "undead" if role.startswith("dead_") else "beastmen"
        out[t] = dict(social=social, kind=kind, level=level, armour=armour, helmet=helmet, homeland=homeland,
                      species=species, nation=nation)
    return out


def ruled(units):
    """guesses {type lower: tags} with the table's units set (their upgrade-level guesses dropped: the viewer steps
    the ladder up from the ruled armour)"""
    out = dict(units)
    for t, tags in table().items():
        out[t.lower()] = dict(tags)
    return out


def _load():
    with open(OUT, encoding="utf-8") as fh:
        return json.load(fh)


def _save(doc):
    tmp = OUT + ".tmp_hs"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False, sort_keys=True)
    os.replace(tmp, OUT)


def apply(dry=False):
    doc = _load()
    new = ruled(doc["units"])
    keys = [t.lower() for t in table()]
    changed = [k for k in keys if doc["units"].get(k) != new[k] or k in doc["unsure"]]
    if dry:
        return f"tags: would set {len(changed)} of {len(keys)} units in {OUT}"
    man = C.load_manifest()
    prev = man.setdefault("tags_prev", {})
    for k in keys:
        if k not in prev:
            prev[k] = {"units": doc["units"].get(k), "unsure": doc["unsure"].get(k)}
    doc["units"] = new
    for k in keys:
        doc["unsure"].pop(k, None)
    _save(doc)
    C.save_manifest(man)
    return f"tags: set {len(changed)} units"


def remove():
    man = C.load_manifest()
    prev = man.pop("tags_prev", {})
    doc = _load()
    for k, p in prev.items():
        for part in ("units", "unsure"):
            if p[part] is None:
                doc[part].pop(k, None)
            else:
                doc[part][k] = p[part]
    _save(doc)
    C.save_manifest(man)
    return f"tags: restored {len(prev)} units"
