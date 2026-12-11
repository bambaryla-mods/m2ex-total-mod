"""Shared bits of orders_build (2026-11-29): paths, the manifest, text helpers."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))

SS = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(SS, "data")
BK = os.path.join(SD, "_backup_orders_2026-11-29")
MANIFEST = os.path.join(HERE, "manifest.json")
MODDB = os.path.join(SD, "unit_models", "battle_models.modeldb")
EDU = os.path.join(SD, "export_descr_unit.txt")
EDB = os.path.join(SD, "export_descr_buildings.txt")
UNITS_TXT = os.path.join(SD, "text", "export_units.txt")
DEST = "unit_models/_Units/orders"
FACS = ["commonwealth", "slave", "merc"]


def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {}


def save_manifest(m):
    json.dump(m, open(MANIFEST, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def rd(p, enc="latin-1"):
    return open(p, encoding=enc, newline="").read()


def wr(p, text, enc="latin-1"):
    """Write text; the caller has read the old content BEFORE (open('w') truncates first)."""
    open(p, "w", encoding=enc, newline="").write(text)


def backup(p, sub=""):
    import shutil
    d = os.path.join(BK, sub) if sub else BK
    os.makedirs(d, exist_ok=True)
    b = os.path.join(d, os.path.basename(p))
    if os.path.exists(p) and not os.path.exists(b):
        shutil.copy2(p, b)
    return b
