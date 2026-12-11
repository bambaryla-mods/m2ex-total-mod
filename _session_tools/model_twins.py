"""Which unit models share a body, for the unit viewer's tags.

User 2026-12-08: "all hunters' order units share the same base model/textureset, they just differ in weapons.
Polonus Pospolite Ruszenie are all mostly the same models. So i end up setting up the same relations over and over".

Two models are twins when their first-LOD meshes hold the same body and they share a body texture. The body = the
vertices that sample the BODY sheet (u < 0.5, the texture rule of the editing-unit-models skill): weapons and
shields sit on the attachment sheet and do not count. On the user's own picks of 2026-12-08, models with the same
body had the same helmet 96% of the time and the same armour 88% (the rest were neighbouring values for one
identical body); with the same texture alone it was 86% and 79%, with 90% of the vertices shared 92% and 84%.

The viewer (unitlib/tags.py shared_guesses) shows what the user picked on one unit as the guess on every unit with
that body. Run again after models change: a new model has no twin until then.

usage: python model_twins.py            count the bodies, write nothing
       python model_twins.py --apply    write <viewer>/config/model_twins.json and docs/SAME_BODY_UNITS.md (the
                                        units that share a body, for the user to read)
"""
import datetime, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "unit_models")]    # (the toolkit's python does not add the script's folder)
MOD = os.path.dirname(HERE)
DATA = os.path.join(MOD, "data")
TOOLKIT = os.path.join(os.path.dirname(MOD), "Medieval2-GUI-Toolkit")
OUT = os.path.join(TOOLKIT, "config", "model_twins.json")
REPORT = os.path.join(MOD, "docs", "SAME_BODY_UNITS.md")
CACHE = os.path.join(HERE, "model_twins_cache.json")      # {mesh path|size|mtime: body hash}: 2700 meshes = 2 minutes


def body_hash(uv, pos, groups):
    """one hash of the body: the vertices on the body sheet that a triangle uses, whatever group they are in.
    ``uv`` (N, 2) and ``pos`` (N, 3) = the mesh's vertex arrays, ``groups`` = the triangles [(a, b, c)] of every
    group. The order of groups and vertices does not count; "" = no body."""
    import numpy as np
    # a group emptied to one degenerate triangle is dropped equipment. A part hidden by collapsing its triangles
    # in place still counts: the halberd and pike Hunters hide a strap the others show and are the same body.
    used = [np.array(tris, dtype=np.int64).ravel() for tris in groups if len(tris) > 1]
    idx = np.unique(np.concatenate(used)) if used else np.zeros(0, np.int64)
    idx = idx[idx < len(uv)]
    idx = idx[uv[idx, 0] < 0.5]
    if not len(idx):
        return ""
    rows = np.concatenate([np.round(pos[idx], 3), np.round(uv[idx], 3)], axis=1).astype("<f4") + 0.0   # no -0.0
    rows = np.unique(rows, axis=0)
    return hashlib.md5(rows.tobytes()).hexdigest()[:16]


def signature(path):
    """the body hash of a .mesh file"""
    import numpy as np
    import m2mesh
    m = m2mesh.Mesh(path)
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2)
    return body_hash(uv, m.positions(), [g.tris for g in m.groups])


def twins(models):
    """{model: body id} for the models that share a body with another one. ``models`` = {model: (its body
    textures, its body hash)}. Twins = the same hash and a body texture in common."""
    by_sig = {}
    for name, (textures, body) in models.items():
        if body and textures:
            by_sig.setdefault(body, []).append(name)
    out = {}
    for sig, names in by_sig.items():
        parent = {n: n for n in names}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        owner = {}
        for n in sorted(names):
            for t in models[n][0]:
                if t in owner:
                    parent[find(n)] = find(owner[t])
                else:
                    owner[t] = n
        groups = {}
        for n in names:
            groups.setdefault(find(n), []).append(n)
        for members in groups.values():
            if len(members) > 1:
                shared = sorted(set.intersection(*[set(models[n][0]) for n in members]) or
                                set.union(*[set(models[n][0]) for n in members]))
                body = "b" + hashlib.md5((sig + "|" + shared[0]).encode("utf-8")).hexdigest()[:10]
                for n in members:
                    out[n] = body
    return out


def families(twin, runs, skip=()):
    """[((unit type, ...), number of bodies they share)], most units first: the units that share a body on some
    armour level. ``runs`` = {unit type (lower): its armour-level models}, ``skip`` = unit types left out. The
    same units sharing several bodies (one per armour level) are one family."""
    users = {}
    for type_, levels in runs.items():
        if type_ in skip:
            continue
        for run in levels:
            body = twin.get(run["model"].lower())
            if body:
                users.setdefault(body, set()).add(type_)
    count = {}
    for units in users.values():
        if len(units) > 1:
            key = tuple(sorted(units))
            count[key] = count.get(key, 0) + 1
    return sorted(count.items(), key=lambda kv: (-len(kv[0]), kv[0]))


def report(fams, names):
    """the families as a page for the user. ``names`` = {unit type (lower): display name}"""
    units = {t for group, _n in fams for t in group}
    out = ["# Units that share a body", "",
           "Written by `_session_tools/model_twins.py --apply`. Units in one group use the same body with other "
           "weapons (identical body mesh and a shared body texture) on at least one armour level, so the unit viewer "
           "shows what you pick on one of them as the guess on the others: armour and helmet for the levels with "
           "that body; class, training kind, homeland and nation when it is their first level.", "",
           "%d groups, %d units. \"x N levels\" = the same units share N different bodies (one per armour level)."
           % (len(fams), len(units)), ""]
    size = None
    for group, bodies in fams:
        if len(group) != size:
            size = len(group)
            out += ["## %d units" % size, ""]
        label = ", ".join(names.get(t) or t for t in group)
        out.append("- %s%s" % (label, " (x %d levels)" % bodies if bodies > 1 else ""))
    return "\n".join(out) + "\n"


def _live_report(twin):
    """the report for the installed mod: units marked for deletion or never obtainable are left out"""
    import tag_prefill as P
    from tier_rebalance import table as T
    rows = {t.lower(): r for t, r in T.build_live().items()}
    skip = {t for t, r in rows.items() if r.get("skip") in ("marked", "never")}
    names = {t: r.get("name") for t, r in rows.items()}
    return report(families(twin, P._runs(), skip), names)


def _entries():
    import modeldb
    with open(os.path.join(DATA, "unit_models", "battle_models.modeldb"), encoding="latin-1") as f:
        _count, _span, entries = modeldb.parse(f.read())
    first = {}
    for e in entries:                                     # the game uses the FIRST definition of a name
        first.setdefault(e["name"].lower(), e)
    return first


def build(log=None):
    """({model lower: body id}, the number of meshes that could not be read)"""
    try:
        with open(CACHE, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    models, used, unread = {}, {}, 0
    for name, e in sorted(_entries().items()):
        if not e["lods"] or not e["tex"]:
            continue
        rel = e["lods"][0][0].replace("\\", "/").lower()
        path = os.path.join(DATA, rel)
        try:
            st = os.stat(path)
        except OSError:
            continue
        key = "%s|%d|%d" % (rel, st.st_size, st.st_mtime_ns)
        if key not in cache:
            try:
                cache[key] = signature(path)
            except Exception:                             # a mesh the strict reader cannot take: no twin
                cache[key] = None
            if log and len(used) % 300 == 0:
                log("  reading meshes: %d" % len(used))
        used[key] = cache[key]
        unread += cache[key] is None
        textures = sorted({x[1].replace("\\", "/").lower() for x in e["tex"] if x[1]})
        models[name] = (textures, cache[key] or "")
    with open(CACHE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(used, f)
    os.replace(CACHE + ".tmp", CACHE)
    return twins(models), unread


def main(argv):
    twin, unread = build(log=print)
    bodies = {}
    for m, b in twin.items():
        bodies.setdefault(b, []).append(m)
    print("%d models share %d bodies (largest: %d models); %d meshes could not be read"
          % (len(twin), len(bodies), max(map(len, bodies.values()), default=0), unread))
    if "--apply" in argv:
        doc = {"source": "SS6.3", "generated": datetime.datetime.now().isoformat(timespec="seconds"),
               "twin": {m: twin[m] for m in sorted(twin)}}
        with open(OUT + ".tmp", "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=0)
        os.replace(OUT + ".tmp", OUT)
        print("written", OUT)
        with open(REPORT, "w", encoding="utf-8", newline="\n") as f:
            f.write(_live_report(twin))
        print("written", REPORT)
    else:
        print("nothing written (--apply writes %s)" % OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
