"""Regional batch Task 2: import every roster source model into SS6.3 (modeldb entries + files under DEST).
Names: rg_<mod4>_<model>_<faction> (<= 60 chars). Textured from the source faction for commonwealth, slave and merc.
The models area always works on the real SS6.3 data (medm_import writes there); --root is ignored here."""
import os, re, sys, json, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import medm_import as mi
from modeldb import parse
from regional_batch import sources

SS = mi.SS
SD = mi.SD
DEST = "unit_models/_Units/regional"
FACS = ["commonwealth", "slave", "merc"]
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BK = os.path.join(SD, "_backup_regional_batch_2026-11-28", "models")
SRC_MODS = ["Tsardoms-3.0", "CRPFR", "1648_2", "MEDM_1185"]
CRLF = chr(13) + chr(10)
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def model_name(mod, model, faction):
    n = f"rg_{slug(mod)[:4]}_{slug(model)}_{slug(faction)}"
    if len(n) > 60:
        h = hashlib.md5(n.encode()).hexdigest()[:6]
        n = n[:53] + "_" + h
    return n


def each_source(R):
    """(nation id, kind, index, src) for every roster source."""
    for nid, v in R["nations"].items():
        for kind in ("slots", "swaps", "regiment"):
            for i, e in enumerate(v.get(kind, [])):
                if e.get("src"):
                    yield nid, kind, i, e["src"]


def pack_served(rel, mod):
    """A path the source mod does not have loose (nor SS6.3): the base game serves it from its packs."""
    rel = rel.replace("\\", "/")
    return not os.path.exists(os.path.join(mi.MODS, mod, "data", rel)) and not os.path.exists(os.path.join(SD, rel))


def _manifest():
    from regional_batch.apply import load_manifest
    return load_manifest(SS)


def installed(name):
    return name in _manifest().get("models", {}).get("names", [])


def plan(R):
    entries, files, warnings, seen = [], {}, [], set()
    for nid, kind, i, src in each_source(R):
        r = sources.resolve(src)
        for m in r["models"]:
            new = model_name(src["mod"], m, src["faction"])
            if new in seen:
                continue
            seen.add(new)
            e = mi.import_model(src["mod"], m, src["faction"], new, FACS, DEST, files, warnings)
            e["_mod"] = src["mod"]                       # emit() ignores it; tests use it
            entries.append(e)
    from regional_batch import mounts                  # look gate 2026-11-28: each cavalry source's own horse
    for mod, hm, fac in mounts.plan(R)["horses"]:
        new = model_name(mod, hm, fac)
        if new not in seen:
            seen.add(new)
            e = mi.import_model(mod, hm, fac, new, FACS, DEST, files, warnings)
            e["_mod"] = mod
            entries.append(e)
    return {"entries": entries, "files": files, "warnings": warnings}


def _fix_dds(path, log):
    """M2EX/DirectXTex rejects DDS headers with dwSize != 124 (dac-mod-m2ex, Thera fix)."""
    if not path.lower().endswith((".texture", ".dds")):
        return
    b = bytearray(open(path, "rb").read())
    i = b.find(b"DDS ")
    if i < 0 or len(b) < i + 8:
        return
    size = int.from_bytes(b[i + 4:i + 8], "little")
    if size != 124:
        b[i + 4:i + 8] = (124).to_bytes(4, "little")
        open(path, "wb").write(bytes(b))
        log.append(f"dds header fixed: {path}")


def apply(root, dry):
    from regional_batch.apply import load_manifest, save_manifest
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    P = plan(R)
    have = {e["name"].lower() for e in parse(open(MODDB, encoding="latin-1", newline="").read())[2]}
    new = [e for e in P["entries"] if e["name"].lower() not in have]
    msg = f"entries {len(P['entries'])} ({len(new)} new), files {len(P['files'])}, warnings {len(P['warnings'])}"
    if dry or not new:
        return msg + ("".join("\n   " + w for w in P["warnings"][:40]) if dry else " (nothing to do)")
    tail_added = not open(MODDB, encoding="latin-1", newline="").read().endswith(CRLF)
    count = mi.install(new, P["files"], BK, False)
    log = []
    for dst in P["files"].values():
        _fix_dds(os.path.join(SD, dst), log)
    M = load_manifest(SS)
    mm = M.setdefault("models", {"names": [], "files": []})
    mm.setdefault("tail_added", tail_added)
    mm["names"] = sorted(set(mm["names"]) | {e["name"] for e in new})
    mm["files"] = sorted(set(mm["files"]) | set(P["files"].values()))
    save_manifest(SS, M)
    return msg + f"; modeldb now {count}; " + (f"{len(log)} dds headers fixed" if log else "dds headers ok")


def strip_entries(t, names, tail_added=False):
    """Inverse of medm_import.install for our appended entries (wherever they sit now). tail_added = install
    appended ' \r\n' because the file did not end with CRLF (recorded in the manifest at apply time)."""
    count, (c0, c1), E = parse(t)
    names = set(names)
    ours = [e for e in E if e["name"] in names]
    if not ours:
        return t
    # each entry's chunk runs from its start to the next entry's start; drop our chunks wherever they sit (other tools,
    # e.g. the user's flag officers, append after them - 2026-11-28)
    starts = [e["span"][0] for e in E] + [len(t)]
    out = [t[:starts[0]]]
    for i, e in enumerate(E):
        if e["name"] not in names:
            out.append(t[starts[i]:starts[i + 1]])
    body = "".join(out)
    if tail_added and E[-1]["name"] in names:
        body = body[:-3]
    return body[:c0] + str(count - len(ours)) + body[c1:]


def remove(root):
    from regional_batch.apply import load_manifest, save_manifest
    M = load_manifest(SS)
    mm = M.get("models")
    if not mm:
        return "nothing to remove"
    t = open(MODDB, encoding="latin-1", newline="").read()
    t2 = strip_entries(t, mm["names"], mm.get("tail_added"))
    open(MODDB, "w", encoding="latin-1", newline="").write(t2)
    gone = 0
    for rel in mm["files"]:
        p = os.path.join(SD, rel)
        if os.path.exists(p):
            os.remove(p); gone += 1
    M.pop("models")
    save_manifest(SS, M)
    return f"removed {len(mm['names'])} entries, {gone} files"
