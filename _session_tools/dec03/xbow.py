"""User 2026-12-03: Polish Heavy Crossbows stood on Pospolite bow models - "give them crossbows instead of bows".
The vanilla Crossbowmen crossbow ("crossbow_25"; _26 straddles u=0.5) replaces the bow groups (build_gunmen); the knife stays the sidearm.
-> d3_pos_bows{1,2}_xbow (ss63_custom), EDU soldier + armour_ug_models. usage: python -m dec03.xbow [--apply]"""
import sys
from dec03.common import *
from modeldb import parse

BODIES = {"pospolite_bows1": P + "pos_bows1_xbow", "pospolite_bows2": P + "pos_bows2_xbow"}
UNIT = "Polish Heavy Crossbows"
STAGE = os.path.join(ST, "unit_models", "_stage_dec03_xbow")
CUSTOM = os.path.join(SD, "unit_models", "_Units", "ss63_custom")


def build():
    import build_gunmen as bg
    E = {e["name"]: e for e in parse(rd(MODDB))[2]}
    from dec03 import graft as G
    d = E["Crossbowmen"]
    tex = next(x for x in d["tex"] if x[0] == "merc")
    att = next(x for x in d["att"] if x[0] == "merc")

    def loose(rel):         # vanilla textures sit in the packs: graft's pack cache holds a loose copy
        G._tex(rel)
        p = G._p(rel)
        return p if os.path.exists(p) else os.path.join(G.CACHE, rel.replace("\\", "/").replace("/", "__"))
    bg.GUNS["pol_xbow"] = dict(model=d["name"], mesh=d["lods"][0][0], group="crossbow_25", mount=dict(d["mounts"][0]),
                               body=loose(tex[1]), att=loose(att[1]),
                               body_norm=loose(tex[2]), att_norm=loose(att[2]))
    if os.path.isdir(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(STAGE)
    out = []
    for src, name in BODIES.items():
        bg.TARGETS[name] = (src, "commonwealth", "pol_xbow", {})
        man = bg.build(SD, STAGE, name)
        out.append((man, E[src]))
    return out


def install(recs):
    import medm_import as mi
    entries = []
    for man, src in recs:
        for f in os.listdir(STAGE):
            if f.startswith(man["name"] + "_"):
                shutil.copy2(os.path.join(STAGE, f), os.path.join(CUSTOM, f))
        entries.append({"name": man["name"], "flag": src["flag"], "lods": [(man["mesh"], 1000000)],
                        "tex": [(f, man["body"][0], man["body"][1], "") for f in FACS],
                        "att": [(f, man["att"][0], man["att"][1], 0) for f in FACS],
                        "mounts": [man["mount"]], "torch": src["torch"]})
    print("modeldb ->", mi.install(entries, {}, BK, False))
    t = rd(EDU)
    s, e = edu_block(t, UNIT)
    b = t[s:e]
    for old, new in BODIES.items():
        b = re.sub(r"\b" + old + r"\b", new, b)
    wr(EDU, t[:s] + b + t[e:])


if __name__ == "__main__":
    recs = build()
    if "--apply" in sys.argv:
        install(recs)
