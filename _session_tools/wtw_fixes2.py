"""Second round for UnitLibrary/WTW (user 2026-12-13): Gnoll Wardens, Gnolls and Iron Dwarf Steelguards go, and the shield of
the Knights of Tyr moves off the arm (wtw_polish skips that model; the other shields are in unit_models/wtw_grips.json).

    <toolkit>/runtime/python.exe wtw_fixes2.py --dry     what would go
    <toolkit>/runtime/python.exe wtw_fixes2.py           apply (once; everything touched goes to a zip beside UnitLibrary first)
then wtw_polish.py --stage and --install.
"""
import datetime
import json
import re
import sys
import zipfile
from array import array
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wtw_fixes as F  # noqa: E402
from wtw_fixes import DATA, EDU, TYR, W, bump, files_of, mdb, mesh, rd, span, wr, yeet  # noqa: E402
from unitlib import marks  # noqa: E402

ZIP = DATA.parents[2] / "WTW_fixes2_backup_2026-12-13.zip"
UNITS = {"Gnoll Spear Slaves": "gnoll_spear_slaves", "Gnoll Slaves": "gnoll_slaves", "Iron Dwarf Steelguards": "iron_dwarf_Steelguards"}
MODELS = [d.lower() for d in UNITS.values()]
TYR_OUT = .05
RIGS = W.K.HERE / "unit_models/wtw_fit_rigs.json"


def without(t):
    for n in MODELS:
        a, b = span(t, n)
        t = bump(t[:a] + t[b:], -1)
    return t


def main(dry):
    assert not ZIP.exists(), "already applied"
    old = {p: rd(p) for p in (W.DB_KEEP, W.DB)}
    new = {p: without(t) for p, t in old.items()}
    ent = {p: (mdb.parse_text(old[p]).entries, mdb.parse_text(new[p]).entries) for p in old}
    for a, b in ent.values():
        assert [x.name for x in b] == [x.name for x in a if x.name.lower() not in MODELS] and len(b) == len(a) - len(MODELS)
    edu = rd(EDU)
    edu2 = edu
    for u in UNITS:
        edu2, n = re.subn(rf"^type +{u}[ \t]*\r?\n.*?(?=^type |\Z)", "", edu2, flags=re.S | re.M)
        assert n == 1, u
    assert not re.search(r"^(soldier|officer|armour_ug_models)\s.*\b(" + "|".join(MODELS) + r")\b", edu2, re.M | re.I)
    a, b = ent[W.DB_KEEP]
    still = files_of(b) | files_of(ent[W.DB][1])                 # the sharpened sheets go with wtw_polish --install
    gone = [DATA / f for f in sorted(files_of([x for x in a if x.name.lower() in MODELS]) - still)]
    gone += [W.keep(p) for p in gone if W.keep(p).exists()]
    gone = [p for p in gone if p.exists()] + yeet._cards(DATA, set(MODELS))
    print(*[str(p.relative_to(DATA)) for p in gone], sep="\n")
    if dry:
        return
    lib = DATA.parent / "library.json"
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in [*old, EDU, DATA / TYR, lib, *gone]:
            z.write(p, p.relative_to(DATA.parent))
    m = mesh.read_mesh(DATA / TYR, layout=True)
    pos = np.array(m.positions, "f4").reshape(-1, 3)
    v = np.unique(np.concatenate([np.array(g.indices, int) for g in m.groups if g.name == "Shield"]))
    other = np.unique(np.concatenate([np.array(g.indices, int) for g in m.groups if g.name != "Shield"]))
    assert len(v) and not np.isin(v, other).any()
    pos[v, 1] += TYR_OUT
    m.positions = array("f", pos.ravel().tolist())
    mesh.write_mesh(m, DATA / TYR)
    for p, t in new.items():
        wr(p, t)
    wr(EDU, edu2)
    for p in gone:
        p.unlink()
    rigs = json.loads(RIGS.read_text())
    for n in MODELS:
        rigs["models"].pop(n)
    RIGS.write_text(json.dumps(rigs))
    meta = json.loads(lib.read_text(encoding="utf-8"))
    at = datetime.datetime.now().isoformat(timespec="seconds")
    meta["yeeted"] += [{"type": u, "dictionary": d, "at": at} for u, d in UNITS.items()]
    lib.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for u in UNITS:
        marks.set_mark("WTW", u, "", False)
    print(f"removed {len(UNITS)} units, {len(MODELS)} models, {len(gone)} files; kept in {ZIP.name}")


if __name__ == "__main__":
    main("--dry" in sys.argv)
