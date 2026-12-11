"""Mount_Camel textures (look-check 2026-11-24: 'Muhad Beastmasters have textureless camels'). SS6.3's own entry pointed
every faction row at unit_models/_Units/wardogs/textures/wardog.texture (pre-existing, before the DaC import). The mesh
is the vanilla camel (in the game's packs); DaC uses the vanilla camel textures, also in the packs.
usage: python camel_fix.py [--dry]      backup: data/_backup_me_lookcheck_2026-11-24"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "unit_models"))
from modeldb import parse, emit

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
DB = os.path.join(SD, "unit_models", "battle_models.modeldb")
BACKUP = os.path.join(SD, "_backup_me_lookcheck_2026-11-24")
TEX, NORM = "unit_models/Mounts/Camel/textures/camel.texture", "unit_models/Mounts/Camel/textures/camel_normal.texture"


def apply(dry):
    t = open(DB, encoding="latin-1", newline="").read()
    e = next(e for e in parse(t)[2] if e["name"].lower() == "mount_camel")
    e["tex"] = [(r[0], TEX, NORM, r[3]) for r in e["tex"]]
    print(f"Mount_Camel: {len(e['tex'])} rows -> {TEX}", "(dry)" if dry else "")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    dst = os.path.join(BACKUP, "battle_models.before_camel_fix.modeldb")
    if not os.path.exists(dst):
        shutil.copy2(DB, dst)
    s, end = e["span"]
    open(DB, "w", encoding="latin-1", newline="").write(t[:s] + emit(e) + t[end:])


if __name__ == "__main__":
    apply("--dry" in sys.argv)
