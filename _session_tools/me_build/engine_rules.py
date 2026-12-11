"""Unit rules the engine only enforces when it CREATES a unit (in battle, recruitment, spawning) - the startup load never
complains. Found by the look-check (2026-11-24): 'Unit_db error: elephant units may not have officers' made ME_Look_4
abort (me_lindon_chariot could not be created).
- elephant_officers(): units on an elephant-class mount (chariots, wolves, war wagons, ...) that have officer lines.
usage: python engine_rules.py [--dry]      strips those officer lines; backup data/_backup_me_lookcheck_2026-11-24"""
import os, re, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
EDU, MOUNT = os.path.join(SD, "export_descr_unit.txt"), os.path.join(SD, "descr_mount.txt")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
rd = lambda p: open(p, encoding="latin-1", newline="").read()


def elephant_mounts():
    out = set()
    for blk in re.split(r"(?m)^(?=type\s)", rd(MOUNT)):
        m, c = re.match(r"type[ \t]+([^;\r\n]+)", blk), re.search(r"(?m)^class[ \t]+(\S+)", blk)
        if m and c and c.group(1).lower() == "elephant":
            out.add(m.group(1).strip().lower())
    return out


def mount_classes():
    """mount type (lower) -> its class (horse, camel, elephant)."""
    out = {}
    for blk in re.split(r"(?m)^(?=type\s)", rd(MOUNT)):
        m, c = re.match(r"type[ \t]+([^;\r\n]+)", blk), re.search(r"(?m)^class[ \t]+(\S+)", blk)
        if m and c:
            out[m.group(1).strip().lower()] = c.group(1).lower()
    return out


_fit = {}


def officers_fitting(officers, mount):
    """The officers whose model has an entry for the unit's mount class ('none' on foot); the rest would be drawn in
    the wrong pose or not at all (a ballista crewman on Stag Riders, a horse-only model on foot)."""
    if "ents" not in _fit:
        sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
        from modeldb import parse
        _fit["ents"] = {}
        for e in parse(rd(os.path.join(SD, "unit_models", "battle_models.modeldb")))[2]:
            _fit["ents"].setdefault(e["name"].lower(), {q["type"].lower() for q in e["mounts"]})
        _fit["cls"] = mount_classes()
    need = _fit["cls"].get((mount or "").lower(), "none") if mount else "none"
    return [o for o in officers if need in _fit["ents"].get(o.lower(), set())]


def _blocks(text):
    out = {}
    for b in re.split(r"(?=^type\s)", text, flags=re.M):
        m = re.match(r"type\s+(.*?)\s*(;.*)?\r?$", b.split("\n")[0])
        if m:
            out.setdefault(m.group(1), b)
    return out


def _mount(b):
    m = re.search(r"(?m)^mount[ \t]+([^;\r\n]+)", b)
    return m.group(1).strip().lower() if m else ""


def elephant_officers():
    el = elephant_mounts()
    return sorted(t for t, b in _blocks(rd(EDU)).items() if _mount(b) in el and re.search(r"(?m)^officer[ \t]", b))


def apply(dry):
    bad = elephant_officers()
    print("elephant-class units with officers:", bad, "(dry)" if dry else "")
    if dry or not bad:
        return
    edu = rd(EDU)
    B = _blocks(edu)
    for t in bad:
        edu = edu.replace(B[t], re.sub(r"(?m)^officer[ \t][^\r\n]*\r?\n", "", B[t]), 1)
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "export_descr_unit.before_engine_rules.txt")
    if not os.path.exists(dst):
        shutil.copy2(EDU, dst)
    open(EDU, "w", encoding="latin-1", newline="").write(edu)


if __name__ == "__main__":
    apply("--dry" in sys.argv)
