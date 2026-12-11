"""Gather a mod's units into the unit library.

    gather.py <path to a mod folder>     one mod (inside mods/ or anywhere)
    gather.py --all                      every mod in mods/ except SS6.3, this
                                         toolkit and the Kingdoms campaigns
    gather.py --remove-source <Mod>      delete mods/<Mod> after a verified gather
    gather.py --apply-same               SS6.3 levels marked "= previous" in the viewer reuse
                                         the previous model (levels kept); unused copies dropped
    gather.py --yeet                     act on the viewer's "to delete" marks: library
                                         copies lose those units (entries, cards, models
                                         only they use); base game / SS6.3 ones are hidden
    gather.py                            list the mods and ask which one

The library is <game>/UnitLibrary/<Mod>. The source mod is never changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TK = Path(__file__).resolve().parent
sys.path.insert(0, str(TK))

from unitlib import gather as G  # noqa: E402

MODS = TK.parent
GAME = MODS.parent
LIBRARY = GAME / "UnitLibrary"


def candidates():
    skip = G.PROTECTED | G.KINGDOMS
    return [p for p in sorted(MODS.iterdir())
            if p.is_dir() and (p / "data").is_dir() and p.name.lower() not in skip]


def run(mod: Path) -> dict:
    s = G.gather(mod, LIBRARY, log=lambda m: print(m, flush=True), game=GAME)
    print(json.dumps({k: s[k] for k in ("source", "units", "files", "bytes", "packed_files",
                                       "named_in_base_game", "verified")}), flush=True)
    if s["verified"] and mod.parent.resolve() == MODS.resolve():
        size = sum(f.stat().st_size for f in mod.rglob("*") if f.is_file())
        print(f"  Deleting the original would free {size / 2**30:.1f} GB: "
              f"gather.py --remove-source {mod.name}", flush=True)
    elif not s["verified"]:
        print("  NOT verified - keep the original. Problems are listed above.", flush=True)
    return s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mod", nargs="?")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--remove-source", metavar="MOD")
    ap.add_argument("--yeet", action="store_true")
    ap.add_argument("--apply-same", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="with --apply-same: show the changes, write nothing")
    a = ap.parse_args(argv)
    if a.apply_same:
        from unitlib import marks, samefix
        rows = [m for m in marks.load_same()["same"] if m["source"] == "SS6.3"]
        if not rows:
            print("no '= previous' marks on SS6.3 units")
            return 0
        res = samefix.apply(MODS / "SS6.3", rows, dry_run=a.dry_run)
        for utype, before, after in res["units"]:
            print(f"  {utype}: {before}  ->  {after}")
        print(json.dumps({k: res[k] for k in ("changed", "dropped", "unchanged", "skipped")}, indent=1))
        if a.dry_run:
            print("dry run - nothing written, marks kept")
            return 0
        print(f"backup {res['backup']}; files moved to backup: {len(res['files_moved'])}")
        for r in rows:                     # applied and stale marks are done with
            marks.set_same(r["source"], r["type"], r["index"], r["model"], r["same_as"], False,
                           r.get("action", "same"))
        return 0
    if a.yeet:
        from unitlib import yeet
        res = yeet.apply_marks(GAME)
        for src, s in res.items():
            print(src, json.dumps(s), flush=True)
        return 0
    if a.remove_source:
        return 0 if G.remove_source(a.remove_source, LIBRARY, MODS) else 1
    if a.all:
        results = [run(m) for m in candidates()]
        return 0 if all(r["verified"] for r in results) else 1
    if a.mod:
        p = Path(a.mod)
        p = p if p.is_dir() else MODS / a.mod
        if not (p / "data").is_dir():
            print(f"{p} is not a mod folder (no data/ inside)")
            return 1
        return 0 if run(p)["verified"] else 1
    mods = candidates()
    if not mods:
        print("No mods to gather in", MODS)
        return 0
    for i, m in enumerate(mods, 1):
        print(f"  {i}. {m.name}")
    pick = input("Gather which (number, or a path to a mod folder)? ").strip()
    if pick.isdigit() and 1 <= int(pick) <= len(mods):
        return main([str(mods[int(pick) - 1])])
    return main([pick]) if pick else 0


if __name__ == "__main__":
    sys.exit(main())
