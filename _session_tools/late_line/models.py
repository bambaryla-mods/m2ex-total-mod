"""Late Game Line models: OiM2 imports as ll_<key>, the riders on foot, the king_musketir weapon grafts.
usage: python -m late_line.models [--apply | --remove]"""
import os, sys
from late_line.spec import *
from late_line.common import *
import medm_import as mi
from modeldb import parse


def _install(entries, files):
    backup(MODDB)
    n = mi.install(entries, files, BK, dry=False)
    from regional_batch.models import _fix_dds
    log = []
    for dst in files.values():
        _fix_dds(os.path.join(SD, dst), log)
    return n, len(log)


def imports(have):
    entries, files, warn = [], {}, []
    for key, (src, slot, mounts) in IMPORTS.items():
        if model_name(key) in have:
            continue
        e = mi.import_model(O, src, slot, model_name(key), FACS, DEST, files, warn)
        if mounts:
            e["mounts"] = [dict(m) for m in mounts]
        entries.append(e)
    return entries, files, warn


def grafts(have):
    from dec03 import graft as G
    G.OUT = DEST + "/graft"
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    out = []
    for key, (target, donor) in GRAFTS.items():
        if model_name(key) in have:
            continue
        mount = [dict(E[donor]["mounts"][0])]
        out.append(G.graft(model_name(target), donor, [("primaryactive0", "primaryactive0", None)], model_name(key),
                           mount=mount, E=E))
    return out


def names():
    return {model_name(k) for k in list(IMPORTS) + list(GRAFTS)}


def remove():
    """modeldb entries out, then the imported / grafted files under DEST (review 2026-12-03). Units first."""
    import shutil
    assert not state().get("units"), "run `python -m late_line.units --remove` first"
    t = rd(MODDB)
    count, (c0, c1), E = parse(t)
    mine = [e for e in E if e["name"] in names()]
    for e in sorted(mine, key=lambda e: -e["span"][0]):
        s, en = e["span"]
        t = t[:s] + t[en:]
    t = t[:c0] + str(count - len(mine)) + t[c1:]
    c2, _, E2 = parse(t)
    assert c2 == len(E2) + 1 and not any(e["name"] in names() for e in E2)
    wr(MODDB, t)
    shutil.rmtree(os.path.join(SD, *DEST.split("/")), ignore_errors=True)
    return len(mine)


if __name__ == "__main__":
    if "--remove" in sys.argv:
        print("removed", remove())
        sys.exit()
    have = {e["name"] for e in parse(rd(MODDB))[2]}
    entries, files, warn = imports(have)
    for w in warn:
        print("warn:", w)
    print(f"imports: {len(entries)} entries, {len(files)} files")
    if "--apply" not in sys.argv:
        sys.exit()
    if entries:
        print("modeldb ->", _install(entries, files))
    have = {e["name"] for e in parse(rd(MODDB))[2]}
    g = grafts(have)
    if g:
        print("grafts ->", _install(g, {}))
    print("done", len(names() & {e["name"] for e in parse(rd(MODDB))[2]}), "of", len(names()))
