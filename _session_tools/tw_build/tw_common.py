"""TESTWUP_Enhanced -> SS6.3 import, shared reading layer (2026-11-27). TESTWUP files are never written.
Same rules as me_build/dac_import: a unit's look = armour_ug_models (else soldier model), the FIRST modeldb definition of
a name, texture rows from the unit's slot with fallback slave -> merc -> first row. Every SS6.3 name we create starts tw_."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models"), os.path.join("..", "me_build")):
    sys.path.insert(0, os.path.join(HERE, p))
import medm_import as mi

TW_MOD = "TESTWUP_Enhanced"
TD = os.path.join(mi.MODS, TW_MOD, "data")
SS = mi.SS
SD = mi.SD
DEST = "unit_models/_Units/tw_testwup"
rd = lambda p: open(p, encoding="latin-1", newline="").read()
_c = {}


def blocks(path=None):
    path = path or os.path.join(TD, "export_descr_unit.txt")
    if path not in _c:
        out = {}
        for b in re.split(r"\r?\n(?=type\s)", rd(path)):
            m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
            if m:
                out.setdefault(m.group(1), b)
        _c[path] = out
    return _c[path]


def names(path=None):
    path = path or os.path.join(TD, "text", "export_units.txt")
    if path not in _c:
        t = open(path, "rb").read().decode("utf-16")
        d = {}
        for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", t):
            d.setdefault(m.group(1).strip().lower(), m.group(2).strip())
        _c[path] = d
    return _c[path]


def get(b, key):
    m = re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def getall(b, key):
    return [m.group(1).strip() for m in re.finditer(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b)]


def nums(s):
    return [x.strip() for x in s.split(",")]


def look_models(b):
    ug = list(dict.fromkeys(x.strip() for x in get(b, "armour_ug_models").split(",") if x.strip()))
    return ug or [nums(get(b, "soldier"))[0]]


def entry(model):
    return mi.first_entry(TW_MOD, model)


def skeletons_of(model):
    e = entry(model)
    out = set()
    for q in (e or {}).get("mounts", []):
        out |= {s for s in (q["pskel"], q["sskel"]) if s}
        out |= {s for s in q["pri"] + q["sec"] if s}          # attachment skeletons too (attachment_skeletons lesson)
    return out


def ss_skeletons():
    from animdb import SkelIdx
    idx = SkelIdx(os.path.join(SD, "animations", "skeletons.idx"))
    return {r["name"].rstrip(b"\x00").decode("latin-1") for r in idx.recs}


def ss_mounts():
    return {m.group(1).strip().lower() for m in re.finditer(r"(?m)^type\s+([^;\r\n]+)", rd(os.path.join(SD, "descr_mount.txt")))}


def tw_mount_block(name):
    for b in re.split(r"\r?\n(?=type\s)", rd(os.path.join(TD, "descr_mount.txt"))):
        m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
        if m and m.group(1).lower() == name.lower():
            return b
    return None
