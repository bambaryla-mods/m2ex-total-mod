"""Apply the viewer's "= previous" and "remove model" marks to a playable mod (SS6.3).

A "= previous" level reuses the previous level's model. "remove model" does the
same, except on the first model, where the next model takes its levels (and the
soldier line); a unit's only model can't be removed. The armour levels stay: SS6.3
runs M2TW armour rules (M2EX `per_unit`, no descr_caps_ex.txt of its own), where
the armour_ug_levels entries decide how far the armourer can upgrade the unit;
the viewer shows such repeats as one model. The model it stopped using is dropped from the
model database when nothing else names it anywhere in the unit file, the
mount file or the scripts, and its files - only those no remaining entry names
- move to ``_backup_same_<tag>/files``. The unit file and model database are
copied to that backup first. Each unit block keeps its own line endings.
"""
from __future__ import annotations

import datetime as _dt
import os
import re
import shutil
from pathlib import Path
from typing import Dict, List

from unittransfer import modeldb as mdb

from .paths import norm

_MODELS = re.compile(r"(?m)^(armour_ug_models[ \t]+)([^\r\n;]*)")
_SOLDIER = re.compile(r"(?m)^(soldier[ \t]+)([^,\s]+)")


_skel_cache: Dict[str, Dict[str, tuple]] = {}


def _skel(db_p: Path, model: str):
    """(primary, secondary) skeletons of a model's first animation line, lower case; None if unknown."""
    key = str(db_p)
    if key not in _skel_cache:
        db = mdb.parse_text(db_p.read_text(encoding=mdb.ENCODING))
        _skel_cache[key] = {e.name.lower(): (e.animations[0].primary_skeleton.lower(),
                                             (e.animations[0].secondary_skeleton or "").lower())
                            for e in db.entries if e.animations}
    return _skel_cache[key].get(model)


_MISSILE_SKEL = re.compile(r"bow|crossbow|javelin|pilum|musket|sling|gun|arquebus|throw|pistol|archer|naptha|naphtha|dart|rifle")


def _fits(block: str, old, new) -> bool:
    """May the soldier line (= the unit's skeleton) move from a model with skeletons `old` to one with `new`?
    Same skeletons always; otherwise the new ones must suit the unit's weapons: a missile primary for a
    missile unit (and not for a melee one), a secondary skeleton when the unit has a secondary weapon, and
    the same mount family (HR_ = riders). 2026-12-02 (crashes: "Missing skeleton for secondary weapon";
    archers on spear skeletons)."""
    if old == new:
        return True
    if not old or not new:
        return False
    pri = re.search(r"(?m)^stat_pri[ \t]+([^\r\n;]*)", block)
    sec = re.search(r"(?m)^stat_sec[ \t]+([^\r\n;]*)", block)
    pf = [x.strip().lower() for x in pri.group(1).split(",")] if pri else []
    missile = len(pf) > 2 and pf[2] not in ("no", "")
    needs_sec = bool(sec) and sec.group(1).split(",")[0].strip() not in ("0", "")
    if ("hr_" in old[0]) != ("hr_" in new[0]):
        return False
    if bool(_MISSILE_SKEL.search(new[0])) != missile:
        return False
    return bool(new[1]) or not needs_sec


def apply(mod_root: Path, rows: List[Dict], backup_tag: str = "", dry_run: bool = False) -> dict:
    """Marks are judged against each unit's tree as it stands before any of them
    is applied, so neighbouring marks chain (L1 = L0 and L2 = L1 -> all on L0).
    A mark whose index moved (a level was added in front since) follows its
    model pair when that pair occurs once in the unit."""
    mod_root = Path(mod_root)
    d = mod_root / "data"
    edu_p = d / "export_descr_unit.txt"
    db_p = d / "unit_models" / "battle_models.modeldb"
    tag = backup_tag or _dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    bk = mod_root / f"_backup_same_{tag}"

    raw = edu_p.read_bytes().decode("latin-1")
    changed, skipped, unchanged, released, units = 0, [], [], set(), []
    by_unit: Dict[str, List[Dict]] = {}
    for r in rows:
        by_unit.setdefault(r["type"], []).append(r)
    for utype, marks in by_unit.items():
        hits = [m.start() for m in re.finditer(r"(?m)^type[ \t]+" + re.escape(utype) + r"[ \t]*\r?$", raw)]
        if len(hits) != 1:
            skipped += [(utype, "type line not found once")] * len(marks)
            continue
        start = hits[0]
        end = raw.find("\ntype ", start + 10)
        end = len(raw) if end < 0 else end
        block = raw[start:end]
        m = _MODELS.search(block)
        if not m:
            skipped += [(utype, "no armour_ug_models line")] * len(marks)
            continue
        orig = [n.strip() for n in m.group(2).split(",") if n.strip()]
        low = [n.lower() for n in orig]
        n = len(low)
        run_end = lambda s: next((j for j in range(s, n) if low[j] != low[s]), n)   # first index past the run
        starts = [s for s in range(n) if s == 0 or low[s] != low[s - 1]]
        # neighbour = the model that takes the run over: the one before it, or
        # for the first run ("remove" on L0) the one after it
        nb = lambda s: low[s - 1] if s > 0 else (low[run_end(0)] if run_end(0) < n else None)
        targets, first = set(), False
        for r in marks:
            mdl, other, i = r["model"].lower(), r["same_as"].lower(), int(r["index"])
            remove = r.get("action") == "remove"
            ok = lambda s: s in starts and low[s] == mdl and nb(s) == other and (s > 0 or remove)
            if 0 < i < n and i not in starts and low[i] == mdl == other and low[i - 1] == other:
                unchanged.append((utype, f"level {i} is inside a run - its first level decides"))
                continue
            if not ok(i):
                moved = [s for s in starts if ok(s)]
                if len(moved) != 1:
                    skipped.append((utype, f"level {i} is no longer {r['model']} next to {r['same_as']} (stale mark)"))
                    continue
                i = moved[0]
            if i == 0:
                first = True
            else:
                targets.add(i)
        keep = next((s for s in starts if s > 0 and s not in targets), None) if first else 0
        if keep is None:
            skipped.append((utype, "would remove every model of the unit"))
            continue
        names = list(orig)
        # the first model goes: the first model nobody removed starts the tree
        # (removed runs in between go with it)
        for j in range(keep):
            names[j] = orig[keep]
        # left to right, so chains resolve; a mark covers its whole run of
        # neighbouring levels on that model (the viewer shows a run as one)
        for i in sorted(targets):
            if i < keep:
                continue
            for j in range(i, run_end(i)):
                names[j] = names[i - 1]
        for i in sorted(targets) + ([0] if first else []):
            if names[i].lower() == low[i]:
                unchanged.append((utype, f"level {i} already uses {orig[i]}"))
            else:
                changed += 1
                released.add(low[i])
        if names != orig:
            units.append((utype, ", ".join(orig), ", ".join(names)))
            block = block[:m.start(2)] + ", ".join(names) + block[m.end(2):]
            if names[0].lower() != low[0]:              # the soldier line shows the first level's model
                sm = _SOLDIER.search(block)
                # ...but it is also the unit's SKELETON source: follow the new first model only when its
                # skeletons suit the unit's weapons (2026-12-02: archers had landed on spear skeletons)
                if sm and sm.group(2).lower() == low[0] and _fits(block, _skel(db_p, low[0]), _skel(db_p, names[0].lower())):
                    block = block[:sm.start(2)] + names[0] + block[sm.end(2):]
                elif sm and sm.group(2).lower() == low[0]:
                    unchanged.append((utype, f"soldier line kept on {orig[0]} (skeleton differs from {names[0]} "
                                             f"and does not suit the unit's weapons)"))
            raw = raw[:start] + block + raw[end:]

    # drop what nothing names any more: the whole unit file (mixed "soldiers"
    # blocks included, comments excluded), the mount file and the scripts
    code = "\n".join(l.split(";")[0] for l in raw.lower().splitlines())
    others = []
    mount = d / "descr_mount.txt"
    if mount.is_file():
        others.append(mount.read_text(encoding="latin-1", errors="replace").lower())
    for p in (mod_root / "script").rglob("*.nut") if (mod_root / "script").is_dir() else []:
        others.append(p.read_text(encoding="latin-1", errors="replace").lower())
    hay = code + "\n" + "\n".join(others)
    drop = sorted(n for n in released if not re.search(r"\b" + re.escape(n) + r"\b", hay))
    res = {"changed": changed, "skipped": skipped, "unchanged": unchanged, "units": units,
           "dropped": drop, "files_moved": [], "backup": str(bk)}
    if dry_run or not units:
        return res

    bk.mkdir(exist_ok=True)
    for f in (edu_p, db_p):
        if not (bk / f.name).exists():
            shutil.copy2(f, bk / f.name)
    tmp = edu_p.with_suffix(".tmp")
    tmp.write_bytes(raw.encode("latin-1"))
    os.replace(tmp, edu_p)

    moved: List[str] = []
    if drop:
        text = db_p.read_text(encoding=mdb.ENCODING)
        db = mdb.parse_text(text)
        if db.to_text() != text:
            raise RuntimeError("model database does not read back to itself; nothing dropped")
        victims = [e for e in db.entries if e.name.lower() in set(drop)]
        db.entries = [e for e in db.entries if e.name.lower() not in set(drop)]
        still = set()
        for e in db.entries:
            still |= {norm(x) for x in list(e.mesh_files()) + list(e.texture_files()) if x and x != "0"}
        for v in victims:
            for rel in sorted({norm(x) for x in list(v.mesh_files()) + list(v.texture_files()) if x and x != "0"}):
                paths = [rel]
                if rel.endswith(".spr") and rel not in still:          # pages go with their sprite
                    folder = d / Path(rel[:-4]).parent
                    paths += [Path(rel[:-4]).parent.as_posix() + "/" + p.name.lower()
                              for p in folder.glob(Path(rel[:-4]).name + "_[0-9][0-9][0-9].*")]
                for x in paths:
                    p = d / x
                    if x in still or not p.is_file():
                        continue
                    dest = bk / "files" / x
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(p), str(dest))
                    moved.append(x)
        tmp = db_p.with_suffix(".tmp")
        tmp.write_text(db.to_text(), encoding=mdb.ENCODING)
        os.replace(tmp, db_p)
        mdb.parse_text(db_p.read_text(encoding=mdb.ENCODING))
        drop = [v.name for v in victims]
    return dict(res, dropped=drop, files_moved=moved)
