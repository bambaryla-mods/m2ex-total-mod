"""User 2026-12-03 (battle look): Town Watch, Wall Guard, Army Longswords had bad textures. Every OiM2 import taken
from the 'saxons' row got pike_merc_poland + the vanilla "Final European Light" attachment set, which don't fit these
meshes. Re-point them to a row that fits (texpreview of every row, scratchpad tw/sheet*.png): the model's own sheet
where OiM2 has one. Then the grafts / darkened copies built on them are rebuilt (dec03.burgher.build_models).
rondashier1550 never had a saxons row (it fell back to the clean slave sheet) and stays.
usage: python -m dec03.retex [--apply]"""
import sys
from dec03.common import *
from modeldb import parse, emit
import medm_import as mi
from dec03.imports import O, name

# round 2 (user 2026-12-03, Hold Guard "face on the shield"): avangard1550_p and rondashier1550 have their OWN sheets
# (byzantium avangard1550p_att / france rondash_fr); the borrowed halberdier/musketeer sheets put other art under the
# bucklers (dec03.test_review shield_grey)
RETEX = {"rundashir1550": "byzantium", "avangard1550_p": "byzantium", "halberdier_1550": "france",
         "master_new": "normans", "pikemen1550": "moors", "rondashier1550": "france",
         "shevoleger1550": "france"}     # round 4: lancer sheet put a face on the helmet (dec03.round4 also fixes _foot)
DERIVED = [P + "wallg_avangard", P + "wallg_rundashir", P + "wallg_rondashier", P + "townwatch",
           P + "armypike_karabiners6", P + "armypike_shevoleger1550"]
DERIVED += [n + "_blk" for n in (P + "avangard1550_p", P + "rundashir1550", P + "rondashier1550", P + "halberdier_1550",
                                 P + "wallg_avangard", P + "wallg_rundashir", P + "wallg_rondashier", P + "townwatch")]


def drop(t, names):
    count, _, ents = parse(t)
    gone = [e for e in ents if e["name"] in names]
    for e in sorted(gone, key=lambda e: -e["span"][0]):
        s, u = e["span"]
        while u < len(t) and t[u] in " \r\n":
            u += 1
        t = t[:s] + t[u:]
    count2, (c0, c1), _ = parse(t)
    t = t[:c0] + str(count - len(gone)) + t[c1:]
    c3, _, E3 = parse(t)
    assert c3 == count - len(gone) and len(E3) + 1 == c3
    return t, [e["name"] for e in gone]


def main(apply):
    t = rd(MODDB)
    count, _, ents = parse(t)
    E = {e["name"]: e for e in ents}
    files, warn = {}, []
    for src, slot in RETEX.items():
        ne = mi.import_model(O, src, slot, name(src), FACS, DEST, files, warn)
        print(src, slot, "->", ne["tex"][0][1], "|", ne["att"][0][1] if ne["att"] else None)
    for w in warn:
        print("warn:", w)
    if not apply:
        return
    for src, slot in sorted(RETEX.items(), key=lambda kv: -E[name(kv[0])]["span"][0]):
        old = E[name(src)]
        ne = mi.import_model(O, src, slot, name(src), FACS, DEST, {}, [])
        e2 = dict(old, tex=ne["tex"], att=ne["att"])       # mounts and mesh stay
        s0, s1 = old["span"]
        txt = emit(e2)
        if not t[s0:s1].endswith("\r\n") and txt.endswith(" \r\n"):
            txt = txt[:-3]
        t = t[:s0] + txt + t[s1:]
    c2, _, E2 = parse(t)
    assert c2 == count and len(E2) + 1 == c2
    t, gone = drop(t, set(DERIVED))
    print("dropped for rebuild:", gone)
    for src, dst in files.items():
        d = os.path.join(SD, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(src, d)
    from regional_batch.models import _fix_dds
    log = []
    for dst in files.values():
        _fix_dds(os.path.join(SD, dst), log)
    wr(MODDB, t)
    print(len(files), "files copied,", len(log), "dds headers fixed")
    import dec03.burgher as BG
    BG.build_models(True)


if __name__ == "__main__":
    main("--apply" in sys.argv)
