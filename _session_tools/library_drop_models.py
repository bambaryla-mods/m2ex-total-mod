"""Drop model entries from a UnitLibrary source; units that named them wear the nearest kept model of their own
armour_ug_models list instead (levels stay, the list keeps its length), then files no remaining entry names go.
usage: <toolkit>/runtime/python.exe library_drop_models.py <Source> <model1,model2,...> [--apply]
2026-12-11: BOTETv3 he_spearmen,he_spearmen_ug1,he_spearmen_ug2,high_elf_archers,high_elf_archers_ug1,
high_elf_archers_ug2,fabius_de_warrior,fabius_de_spearmen (only the Draugr-head levels stay).
"""
import os
import re
import shutil
import sys
from pathlib import Path

GAME = Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War")
sys.path.insert(0, str(GAME / "mods" / "Medieval2-GUI-Toolkit"))
from unittransfer import modeldb as mdb  # noqa: E402
from unitlib import yeet  # noqa: E402
from unitlib.paths import norm  # noqa: E402

BLANK = "5 blank " + " ".join("0 0 0 1 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0".split())


def edu_rewrite(text, drop):
    """(new text, [changes]): armour_ug_models / soldier lines of units naming a dropped model"""
    out, changes = [], []
    blocks = re.split(r"(?m)^(?=type\s)", text)
    for b in blocks:
        m = re.search(r"(?m)^armour_ug_models[ \t]+(.+?)[ \t]*$", b)
        models = [x.strip() for x in m.group(1).split(",")] if m else []
        if any(x.lower() in drop for x in models):
            keep = [x for x in models if x.lower() not in drop]
            assert keep, f"every model of a unit would go: {models}"
            new = []
            for i, x in enumerate(models):
                if x.lower() in drop:      # nearest kept model, earlier ones first
                    x = min(keep, key=lambda k: (abs(models.index(k) - i), models.index(k) > i))
                new.append(x)
            b = b[:m.start(1)] + ", ".join(new) + b[m.end(1):]
            changes.append((re.match(r"type\s+(.+?)\s*$", b, re.M).group(1), models, new))
        s = re.search(r"(?m)^soldier[ \t]+([^,\s]+)", b)
        if s and s.group(1).lower() in drop:
            assert s.group(1).lower() in [x.lower() for x in models], "soldier model not in its armour_ug_models"
            b = b[:s.start(1)] + new[0] + b[s.end(1):]
            changes.append(("  soldier", s.group(1), new[0]))
        out.append(b)
    return "".join(out), changes


def main(source, models, apply):
    data = GAME / "UnitLibrary" / source / "data"
    drop = {x.lower() for x in models}
    edu_p = data / "export_descr_unit.txt"
    raw = edu_p.read_bytes()
    text = raw.decode("latin-1")
    new_text, changes = edu_rewrite(text, drop)
    for c in changes:
        print(c)
    assert not re.search(r"(?m)^(soldier|armour_ug_models|officer)[ \t].*\b(" + "|".join(map(re.escape, drop)) + r")\b",
                         new_text, re.I), "a dropped model is still named in the EDU"
    db_p = data / "unit_models" / "battle_models.modeldb"
    db = mdb.parse_text(db_p.read_text(encoding=mdb.ENCODING))
    have = {e.name.lower() for e in db.entries}
    assert drop <= have, f"not in the modeldb: {drop - have}"
    if not apply:
        return
    shutil.copy2(edu_p, str(edu_p) + ".before_drop_models")
    shutil.copy2(db_p, str(db_p) + ".before_drop_models")
    edu_p.write_bytes(new_text.encode("latin-1"))
    first = db.entries[0]
    db.entries = [e for e in db.entries if e.name.lower() not in drop]
    if not db.blank_raw and db.entries[0] is not first:
        db.blank_raw = BLANK + "\n"            # the padded first entry went: see library_keep_only.py
    tmp = db_p.with_suffix(".tmp")
    tmp.write_text(db.to_text(), encoding=mdb.ENCODING)
    assert len(mdb.parse_text(tmp.read_text(encoding=mdb.ENCODING)).entries) == len(db.entries)
    os.replace(tmp, db_p)
    print("model entries ->", len(db.entries))
    still = set()
    sources = list(db.entries)
    kept = {e.name.lower() for e in db.entries}
    for bak in (data / "unit_models").glob("battle_models.modeldb.before_*"):
        if bak.name.endswith(".before_drop_models"):
            continue
        # rebuild tools (draugrhead*.py) read the originals of entries still here from their backup modeldb
        sources += [e for e in mdb.parse_text(bak.read_text(encoding=mdb.ENCODING)).entries if e.name.lower() in kept]
    for x in sources:
        for r in list(x.mesh_files()) + list(x.texture_files()):
            r = norm(r or "")
            if r and r != "0":
                still.add(r)
                stem, ext = os.path.splitext(r)
                if ext in yeet.SIBLINGS:
                    still.add(stem + yeet.SIBLINGS[ext])
    n = b = 0
    for dirpath, _d, files in os.walk(data / "unit_models"):
        for f in files:
            p = Path(dirpath) / f
            rel = norm(str(p.relative_to(data)).replace("\\", "/"))
            if ".modeldb" in rel or rel in still or not rel.endswith((".mesh", ".texture", ".dds", ".tga")):
                continue
            b += p.stat().st_size
            p.unlink()
            n += 1
    print(f"files removed: {n} ({b / 2**20:.0f} MB)")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--apply"]
    main(args[0], args[1].split(","), "--apply" in sys.argv)
