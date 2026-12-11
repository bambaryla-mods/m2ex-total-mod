"""Resolve a roster source {mod, unit, faction} to the source mod's EDU block, models and texture (READ-ONLY on mods).
`unit` is the in-game display name or the EDU type; `faction` is the source faction slot whose texture the unit wears."""
import os, re, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
import medm_import as mi

MODS = mi.MODS
_cache = {}
rd = lambda p, e="latin-1": open(p, encoding=e, errors="replace", newline="").read()


def _load(mod):
    if mod in _cache:
        return _cache[mod]
    dd = os.path.join(MODS, mod, "data")
    names = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", rd(os.path.join(dd, "text", "export_units.txt"), "utf-16")):
        k = m.group(1).strip().lower()
        if not k.endswith(("_descr", "_descr_short")):
            names.setdefault(k, m.group(2).strip())
    t = "\n".join(l.split(";")[0].rstrip() for l in rd(os.path.join(dd, "export_descr_unit.txt")).replace("\r", "").split("\n"))
    blocks = []
    for b in re.split(r"(?m)^\s*(?=type\s)", t):
        m = re.match(r"\s*type\s+(.*\S)", b)
        if not m:
            continue
        f = {}
        for l in b.split("\n"):
            mm = re.match(r"\s*(\w+)\s+(.*\S)", l)
            if mm:
                f.setdefault(mm.group(1), []).append(mm.group(2))
        dic = f.get("dictionary", [""])[0].split()[0]
        f["_type"], f["_dic"] = m.group(1), dic
        f["_name"] = re.sub(r"\s+", " ", names.get(dic.lower(), m.group(1))).strip()
        own = {x.strip() for x in f.get("ownership", [""])[0].split(",") if x.strip()}
        for e in f.get("era", []):
            own |= {x.strip() for x in e.split(None, 1)[-1].split(",") if x.strip()}
        f["_own"] = own
        blocks.append(f)
    _cache[mod] = (dd, blocks)
    return _cache[mod]


def _hash(mod, path):
    p = os.path.join(MODS, mod, "data", path.replace("\\", "/"))
    if os.path.exists(p):
        with open(p, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()
    return "path:" + path.replace("\\", "/").lower()       # served from the base-game packs


def resolve(src):
    mod, unit, fac = src["mod"], src["unit"], src.get("faction", "slave")
    dd, blocks = _load(mod)
    u = re.sub(r"\s+", " ", unit).strip().lower()
    cands = [b for b in blocks if b["_type"].lower() == u] or [b for b in blocks if b["_name"].lower() == u]
    if not cands:
        raise KeyError(f"{mod}: no unit {unit!r}")
    b = sorted(cands, key=lambda b: (fac not in b["_own"], "mercenary_unit" in " ".join(b.get("attributes", []))))[0]
    sol = [x.strip() for x in b["soldier"][0].split(",")]
    ug = [x.strip() for x in b.get("armour_ug_models", [""])[0].split(",") if x.strip()]
    models = list(dict.fromkeys([sol[0]] + ug))
    e = mi.first_entry(mod, models[0])
    if e is None:
        raise KeyError(f"{mod}: model {models[0]} of {unit!r} not in its modeldb")
    tex, _att = mi.pick_rows(e, fac)
    pri = [x.strip() for x in b.get("stat_pri", [""])[0].split(",")]
    num = lambda v: int(v) if re.fullmatch(r"-?\d+", v or "") else 0
    arm = [num(x.strip()) for x in b.get("stat_pri_armour", ["0,0,0"])[0].split(",")[:3]]
    return {"atk": num(pri[0]) if pri else 0, "arm": arm, "attrs": b.get("attributes", [""])[0],"mod": mod, "type": b["_type"], "name": b["_name"], "dic": b["_dic"], "models": models, "faction": fac,
            "tex_faction": tex[0], "tex_hash": _hash(mod, tex[1]), "proj": (pri[2] if len(pri) > 2 else "no").lower(),
            "men": int(sol[1]) if len(sol) > 1 and sol[1].isdigit() else 40, "mount": b.get("mount", [None])[0],
            "category": b.get("category", ["?"])[0], "klass": b.get("class", ["?"])[0], "ownership": sorted(b["_own"])}
