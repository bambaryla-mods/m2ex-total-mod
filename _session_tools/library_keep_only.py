"""Cut a UnitLibrary source down to the units with the given dictionaries (generalised roc_keep_only.py).

1. every other unit goes through unitlib.yeet.yeet_library (unit entries, cards, models only they used);
2. model entries no kept unit names (soldier/officer/armour_ug, by-name, its mount's model) are dropped too,
   then every file under unit_models/ and unit_sprites/ no remaining entry names;
3. the source's viewer to-delete marks are cleared.
usage: <toolkit>/runtime/python.exe library_keep_only.py <Source> <dict1,dict2,...> [--apply]
2026-12-11: TESTWUP_Enhanced Argonian_Lumbermen,Argonian_Swordsmen,Thrafey,Khulari,Montalion,Garlythi,Vraseth
(their Merc_ twins share the dictionary and the models, so they stay too).
"""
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

BLANK = "5 blank " + " ".join("0 0 0 1 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0".split())


def main(source, dicts, apply):
    lib = GAME / "UnitLibrary" / source
    data = lib / "data"
    want = {d.lower() for d in dicts}
    e = edu_mod.parse_file(data / "export_descr_unit.txt")
    have = {u.type: (u.dictionary or "").lower() for u in e.main_units}
    keep_types = {t for t, d in have.items() if d in want}
    missing = want - {have[t] for t in keep_types}
    assert not missing, f"dictionaries not in the EDU: {missing}"
    gone = sorted(set(have) - keep_types)
    print(f"{len(have)} units: keep {len(keep_types)} {sorted(keep_types)}, remove {len(gone)}")
    if not apply:
        return
    print("yeet:", yeet.yeet_library(lib, gone))

    e = edu_mod.parse_file(data / "export_descr_unit.txt")
    mounts = Mod(lib).mounts
    keep = set()
    for u in e.units:
        keep |= set(u.model_names())
        keep |= {u.type.lower(), (u.dictionary or "").lower()}
        if u.mount and u.mount in mounts:
            keep.add(mounts[u.mount])
    db_path = data / "unit_models" / "battle_models.modeldb"
    db = mdb.parse_text(db_path.read_text(encoding=mdb.ENCODING))
    before = len(db.entries)
    first = db.entries[0]
    db.entries = [x for x in db.entries if x.name.lower() in keep]
    if not db.blank_raw and db.entries and db.entries[0] is not first:
        # no 'blank' sentinel: the game (and the reader) pad the FIRST entry; the padded one is gone and the new
        # first is unpadded, so put the vanilla sentinel in front (2026-12-11: this broke TESTWUP's modeldb once)
        db.blank_raw = BLANK + "\n"
    tmp = db_path.with_suffix(".tmp")
    tmp.write_text(db.to_text(), encoding=mdb.ENCODING)
    assert len(mdb.parse_text(tmp.read_text(encoding=mdb.ENCODING)).entries) == len(db.entries)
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
        for dirpath, _d, files in os.walk(data / top):
            for f in files:
                p = Path(dirpath) / f
                rel = norm(str(p.relative_to(data)).replace("\\", "/"))
                if rel.endswith(".modeldb") or rel in still:
                    continue
                stem = os.path.splitext(rel)[0]
                if "_" in stem and stem.rsplit("_", 1)[0] in spr_stems and stem.rsplit("_", 1)[1].isdigit():
                    continue                                    # sprite page of a kept .spr
                b += p.stat().st_size
                os.chmod(p, 0o666)
                p.unlink()
                n += 1
    for top in ("unit_models", "unit_sprites"):
        for dirpath, _dirs, _files in sorted(os.walk(data / top), key=lambda t: -len(t[0])):
            if not os.listdir(dirpath):
                os.rmdir(dirpath)
    print(f"files removed: {n} ({b / 2**30:.2f} GB)")

    for m in [m for m in marks.load()["to_delete"] if m["source"] == source]:
        marks.set_mark(source, m["type"], m.get("name", ""), False)
    print(source, "marks cleared")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--apply"]
    main(args[0], args[1].split(","), "--apply" in sys.argv)
