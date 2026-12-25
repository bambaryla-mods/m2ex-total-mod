"""Take the orcs SS6.3 now has (and the dropped Orc Archers) out of UnitLibrary/WTW (user 2026-12-13: "models/units we already use
should be dropped from WTW"). Orc Skeletons stay.

    <toolkit>/runtime/python.exe tanarukk_orcs/library.py [--dry]     (once; everything touched goes to a zip beside UnitLibrary)

models.py builds from these files: to run it again, unpack the zip into UnitLibrary/WTW first.
"""
import datetime
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wtw_fixes import DATA, EDU, W, bump, files_of, mdb, rd, span, wr, yeet  # noqa: E402
from unitlib import marks  # noqa: E402

ZIP = DATA.parents[2] / "WTW_orcs_backup_2026-12-13.zip"
UNITS = {"Orc Peons": "Orc_Peons", "Orc Spearmen": "Orc_Spearmen", "Orc Warriors": "Orc_Warriors",
         "Orc Spearthrowers": "Orc_Spearthrowers", "Blackrock Destroyers": "Blackrock_Destroyers", "Korkron": "Korkron",
         "Orc Shamans": "orc_shamans", "Orc Archers": "Orc_Archers"}
MODELS = ["orc_peons", "orc_spearmens", "orc_spearmensu", "orc_warriors_new", "orc_spearthrowers", "blackrock_destroyers",
          "blackrock_general", "korkron", "korkron_general", "orc_shamans", "orc_archers", "orc_banner_carrier"]
NOTES = [W.K.HERE / "unit_models" / f for f in ("wtw_fit_rigs.json", "wtw_grips.json")]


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
    edu2 = rd(EDU)
    for u in UNITS:
        edu2, n = re.subn(rf"^type +{u}[ \t]*\r?\n.*?(?=^type |\Z)", "", edu2, flags=re.S | re.M)
        assert n == 1, u
    assert not re.search(r"^(soldier|officer|armour_ug_models)\s.*\b(" + "|".join(MODELS) + r")\b", edu2, re.M | re.I)
    gone = {DATA / f for f in set.union(*(files_of([x for x in a if x.name.lower() in MODELS]) - files_of(b) for a, b in ent.values()))}
    still = {DATA / f for f in files_of(ent[W.DB_KEEP][1]) | files_of(ent[W.DB][1])}
    gone = sorted(gone - still)
    gone += [W.keep(p) for p in gone if W.keep(p).exists()]
    gone = [p for p in gone if p.exists()] + yeet._cards(DATA, {d.lower() for d in UNITS.values()})
    print(*[str(p.relative_to(DATA)) for p in gone], sep="\n")
    print(len(gone), "files,", sum(p.stat().st_size for p in gone) // 2**20, "MB")
    if dry:
        return
    lib = DATA.parent / "library.json"
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in [*old, EDU, lib, *gone]:
            z.write(p, p.relative_to(DATA.parent))
        for p in NOTES:
            z.write(p, p.name)
    assert zipfile.ZipFile(ZIP).testzip() is None
    for p, t in new.items():
        wr(p, t)
    wr(EDU, edu2)
    for p in gone:
        p.unlink()
    rigs = json.loads(NOTES[0].read_text())
    for n in MODELS:
        rigs["models"].pop(n, None)
    NOTES[0].write_text(json.dumps(rigs))
    t = NOTES[1].read_text()                                      # hand-laid lines: only the entries go
    d = {k: v for k, v in json.loads(t).items() if k not in MODELS}
    t = re.sub(r'(?ms)^ "(?:' + "|".join(MODELS) + r')": .*?\],?\n(?= "|\}|$)', "", t)
    t = re.sub(r"\],\s*\}\s*$", "]\n}\n", t)
    assert json.loads(t) == d
    NOTES[1].write_text(t)
    meta = json.loads(lib.read_text(encoding="utf-8"))
    at = datetime.datetime.now().isoformat(timespec="seconds")
    meta["yeeted"] += [{"type": u, "dictionary": d, "at": at} for u, d in UNITS.items()]
    lib.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    for u in UNITS:
        marks.set_mark("WTW", u, "", False)
    print(f"removed {len(UNITS)} units, {len(MODELS)} models; kept in {ZIP.name}")


if __name__ == "__main__":
    main("--dry" in sys.argv)
