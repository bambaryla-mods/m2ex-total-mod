"""Knightly orders, models area (2026-11-29): the R/S model specs of roster.py as SS6.3 modeldb entries.
  ss     -> used as it is (nothing installed)
  clone  -> om_<order>_<slot>_<k>: a copy of the SS6.3 entry with the coat's body sheet on every row
  imp    -> om_<order>_<slot>_<k>: medm_import of the source entry (rows commonwealth/slave/merc from the given faction
            row), the coat's body (and attachment) sheet on every row
Files go under data/unit_models/_Units/orders (sprites under unit_sprites/orders). apply(dry) / remove()."""
import os, re, copy
from orders_build.common import SD, BK, MODDB, DEST, FACS, rd, wr, load_manifest, save_manifest
from orders_build import roster as RS
import medm_import as mi
from modeldb import parse
from regional_batch.models import strip_entries, _fix_dds


def model_name(order_id, slot, k):
    return f"om_{order_id}_{slot}_{k}"


def _coat_path(coat, key, files, warnings):
    """SS6.3-relative path of the coat's sheet, copying it in when it lives in another mod."""
    p = coat.get(key)
    if not p:
        return None
    mod = coat.get("mod", "SS6.3")
    if mod == "SS6.3":
        assert os.path.exists(os.path.join(SD, p)), p
        return p
    return mi._remap(mod, p, DEST, files, warnings)


def _apply_coat(e, coat, files, warnings):
    if not coat:
        return e
    tex = _coat_path(coat, "tex", files, warnings)
    att = _coat_path(coat, "att", files, warnings)
    e["tex"] = [(f, tex, n, s) for f, _t, n, s in e["tex"]]
    if att and e["att"]:
        e["att"] = [(f, att, n, z) for f, _a, n, z in e["att"]]
    return e


def _clone(entry, new, coat, files, warnings):
    E = {x["name"].lower(): x for x in parse(rd(MODDB))[2]}
    src = E[entry.lower()]
    row = next((r for r in src["tex"] if r[0] == "commonwealth"), src["tex"][0])
    want = (coat or {}).get("att_row", "commonwealth")       # e.g. "slave": the rebels' neutral shields
    arow = next((r for r in src["att"] if r[0] == want), None) or next((r for r in src["att"] if r[0] == "commonwealth"),
                                                                      src["att"][0] if src["att"] else None)
    e = {"name": new, "flag": src["flag"], "lods": list(src["lods"]),
         "tex": [(f, row[1], row[2], row[3]) for f in FACS],
         "att": [(f, arow[1], arow[2], arow[3]) for f in FACS] if arow else [],
         "mounts": copy.deepcopy(src["mounts"]), "torch": src["torch"]}
    return _apply_coat(e, coat, files, warnings)


def plan():
    """{'entries': [...], 'files': {src: dst}, 'warnings': [...], 'names': {(order, slot): [model names]}}"""
    entries, files, warnings, names = [], {}, [], {}
    for o in RS.ALL:                                  # orders + unit sets (Oathkeepers, round 2)
        keys = [(slot, o["slots"][slot]) for slot in RS.SLOT_IDS] + list(o.get("bodies", {}).items())   # + tier bodies
        for slot, specs in keys:
            out = []
            for k, spec in enumerate(specs):
                kind = spec[0]
                if kind == "conv":
                    continue
                if kind == "ss":
                    out.append(spec[1])
                    continue
                new = model_name(o["id"], slot, k)
                if kind == "clone":
                    e = _clone(spec[1], new, spec[2], files, warnings)
                else:
                    _, mod, entry, row, coat = spec
                    e = mi.import_model(mod, entry, row, new, FACS, DEST, files, warnings)
                    e = _apply_coat(e, coat, files, warnings)
                entries.append(e)
                out.append(new)
            names[(o["id"], slot)] = out
    # drop copies nothing refers to any more (a coat replaced the source's own sheet)
    used = set()
    for e in entries:
        used |= {p.lower() for p, _ in e["lods"]}
        for r in e["tex"]:
            used |= {(r[1] or "").lower(), (r[2] or "").lower(), (r[3] or "").lower()}
        for r in e["att"]:
            used |= {(r[1] or "").lower(), (r[2] or "").lower()}
    files = {s: d for s, d in files.items() if d.lower() in used or d.lower().endswith(".spr")}
    return {"entries": entries, "files": files, "warnings": warnings, "names": names}


def names():
    """(order, slot or body) -> model names of the R/S levels (what the units area puts in armour_ug_models); a key
    the shields area re-built (round 2: a shield added) answers with its shielded models"""
    n = plan()["names"]
    for k, v in load_manifest().get("shields", {}).get("names", {}).items():
        oid, key = k.split("|")
        n[(oid, key)] = list(v)
    return n


def apply(dry):
    P = plan()
    have = {e["name"].lower() for e in parse(rd(MODDB))[2]}
    new = [e for e in P["entries"] if e["name"].lower() not in have]
    msg = f"entries {len(P['entries'])} ({len(new)} new), files {len(P['files'])}, warnings {len(P['warnings'])}"
    if dry or not new:
        return msg + ("".join("\n   " + w for w in P["warnings"][:30]) if dry else " (nothing to do)")
    tail_added = not rd(MODDB).endswith("\r\n")
    count = mi.install(new, P["files"], os.path.join(BK, "models"), False)
    log = []
    for dst in P["files"].values():
        _fix_dds(os.path.join(SD, dst), log)
    M = load_manifest()
    mm = M.setdefault("models", {"names": [], "files": []})
    mm.setdefault("tail_added", tail_added)
    mm["names"] = sorted(set(mm["names"]) | {e["name"] for e in new})
    mm["files"] = sorted(set(mm["files"]) | set(P["files"].values()))
    save_manifest(M)
    return msg + f"; modeldb now {count}; {len(log)} dds headers fixed"


def remove():
    M = load_manifest()
    mm = M.get("models")
    if not mm:
        return "nothing to remove"
    t = rd(MODDB)
    wr(MODDB, strip_entries(t, mm["names"], mm.get("tail_added")))
    gone = 0
    shared = set()                      # files another area (convert) still lists are left alone
    for a, v in M.items():
        if a != "models":
            shared |= set(v.get("files", []))
    for rel in mm["files"]:
        p = os.path.join(SD, rel)
        if rel not in shared and os.path.exists(p):
            os.remove(p); gone += 1
    M.pop("models")
    save_manifest(M)
    return f"removed {len(mm['names'])} entries, {gone} files"
