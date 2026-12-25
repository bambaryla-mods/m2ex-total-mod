"""Add the refitted Warcraft footmen (unit_models/wtw_refit.py) to UnitLibrary/WTW as two extra units beside "Footmen".

    <toolkit>/runtime/python.exe wtw_refit_install.py            install / rebuild the meshes
    <toolkit>/runtime/python.exe wtw_refit_install.py --remove   take both units out again
Originals are never changed; every run first removes what an earlier run added.
"""
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unit_models"))
import wtw_refit as R  # noqa: E402
from unittransfer import modeldb as mdb  # noqa: E402

DATA = Path(__file__).resolve().parents[3] / "UnitLibrary" / "WTW" / "data"
EDU, DB = DATA / "export_descr_unit.txt", DATA / "unit_models" / "battle_models.modeldb"
TXT = DATA / "text" / "export_units.txt"
HUMAN = "unit_models/_Units/warcraft/human/"
LOOKS = {"medieval": "Footmen Refit Medieval", "warcraft": "Footmen Refit Warcraft"}
MESHES = {1: "footman_base", 2: "footman_upg_2", 3: "footman_upg_3", 4: "footman_upg_4"}
E = "latin-1"


def rd(p, enc=E):
    with open(p, encoding=enc, newline="") as f:
        return f.read()


def wr(p, s, enc=E):
    with open(p, "w", encoding=enc, newline="") as f:
        f.write(s)


def entry_span(t, name):
    i = t.index(f"\n{len(name)} {name}") + 1
    r = mdb._Reader(t)
    r.i = i
    mdb._read_entry(r)
    j = r.i
    while t[j] in " \r\n":
        j += 1
    return i, j


def bump(t, by):
    """the entry count is the 6th number after the archive's magic string"""
    m = re.match(r"(\ufeff|ï»¿)?\d+ serialization::archive(?:\s+-?\d+){5}\s+(\d+)", t)
    return t[:m.start(2)] + str(int(m.group(2)) + by) + t[m.end(2):]


def main(remove):
    db, edu, txt = rd(DB), rd(EDU), rd(TXT, "utf-16")
    nl = "\r\n" if "\r\n" in edu else "\n"
    for look, typ in LOOKS.items():
        dic = typ.replace(" ", "_")
        for k in MESHES:
            n = f"footmen_refit_{look}_{k}"
            if f"\n{len(n)} {n}" in db:
                a, b = entry_span(db, n)
                db = bump(db[:a] + db[b:], -1)
        edu = re.sub(rf"type +{typ}\r?\n.*?(?=^type |\Z)", "", edu, flags=re.S | re.M)
        txt = re.sub(rf"^\{{{dic}(_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", txt, flags=re.M)
        for c in list((DATA / "ui").rglob(f"#{dic}.tga")) + list((DATA / "ui").rglob(f"{dic}_info.tga")):
            c.unlink()
        for c in (DATA / HUMAN).glob(f"refit_{look}_*.mesh"):
            c.unlink()
    if not remove:
        block = re.search(r"^type +Footmen\r?\n.*?(?=^type )", edu, re.S | re.M).group(0)
        for look, typ in LOOKS.items():
            dic = typ.replace(" ", "_")
            new = re.sub(r"^type( +)Footmen", rf"type\g<1>{typ}", block, flags=re.M)
            new = re.sub(r"^dictionary( +)Footmen[^\r\n]*", rf"dictionary\g<1>{dic}      ; {typ}", new, flags=re.M)
            for k, src in MESHES.items():
                name, mesh = f"footmen_refit_{look}_{k}", f"{HUMAN}refit_{look}_{src}_lod0.mesh"
                R.mesh.write_mesh(R.refit(str(DATA / HUMAN / f"{src}_lod0.mesh"), look), str(DATA / mesh))
                old = f"human_footmen_arm_upg_{k}"
                a, b = entry_span(db, old)
                e = db[a:b].replace(f"{len(old)} {old}", f"{len(name)} {name}", 1)
                e, hits = re.subn(r"\d+ \S+\.mesh", f"{len(mesh)} {mesh}", e)
                assert hits, old
                db = bump(db[:b] + e + db[b:], 1)
                new = new.replace(old, name)
            edu = edu.rstrip() + nl * 2 + new
            tail = "" if txt.endswith("\n") else "\r\n"
            txt += (f"{tail}{{{dic}}}{typ}\r\n{{{dic}_descr}}Footmen moved onto the medieval rig ({look} proportions).\r\n"
                    f"{{{dic}_descr_short}}Refit test\r\n")
            for c in list((DATA / "ui" / "units").rglob("#Footmen.tga")):
                shutil.copy2(c, c.with_name(f"#{dic}.tga"))
            for c in list((DATA / "ui" / "unit_info").rglob("Footmen_info.tga")):
                shutil.copy2(c, c.with_name(f"{dic}_info.tga"))
    mdb.parse_text(db)                                          # must still read strictly before anything is written
    wr(DB, db)
    wr(EDU, edu)
    wr(TXT, txt, "utf-16")
    print("removed" if remove else "installed", ", ".join(LOOKS.values()))


if __name__ == "__main__":
    main("--remove" in sys.argv)
