"""Shared table + helpers of the two new realms (spec docs/superpowers/specs/2026-12-18-numeriil-sudmerigo-design.md)."""
import os, shutil, subprocess

TEXCONV = os.environ.get("TEXCONV", "texconv.exe")  # DirectXTex texconv: set TEXCONV to its full path, or put it on PATH

HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
SS = os.path.dirname(ST)
SD = os.path.join(SS, "data")
NUT = os.path.join(SS, "script", "ss63")
STRAT_DIR = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
BACKUP = os.path.join(SD, "_backup_new_realms_2026-12-18")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
TXT = os.path.join(SD, "text", "export_units.txt")
MDB = os.path.join(SD, "unit_models", "battle_models.modeldb")

# colours: primary, secondary. home: realm region id (map/world_sat/faction_moves.HOMES)
FACTIONS = {
    "numeriil": dict(template="anduin", name="Republic of Numeriil", short="Numeriil", adj="Numeriilic", home="Louisville",
                     icon="stormwind", cell=(3, 1, 0), banner="sqpujbv3rds81.png", colours=((6, 60, 168), (236, 190, 70))),
    "sudmerigo": dict(template="anduin", name="Crown of Sudmerigo", short="Sudmerigo", adj="Sudmerigan", home="Olinda",
                      icon="centaur", cell=(3, 0, 1), banner="tc70p0o5rds81.png", colours=((84, 42, 42), (225, 225, 225))),
}
NEW = list(FACTIONS)


def rd(path):
    """raw text, newlines kept: utf-16 when the file has a BOM, latin-1 otherwise"""
    raw = open(path, "rb").read()
    return raw[2:].decode("utf-16-le") if raw[:2] == b"\xff\xfe" else raw.decode("latin-1")


def wr(path, text):
    """same encoding as the file on disk, atomic, backed up first"""
    raw = open(path, "rb").read(2) if os.path.exists(path) else b""
    if raw:
        backup(path)
    data = b"\xff\xfe" + text.encode("utf-16-le") if raw == b"\xff\xfe" else text.encode("latin-1")
    with open(path + ".tmp_nr", "wb") as fh:
        fh.write(data)
    os.replace(path + ".tmp_nr", path)
    if os.path.exists(path + ".strings.bin"):
        os.remove(path + ".strings.bin")


def backup(path):
    """the first copy wins (relative layout under BACKUP)"""
    dst = os.path.join(BACKUP, os.path.relpath(path, SS))
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
    return dst


def game_closed():
    out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
    assert "m2ex" not in out, "M2EX is running"


def backup_outside(path):
    """first copy of a file that lives outside the mod (the unit viewer's settings)"""
    dst = os.path.join(BACKUP, "_outside", os.path.basename(path))
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)
