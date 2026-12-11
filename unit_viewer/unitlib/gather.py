"""Copy one mod's unit files into the unit library, check the copy, and swap it in.

The copy is built in ``UnitLibrary/.tmp_<Mod>`` and only replaces
``UnitLibrary/<Mod>`` after every planned file is there at its source size, so
an interrupted or failed gather never leaves a half library behind. The source
mod is never touched; :func:`remove_source` deletes it, separately, and only
after a verified gather and a yes.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Callable, Dict, Optional

from unittransfer import gamepack
from unittransfer.mod import Mod

from .audit import audit
from .plan import Plan, build_plan

PROTECTED = {"ss6.3", "medieval2-gui-toolkit"}
KINGDOMS = {"americas", "british_isles", "crusades", "teutonic"}
META = "library.json"


def _rmtree(p: Path) -> None:
    def onerror(func, path, _exc):
        os.chmod(path, 0o666)
        func(path)
    if p.exists():
        shutil.rmtree(p, onerror=onerror)


def _unit_count(mod_root: Path) -> int:
    """Units as the toolkit counts them: the EDU plus M2TWEOP unit files."""
    try:
        return len(Mod(mod_root).edu.units)
    except Exception:
        try:
            text = (mod_root / "data" / "export_descr_unit.txt").read_text(encoding="latin-1", errors="replace")
        except OSError:
            return 0
        return len(re.findall(r"^\s*type\s+\S", text, re.M))


def copy_plan(plan: Plan, dest: Path, log: Callable = print) -> None:
    data = dest / "data"
    by_pack: Dict[str, list] = defaultdict(list)
    done = 0
    for it in plan.items:
        if it.where == "packed":
            by_pack[it.pack].append(it)
            continue
        out = data / it.rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(it.src, out)
        done += 1
        if done % 2000 == 0:
            log(f"  {done} files copied")
    for pack, items in by_pack.items():
        gp = gamepack.GamePack(Path(pack))
        for it in items:
            out = data / it.rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(gp.read(it.src))
    for rp in plan.root_extra:
        out = dest / rp.relative_to(plan.mod_root)
        if rp.is_dir():
            shutil.copytree(rp, out, dirs_exist_ok=True)
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(rp, out)


def verify(plan: Plan, root: Path) -> dict:
    """Every planned file is in ``root`` at the size it had in the source."""
    missing, mismatch = [], []
    for it in plan.items:
        p = root / "data" / it.rel
        if not p.is_file():
            missing.append(it.rel)
        elif p.stat().st_size != it.size:
            mismatch.append(it.rel)
    for rp in plan.root_extra:
        srcs = [rp] if rp.is_file() else [f for f in rp.rglob("*") if f.is_file()]
        for f in srcs:
            rel = f.relative_to(plan.mod_root).as_posix()
            p = root / rel
            if not p.is_file():
                missing.append(rel)
            elif p.stat().st_size != f.stat().st_size:
                mismatch.append(rel)
    return {"ok": not missing and not mismatch, "missing": missing, "size_mismatch": mismatch}


def _split_missing(plan: Plan, game: Optional[Path]) -> Dict[str, list]:
    in_base, gone = [], []
    for rel in plan.named_missing:
        if game is not None and gamepack.exists(rel, root=game):
            in_base.append(rel)
        else:
            gone.append(rel)
    return {"in_base_game": in_base, "missing": gone}


def gather(mod_root: Path, library: Path, log: Callable = print,
           game: Optional[Path] = None, _verify: Callable = verify) -> dict:
    mod_root = Path(mod_root).resolve()
    library = Path(library)
    name = mod_root.name
    if name.lower() in PROTECTED:
        raise ValueError(f"{name} is never gathered")
    library.mkdir(parents=True, exist_ok=True)
    log(f"{name}: planning")
    plan = build_plan(mod_root)
    log(f"{name}: {len(plan.items)} files, {plan.bytes / 2**30:.2f} GB, "
        f"{sum(1 for i in plan.items if i.where == 'packed')} from .pack files")
    tmp = library / f".tmp_{name}"
    _rmtree(tmp)
    tmp.mkdir()
    try:
        copy_plan(plan, tmp, log)
        check = _verify(plan, tmp)
        log(f"{name}: checking the copy against the source")
        problems = audit(mod_root, tmp)
    except BaseException:
        _rmtree(tmp)
        raise
    split = _split_missing(plan, game)
    summary = {
        "source": name,
        "source_path": str(mod_root),
        "gathered": _dt.datetime.now().isoformat(timespec="seconds"),
        "units": _unit_count(mod_root),
        "files": len(plan.items),
        "bytes": plan.bytes,
        "packed_files": sum(1 for i in plan.items if i.where == "packed"),
        "root_extra": [p.relative_to(mod_root).as_posix() for p in plan.root_extra],
        "named_missing": len(plan.named_missing),
        "named_in_base_game": len(split["in_base_game"]),
        "named_missing_everywhere": split["missing"],
        "verified": bool(check["ok"]) and not problems,
        "verify_missing": check["missing"],
        "verify_size_mismatch": check["size_mismatch"],
        "audit": problems,
    }
    if not summary["verified"]:
        _rmtree(tmp)
        log(f"{name}: VERIFY FAILED - {len(check['missing'])} missing, "
            f"{len(check['size_mismatch'])} wrong size, audit: "
            + (", ".join(f"{k} {len(v)}" for k, v in problems.items()) or "clean")
            + "; library left as it was")
        for k, v in problems.items():
            log(f"  {k}: {v[:5]}")
        return summary
    (tmp / META).write_text(json.dumps(summary, indent=1), encoding="utf-8")
    final = library / name
    old = library / f".old_{name}"
    _rmtree(old)
    if final.exists():
        final.rename(old)
    try:
        tmp.rename(final)
    except BaseException:
        if old.exists() and not final.exists():
            old.rename(final)          # put the previous library back
        _rmtree(tmp)
        raise
    _rmtree(old)
    log(f"{name}: verified, {summary['units']} units -> {final}")
    return summary


def remove_source(name: str, library: Path, mods: Path, ask: Callable = input) -> bool:
    """Delete ``mods/<name>`` - only after a verified gather and a yes."""
    if name.lower() in PROTECTED:
        print(f"{name} is never removed by this tool.")
        return False
    meta = Path(library) / name / META
    try:
        info = json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        print(f"{name} has not been gathered (no {meta}); not removing it.")
        return False
    if not info.get("verified"):
        print(f"{name}'s last gather did not verify; not removing it.")
        return False
    src = Path(mods) / name
    if not src.is_dir():
        print(f"{src} does not exist.")
        return False
    if ask(f"Delete {src} for good? Its units are in {Path(library) / name}. [y/N] ").strip().lower() != "y":
        return False
    _rmtree(src)
    return True
