"""Late Game Line: shared file helpers (backup once, read-then-write: tooling-truncate-before-read)."""
import os, re, shutil, json
from late_line.spec import SD, BK, ST

EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
UNITS_TXT = os.path.join(SD, "text", "export_units.txt")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")


def backup(path):
    os.makedirs(BK, exist_ok=True)
    rel = os.path.relpath(path, SD) if os.path.abspath(path).startswith(SD) else os.path.basename(path)
    dst = os.path.join(BK, rel.replace(os.sep, "__"))
    if not os.path.exists(dst):
        shutil.copy2(path, dst)


def rd(path, enc="latin-1"):
    with open(path, encoding=enc, newline="") as f:
        return f.read()


def wr(path, text, enc="latin-1"):
    assert text, path
    backup(path)
    with open(path, "w", encoding=enc, newline="") as f:
        f.write(text)


def state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1)


def nl(t):
    return "\r\n" if "\r\n" in t else "\n"
