"""Regional batch look gate (user 2026-11-28: no barded horse for everyone): every cavalry source rides its own mod's
horse. The source descr_mount block is copied as type "rg <mount> <faction>" with its model renamed to the imported
horse model (models.model_name(mod, horse model, faction), imported by the models area), appended after MARK."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import medm_import as mi
from regional_batch import sources
from regional_batch.models import model_name, each_source

MARK = ";===== Regional batch mounts (regional_batch, 2026-11-28) ====="
REAL_SD = mi.SD
_blocks = {}


def mount_name(mount, faction):
    m = " ".join(mount.strip().lower().split())
    return f"rg {m} {faction}"


def _source_blocks(mod):
    if mod not in _blocks:
        t = open(os.path.join(mi.MODS, mod, "data", "descr_mount.txt"), encoding="latin-1", errors="replace").read()
        t = t.replace("\r\n", "\n")
        out = {}
        for b in re.split(r"(?m)^(?=type\s)", t):
            m = re.match(r"type\s+([^;\n]*?)\s*(;[^\n]*)?\n", b)
            if m:
                out.setdefault(m.group(1).strip().lower(), b)
        _blocks[mod] = out
    return _blocks[mod]


def horse_model(mod, mount):
    b = _source_blocks(mod).get(mount.strip().lower())
    m = re.search(r"(?m)^model\s+(\S+)", b) if b else None
    return m.group(1) if m else None


def _usable(src, r):
    """the source's horse model, when the source mod has one (1648's Mount_Pony comes from the base game: None)"""
    if r["category"] != "cavalry" or not r["mount"]:
        return None
    hm = horse_model(src["mod"], r["mount"])
    return hm if hm and mi.first_entry(src["mod"], hm) else None


# a base-game horse a source mod does not ship (no model to import) -> the closest light SS6.3 horse
FALLBACK = {"pony": "fast pony"}             # not "eastern horse": its model has no commonwealth texture row (2026-11-29)


def mount_for(src):
    r = sources.resolve(src)
    if _usable(src, r):
        return mount_name(r["mount"], src["faction"])
    return FALLBACK.get((r["mount"] or "").strip().lower()) if r["category"] == "cavalry" else None


def plan(R):
    blocks, horses = {}, []
    for nid, kind, i, src in each_source(R):
        r = sources.resolve(src)
        if r["category"] != "cavalry" or not r["mount"]:
            continue
        hm = _usable(src, r)
        if not hm:
            continue
        b = _source_blocks(src["mod"])[r["mount"].strip().lower()]
        name = mount_name(r["mount"], src["faction"])
        if name in blocks:
            continue
        nb = re.sub(r"(?m)^type\s+[^\n]*", f"type\t\t\t\t{name}", b, count=1)
        nb = re.sub(r"(?m)^(model\s+)\S+", lambda m: m.group(1) + model_name(src["mod"], hm, src["faction"]), nb, count=1)
        blocks[name] = nb.rstrip("\n") + "\n"
        horses.append((src["mod"], hm, src["faction"]))
    return {"blocks": blocks, "horses": horses}


def _path(root):
    return os.path.join(root, "data", "descr_mount.txt")


END_MARK = ";===== end of regional batch mounts ====="


def strip_tail(t):
    """descr_mount without our block, keeping anything other tools appended after it (cross-note 2026-11-29). Ends
    at our END_MARK, or - blocks written before it existed - at the next ';=====' header, else the end of the file."""
    nl = "\r\n" if "\r\n" in t else "\n"
    i = t.find(nl + nl + MARK)
    if i < 0:
        return t
    j = t.find(END_MARK, i)
    if j >= 0:
        k = t.find(nl, j)
        return t[:i] + (t[k + len(nl):] if k >= 0 else "")
    k = t.find(nl + nl + ";=====", i + len(nl + nl + MARK))
    return t[:i] + (t[k:] if k >= 0 else "")


def apply(root, dry):
    R = json.load(open(os.path.join(HERE, "rosters.json"), encoding="utf-8"))
    P = plan(R)
    if dry:
        return f"mounts {len(P['blocks'])}"
    p = _path(root)
    if os.path.abspath(root) == os.path.abspath(os.path.dirname(REAL_SD)):
        bk = os.path.join(REAL_SD, "_backup_regional_batch_2026-11-28", "mounts")
        os.makedirs(bk, exist_ok=True)
        if not os.path.exists(os.path.join(bk, "descr_mount.txt")):
            shutil.copy2(p, bk)
    t = strip_tail(open(p, encoding="latin-1", newline="").read())
    nl = "\r\n" if "\r\n" in t else "\n"
    tail = nl + nl + MARK + nl + nl.join(b.replace("\n", nl) for b in P["blocks"].values()) + nl + END_MARK + nl
    open(p, "w", encoding="latin-1", newline="").write(t + tail)
    return f"mounts {len(P['blocks'])} written"


def remove(root):
    p = _path(root)
    t = open(p, encoding="latin-1", newline="").read()
    open(p, "w", encoding="latin-1", newline="").write(strip_tail(t))
    return "mounts removed"
