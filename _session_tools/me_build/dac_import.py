"""ME plan 1, Task 1.1: read DaC EUR units and plan their model imports into SS6.3 (thin layer over medm_import).
DaC is read through dac_preview.originals() (its state before any custom-battle preview); DaC files are never written.
Rules: a unit's look = its armour_ug_models (DaC's soldier line is often a placeholder), else its soldier model;
the FIRST modeldb definition of a name; texture rows from the unit's slot, falling back slave -> merc -> first row;
every SS6.3 name we create starts with me_."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", os.path.join("..", "unit_models")):
    sys.path.insert(0, os.path.join(HERE, p))
import medm_import as mi
from ep_common import slug

DAC_MOD = "Divide_and_Conquer_EUR"
DEST = "unit_models/_Units/me_dac"
_cache = {}


class SkeletonMissing(Exception):
    def __init__(self, names):
        super().__init__("SS6.3 has no skeleton: " + ", ".join(sorted(names)))
        self.names = set(names)


def _originals():
    if "orig" not in _cache:
        from dac_preview import originals
        _cache["orig"] = originals()
    return _cache["orig"]


def dac_edu_text():
    return _originals()[0]


def _index():
    if "blocks" not in _cache:
        blocks = {}
        for b in re.split(r"\r?\n(?=type\s)", dac_edu_text()):
            m = re.match(r"type\s+(.*?)\s*(;.*)?$", b.split("\n")[0])
            if m:
                blocks.setdefault(m.group(1), b)
        disp = {}
        for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", _originals()[1]):
            disp.setdefault(m.group(1).strip().lower(), m.group(2).strip())
        _cache["blocks"], _cache["disp"] = blocks, disp
    return _cache["blocks"], _cache["disp"]


def _get(b, key):
    m = re.search(rf"(?m)^{key}[ \t]+([^;\r\n]*)", b)
    return m.group(1).strip() if m else ""


def _nums(s):
    return [x.strip() for x in s.split(",")]


def look_models_of(b):
    """The models a unit is SEEN in: its armour_ug_models (deduplicated, in order), or its soldier model when it has none."""
    ug = list(dict.fromkeys(x.strip() for x in _get(b, "armour_ug_models").split(",") if x.strip()))
    return ug or [_nums(_get(b, "soldier"))[0]]


def dac_unit(dac_type):
    """Everything later tasks need about one DaC unit (see the plan's Task 1.1 Interfaces)."""
    blocks, disp = _index()
    b = blocks[dac_type]
    sol = _nums(_get(b, "soldier"))
    look = look_models_of(b)
    pri, arm, men = _nums(_get(b, "stat_pri")), _nums(_get(b, "stat_pri_armour")), _nums(_get(b, "stat_mental"))
    eras = re.findall(r"(?m)^era \d[ \t]+([^\r\n;]*)", b)
    home = [f for e in eras for f in _nums(e) if f and f != "slave"]
    own = [f for f in _nums(_get(b, "ownership")) if f and f != "slave"]
    skels = set()
    for model in [sol[0]] + look:                         # the soldier model is the unit's skeleton source
        e = mi.first_entry(DAC_MOD, model)
        for q in (e or {}).get("mounts", []):
            skels |= {s for s in (q["pskel"], q["sskel"]) if s}
    dic = _get(b, "dictionary")
    return {"type": dac_type, "dictionary": dic, "name": disp.get(dic.lower(), dac_type), "look_models": look,
            "mount": _get(b, "mount"), "skeletons": skels, "men": int(sol[1]) if len(sol) > 1 and sol[1].isdigit() else 0,
            "stats": {"atk": int(pri[0]), "chg": int(pri[1]), "arm": int(arm[0]), "dfn": int(arm[1]), "mor": int(men[0])},
            "slot": (home or own or ["slave"])[0], "block": b}


def ss_skeletons():
    """SS6.3's skeleton names, read whole from skeletons.idx (medm_import._skeletons splits names at dots)."""
    from animdb import SkelIdx
    idx = SkelIdx(os.path.join(mi.SD, "animations", "skeletons.idx"))
    return {r["name"].rstrip(b"\x00").decode("latin-1").lower() for r in idx.recs}


def ss_skeleton_case():
    """lower-case name -> the exact spelling in SS6.3's skeletons.idx (the engine's lookup is case-sensitive)."""
    from animdb import SkelIdx
    idx = SkelIdx(os.path.join(mi.SD, "animations", "skeletons.idx"))
    return {n.lower(): n for n in (r["name"].rstrip(b"\x00").decode("latin-1") for r in idx.recs)}


def fix_installed_case(modeldb_path):
    """Respell skeleton names inside installed me_ entries to SS6.3's exact case (same length: an in-place edit).
    Returns the (entry, old, new) changes made."""
    from modeldb import parse
    case = ss_skeleton_case()
    t = open(modeldb_path, encoding="latin-1", newline="").read()
    _, _, E = parse(t)
    changes = []
    for e in E:
        if not e["name"].startswith("me_"):
            continue
        for q in e["mounts"]:
            for s in (q["pskel"], q["sskel"]):
                if s and s.lower() in case and respell(s) != s:
                    start = re.search(rf"(?<!\S){len(e['name'])} {re.escape(e['name'])} ", t).start()
                    pos = t.index(f"{len(s)} {s} ", start)
                    t = t[:pos] + f"{len(s)} {case[s.lower()]} " + t[pos + len(s) + len(str(len(s))) + 2:]
                    changes.append((e["name"], s, case[s.lower()]))
    if changes:
        open(modeldb_path, "w", encoding="latin-1", newline="").write(t)
    return changes


def check_skeletons(skels):
    have = ss_skeletons()
    missing = {s for s in skels if s.lower() not in have and s not in mi.SKEL_MAP}
    if missing:
        raise SkeletonMissing(missing)


def model_entry(model, slot, new_name, factions, files, warnings):
    """One SS6.3 modeldb entry from DaC's first definition of `model` (skeletons checked first)."""
    e = mi.first_entry(DAC_MOD, model)
    if e is None:
        raise KeyError(f"DaC has no model {model}")
    check_skeletons({s for q in e["mounts"] for s in (q["pskel"], q["sskel"]) if s})
    entry = mi.import_model(DAC_MOD, model, slot, new_name, factions, DEST, files, warnings)
    for q in entry["mounts"]:
        for k in ("pskel", "sskel"):
            if q[k]:
                q[k] = respell(q[k])
    return entry


def respell(name):
    """SS6.3's exact spelling of a skeleton name. An EXACT match always wins: some names differ only by case and are
    different skeletons (MTW2_Dwarf_Halberd_Primary = soldier, MTW2_Dwarf_Halberd_primary = attachment)."""
    from animdb import SkelIdx
    if "exact" not in _cache:
        idx = SkelIdx(os.path.join(mi.SD, "animations", "skeletons.idx"))
        _cache["exact"] = {r["name"].rstrip(b"\x00").decode("latin-1") for r in idx.recs}
    return name if name in _cache["exact"] else ss_skeleton_case().get(name.lower(), name)


def plan_models(dac_type, new_type, factions):
    """(modeldb entries, files to copy, warnings) for every look model of a DaC unit; entries are named me_<slug(model)>."""
    if not new_type.startswith("me_"):
        raise ValueError(f"imported types must start with me_: {new_type}")
    u = dac_unit(dac_type)
    entries, files, warnings = [], {}, []
    for model in u["look_models"]:
        entries.append(model_entry(model, u["slot"], "me_" + slug(model), factions, files, warnings))
    return entries, files, warnings


def dds_problems(files):
    """check_dds over every texture source in a {src: dst} copy map; returns the problems (empty = all valid)."""
    return [p for src in files if src.lower().endswith((".texture", ".dds")) for p in [check_dds(src)] if p]


def check_dds(path):
    """None when the file is a valid DDS (.dds) or M2TW texture (.texture = 48-byte header + DDS); else the problem."""
    raw = open(path, "rb").read(52)
    off = 48 if path.lower().endswith(".texture") else 0
    if raw[off:off + 4] != b"DDS ":
        return f"{path}: no DDS header at byte {off} (TGA-as-DDS or broken)"
    return None
