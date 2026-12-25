"""Own banner bearers of the two realms: the men of their own sets, carrying the realm's flag (dec03's way of building them).
usage: python -m new_realms.bearers [--apply]      then: units --apply (officer lines), no_tail_banners --apply --only "bearer_(num|sud)_" """
import json, os, shutil, sys
from PIL import Image
from . import common as C
sys.path.insert(0, os.path.join(C.ST, "unit_models"))
from dec03 import bearers as B
import modeldb

FS = os.path.join(C.ST, "unit_models", "flag_sources")
BODY = {"num": ("tw_skyrim_huscarles", "numeriil"), "sud": ("tw_camlorn_infantry", "sudmerigo")}


def flags():
    """the flag pictures beside the others, so no_tail_banners.py knows them on every later run"""
    man = os.path.join(FS, "officers_composed", "manifest.json"); C.backup(man); d = json.load(open(man, encoding="utf-8"))
    for _, f in BODY.values():
        im = Image.open(os.path.join(FS, "factions", f + ".png")).convert("RGB"); im.thumbnail((1260, 1260), Image.LANCZOS)
        im.save(os.path.join(FS, "officers_composed", f + ".png"))
        d[f] = {"kind": "flag", "fill": True}
    json.dump(d, open(man, "w", encoding="utf-8"), indent=1)


def main(argv):
    write = "--apply" in argv
    t = C.rd(C.MDB)
    E = {e["name"].lower(): e for e in modeldb.parse(t)[2]}
    kn = E.get("flag_knight_poland") or E["flag_knight_kingdom_poland"]
    B.flag_source = lambda E_, fk: (kn["att"][0][1], kn["lods"][0][0])           # any cloth: no_tail_banners paints ours over it
    B.BODIES = {k: v[0] for k, v in BODY.items()}
    B.OUT = "unit_models/_Units/ss63_realms/bearers"
    if write:
        C.game_closed(); flags()
    new = B.build({k: {(v[1], False)} for k, v in BODY.items()}, write)
    if not write:
        return
    from .models import install
    install(new); print("bearers in the modeldb")


if __name__ == "__main__":
    main(sys.argv[1:])
