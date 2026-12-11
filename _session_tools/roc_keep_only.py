"""UnitLibrary/ROC_LMA_IX: keep ONLY the units the user marked in the viewer (user 2026-12-05: "the ones i
marked as delete - i want them kept, all others get the shaft") plus a few unit-less character models.

1. every other unit goes through unitlib.yeet.yeet_library (unit entries, cards, models only they used);
2. model entries no kept unit names (soldier/officer/armour_ug, by-name, its mount's model) and not in EXTRA
   are dropped too, then every file under unit_models/ and unit_sprites/ no remaining entry names;
3. the ROC marks are cleared (they are "to delete" marks: left in place, a later yeet would kill the keepers).
usage: <toolkit>/runtime/python.exe roc_keep_only.py [--apply]
"""
import json
import os
import sys
from pathlib import Path

GAME = Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War")
TK = GAME / "mods" / "Medieval2-GUI-Toolkit"
sys.path.insert(0, str(TK))
from unittransfer import edu as edu_mod  # noqa: E402
from unittransfer import modeldb as mdb  # noqa: E402
from unittransfer.mod import Mod  # noqa: E402
from unitlib import marks, yeet  # noqa: E402
from unitlib.paths import norm  # noqa: E402

SOURCE = "ROC_LMA_IX"
LIB = GAME / "UnitLibrary" / SOURCE
DATA = LIB / "data"
# user 2026-12-05: "keep also bul_general, hun general but give him hun_captain's shield, rhd general,
# spn_general, ath_captain, byzantine captain" (hun_general's shield: SS6.3/_session_tools/unit_models/hun_general_shield.py)
EXTRA = {"bul_general", "hun_general", "rhd_general", "spn_general", "ath_captain", "byzantine_captain"}


def main(apply):
    keep_types = {m["type"] for m in marks.load()["to_delete"] if m["source"] == SOURCE}
    e = edu_mod.parse_file(DATA / "export_descr_unit.txt")
    have = {u.type for u in e.main_units}
    missing = keep_types - have
    assert not missing, f"marked units not in the EDU: {missing}"
    gone = sorted(have - keep_types)
    print(f"{len(have)} units: keep {len(keep_types)}, remove {len(gone)}")
    if not apply:
        return
    s = yeet.yeet_library(LIB, gone)
    print("yeet:", s)

    # second pass: model entries no kept unit needs
    e = edu_mod.parse_file(DATA / "export_descr_unit.txt")
    kept = e.units
    mounts = Mod(LIB).mounts
    keep = set(EXTRA)
    for u in kept:
        keep |= set(u.model_names())
        keep |= {u.type.lower(), (u.dictionary or "").lower()}
        if u.mount and u.mount in mounts:
            keep.add(mounts[u.mount])
    db_path = DATA / "unit_models" / "battle_models.modeldb"
    db = mdb.parse_text(db_path.read_text(encoding=mdb.ENCODING))
    names = {x.name.lower() for x in db.entries}
    lost = EXTRA - names
    assert not lost, f"EXTRA models missing: {lost}"
    before = len(db.entries)
    db.entries = [x for x in db.entries if x.name.lower() in keep]
    tmp = db_path.with_suffix(".tmp")
    tmp.write_text(db.to_text(), encoding=mdb.ENCODING)
    os.replace(tmp, db_path)
    print(f"model entries {before} -> {len(db.entries)}")

    still = set()
    for x in db.entries:
        for r in list(x.mesh_files()) + list(x.texture_files()):
            r = norm(r or "")
            if r and r != "0":
                still.add(r)
                stem, ext = os.path.splitext(r)
                if ext in yeet.SIBLINGS:
                    still.add(stem + yeet.SIBLINGS[ext])
    spr_stems = {os.path.splitext(r)[0] for r in still if r.endswith(".spr")}
    n = b = 0
    for top in ("unit_models", "unit_sprites"):
        for dirpath, _d, files in os.walk(DATA / top):
            for f in files:
                p = Path(dirpath) / f
                rel = norm(str(p.relative_to(DATA)).replace("\\", "/"))
                if rel.endswith(".modeldb") or rel.endswith(".before_hunshield") or rel in still:
                    continue
                stem = os.path.splitext(rel)[0]
                if "_" in stem and stem.rsplit("_", 1)[0] in spr_stems and stem.rsplit("_", 1)[1].isdigit():
                    continue                                    # sprite page of a kept .spr
                b += p.stat().st_size
                os.chmod(p, 0o666)                              # some ROC files are read-only
                p.unlink()
                n += 1
    for top in ("unit_models", "unit_sprites"):                 # empty folders
        for dirpath, dirs, files in sorted(os.walk(DATA / top), key=lambda t: -len(t[0])):
            if not os.listdir(dirpath):
                os.rmdir(dirpath)
    print(f"files removed: {n} ({b / 2**30:.2f} GB)")

    for m in [m for m in marks.load()["to_delete"] if m["source"] == SOURCE]:
        marks.set_mark(SOURCE, m["type"], m.get("name", ""), False)
    print("ROC marks cleared")


if __name__ == "__main__":
    main("--apply" in sys.argv)
