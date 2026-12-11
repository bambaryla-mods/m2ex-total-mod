"""SS6.3-only list filters: the Commonwealth's schools and peoples, its
protectorate subregions and every unit's tier, read from the files SS6.3
already generates.

  script/ss63/recruit_groups.nut      unit type -> recruit groups (the schools
                                      Polonus/Romanus/Burgher/British, the peoples
                                      Dunedain/Dwarves/Elves/Northmen, Protectorate,
                                      Other) - written by gen_recruit_filter.py
  data/export_descr_buildings.txt     commonwealth recruit lines gated by
                                      `hidden_resource prot_<nation>` -> subregions
  script/ss63/protectorate_data.nut   nation id -> label and its realm regions

Tier (volunteer | militia | prof | elite), first source that knows the unit wins:
  1. script/ss63/unit_upgrade_data.nut  `tier` table (Commonwealth schools +
                                        protectorates; gen_unit_upgrades.py)
  2. _session_tools/castle_keep_lines.json  European protectorate lines' `tier`
  3. _session_tools/late_line/state.json    the late gunpowder line's `tier`
  4. the unit's name: "... Militia|Professional|Elite ..." (Dale, Lindon, Adunaim,
     Galadhrim, Legion lines, ...)
  5. its Commonwealth recruit gates: cw_noschool = volunteer, cw_mil = militia,
     region_noncap = prof, region_cap = elite; SS63_NATIVE_MIL / _PRO; refugee
     companies (REFUGEE_ELF / _ORC prof, REFUGEE_ENEIDAIN elite)
  6. its other factions' recruit lines: region_religion 20 = militia, 35 = prof,
     65 / 80 = elite, 50 = elite where it is the faction's highest step (Hell,
     Yrch, Undead...) else prof (Gondor, Arnor, Dale...)
Units none of these know (generals, ships, siege, unrecruitable) stay untiered.

Cached on all these files' mtimes.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict

_GROUP = re.compile(r'\{\s*id\s*=\s*"([^"]+)"\s*,\s*label\s*=\s*"([^"]+)"\s*\}')
_UNIT = re.compile(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*\[([^\]]*)\]', re.M)
_NATION = re.compile(r'^\s*(\w+)\s*=\s*\{\s*label\s*=\s*"([^"]+)".*?regions\s*=\s*\[([^\]]*)\]', re.M)
_POOL = re.compile(r'^\s*recruit_pool\s+"([^"]+)"(.*)$', re.M)
_FACS = re.compile(r"factions\s*\{([^}]*)\}")
_PROT = re.compile(r"(?<!not )hidden_resource\s+prot_(\w+)")
_TIER_TABLE = re.compile(r'^  tier = \{(.*?)^  \}', re.M | re.S)
_TIER = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s*:\s*"(\w+)"', re.M)
_TYPE = re.compile(r'^type\s+(.+?)[ \t]*\r?$', re.M)
_DICT = re.compile(r'^dictionary\s+([^\s;]+)', re.M)
_TEXT = re.compile(r'^\{([^}]+)\}([^\r\n]*)', re.M)
_NAME_TIER = re.compile(r'\b(Militia|Professional|Elite)\b')
_HIDDEN = re.compile(r'(?<!not )hidden_resource\s+(\w+)')
_COUNTER = re.compile(r'event_counter\s+(\w+)')
_RELIGION = re.compile(r'region_religion\s+\w+\s+(\d+)')
TIERS = [{"id": "volunteer", "label": "Volunteers"}, {"id": "militia", "label": "Militia"},
         {"id": "prof", "label": "Professional"}, {"id": "elite", "label": "Elite"},
         {"id": "royal", "label": "Royal"}]          # a step above Elite: only from the viewer's checkboxes so far
_WORD = {"Militia": "militia", "Professional": "prof", "Elite": "elite"}
_GATE = [  # Commonwealth recruit-line gates, strongest first
    ("REFUGEE_ENEIDAIN", "elite"), ("REFUGEE_ELF", "prof"), ("REFUGEE_ORC", "prof"),
    ("SS63_NATIVE_PRO", "prof"), ("SS63_NATIVE_MIL", "militia"),
    ("region_cap", "elite"), ("region_noncap", "prof"), ("cw_mil", "militia"), ("cw_noschool", "volunteer")]

_cache: Dict[str, tuple] = {}


def _files(mod_root: Path):
    s, d, t = mod_root / "script" / "ss63", mod_root / "data", mod_root / "_session_tools"
    return (s / "recruit_groups.nut", d / "export_descr_buildings.txt", s / "protectorate_data.nut",
            s / "unit_upgrade_data.nut", t / "castle_keep_lines.json", t / "late_line" / "state.json",
            d / "export_descr_unit.txt", d / "text" / "export_units.txt")


def load(mod_root: Path) -> dict:
    mod_root = Path(mod_root)
    files = _files(mod_root)
    stamp = tuple(p.stat().st_mtime_ns if p.is_file() else 0 for p in files)
    hit = _cache.get(str(mod_root))
    if hit and hit[0] == stamp:
        return hit[1]
    data = _build(*files)
    _cache[str(mod_root)] = (stamp, data)
    return data


def _read(p: Path, encoding: str = "latin-1") -> str:
    return p.read_text(encoding=encoding, errors="replace") if p.is_file() else ""


def _json(p: Path):
    try:
        return json.loads(_read(p, "utf-8")) if p.is_file() else None
    except ValueError:
        return None


def _names(edu_p: Path, text_p: Path) -> Dict[str, str]:
    """unit type -> its display name (EDU dictionary -> export_units.txt)"""
    text = dict(_TEXT.findall(_read(text_p, "utf-16")))
    edu = _read(edu_p)
    starts = [m for m in _TYPE.finditer(edu)]
    out = {}
    for i, m in enumerate(starts):
        block = edu[m.start():starts[i + 1].start() if i + 1 < len(starts) else len(edu)]
        d = _DICT.search(block)
        if d:
            out[m.group(1)] = text.get(d.group(1), "")
    return out


def _tiers(edb: str, upgrades_p: Path, keep_p: Path, late_p: Path, edu_p: Path, text_p: Path) -> Dict[str, tuple]:
    """unit type -> (tier, where it came from); see the module docstring for the order"""
    out: Dict[str, tuple] = {}

    def put(unit, tier, why):
        if unit and tier and unit not in out:
            out[unit] = (tier, why)

    table = _TIER_TABLE.search(_read(upgrades_p))
    for name, tier in _TIER.findall(table.group(1) if table else ""):
        put(name.replace('\\"', '"').replace("\\\\", "\\"), tier, "unit_upgrade_data.nut tier table")
    keep = defaultdict(Counter)
    for r in _json(keep_p) or []:
        if isinstance(r, dict) and r.get("tier"):
            keep[r.get("unit")][r["tier"]] += 1
    for unit, c in keep.items():
        put(unit, c.most_common(1)[0][0], "castle_keep_lines.json (protectorate lines)")
    for unit, u in ((_json(late_p) or {}).get("units") or {}).items():
        put(unit, isinstance(u, dict) and u.get("tier"), "late_line/state.json")
    for unit, name in _names(edu_p, text_p).items():
        m = _NAME_TIER.search(name)
        if m:
            put(unit, _WORD[m.group(1)], f"name ({m.group(1)})")

    cw, other, ladder = defaultdict(Counter), defaultdict(list), defaultdict(set)
    for unit, rest in _POOL.findall(edb):
        req = rest.split(";")[0]
        fm = _FACS.search(req)
        facs = [f.strip() for f in fm.group(1).split(",") if f.strip()] if fm else []
        gates = set(_HIDDEN.findall(req)) | set(_COUNTER.findall(req))
        rel = [int(v) for v in _RELIGION.findall(req)]
        for f in facs:
            if f == "commonwealth":
                hit = next((g for g in _GATE if g[0] in gates), None)
                if hit:
                    cw[unit][hit] += 1
            elif rel:
                ladder[f].add(min(rel))
                other[unit].append((f, min(rel)))
    for unit, c in cw.items():
        (gate, tier), _ = c.most_common(1)[0]
        put(unit, tier, f"Commonwealth recruit gate {gate}")

    def by_religion(f, v):
        if v >= 65:
            return "elite"
        if v >= 50:
            return "elite" if max(ladder[f]) <= 50 else "prof"
        return "prof" if v >= 35 else "militia"

    for unit, lines in other.items():
        c = Counter(by_religion(f, v) for f, v in lines)
        tier = c.most_common(1)[0][0]
        f, v = next((f, v) for f, v in lines if by_religion(f, v) == tier)
        put(unit, tier, f"{f} recruit lines: religion {v} (ladder {'/'.join(map(str, sorted(ladder[f])))})")
    return out


def _build(groups_p: Path, edb_p: Path, nations_p: Path, upgrades_p: Path, keep_p: Path, late_p: Path,
           edu_p: Path, text_p: Path) -> dict:
    gtext = _read(groups_p)
    groups = [{"id": i, "label": l} for i, l in _GROUP.findall(gtext)]
    units: Dict[str, dict] = {}

    def slot(t: str) -> dict:
        return units.setdefault(t.lower(), {"groups": [], "regions": [], "tier": "", "tier_src": ""})

    for name, ids in _UNIT.findall(gtext):
        slot(name.replace('\\"', '"').replace("\\\\", "\\"))["groups"] = re.findall(r'"([^"]+)"', ids)

    edb = _read(edb_p)
    for unit, (tier, why) in _tiers(edb, upgrades_p, keep_p, late_p, edu_p, text_p).items():
        s = slot(unit)
        s["tier"], s["tier_src"] = tier, why

    nations = {}
    for nid, label, regs in _NATION.findall(_read(nations_p)):
        nations[nid] = {"label": label, "regions": re.findall(r'"([^"]+)"', regs)}

    for unit, rest in _POOL.findall(edb):
        req = rest.split(";")[0]
        fm = _FACS.search(req)
        if not fm or "commonwealth" not in [f.strip() for f in fm.group(1).split(",")]:
            continue
        for nid in _PROT.findall(req):
            regs = slot(unit)["regions"]
            if nid not in regs:
                regs.append(nid)

    used = sorted({n for u in units.values() for n in u["regions"]},
                  key=lambda n: (nations.get(n, {}).get("label") or n).lower())
    subregions = [{"id": n, "label": nations.get(n, {}).get("label") or n.replace("_", " ").title(),
                   "regions": nations.get(n, {}).get("regions", [])} for n in used]
    return {"groups": groups, "subregions": subregions, "tiers": TIERS, "units": units}
