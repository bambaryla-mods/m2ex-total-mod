"""ME plan 2 survey (read-only): what each gun-unit model source looks like.
usage: python guns_survey.py [--json out.json]
Per people and kind: the DaC source type, its look models (armour_ug_models), soldier (skeleton) model, skeletons,
body family, whether the look is already in SS6.3's modeldb as me_<slug>, and the mesh's group categories."""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "unit_models")]
import dac_import as di
import medm_import as mi
import guns_people as gp
from build_models import family, weapon_kind
from modeldb import parse
from m2mesh import Mesh
from ep_common import slug

SD = mi.SD
DAC_DATA = os.path.join(mi.MODS, di.DAC_MOD, "data")


def live_models():
    return {e["name"].lower(): e for e in parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"),
                                                     encoding="latin-1", newline="").read())[2]}


def mesh_path(rel):
    for base in (DAC_DATA, SD):
        p = os.path.join(base, *rel.replace("\\", "/").split("/"))
        if os.path.exists(p):
            return p
    return None


def describe(dac_type, live):
    u = di.dac_unit(dac_type)
    sol = [x.strip() for x in di._get(u["block"], "soldier").split(",")]
    out = {"dac_type": dac_type, "name": u["name"], "slot": u["slot"], "soldier": sol[0], "looks": u["look_models"],
           "mount": u["mount"], "imported": {}, "models": {}}
    for m in [sol[0]] + u["look_models"]:
        e = mi.first_entry(di.DAC_MOD, m)
        if not e:
            out["models"][m] = None
            continue
        sk = [(q["type"], q["pskel"], q["sskel"], q["pri"], q["sec"]) for q in e["mounts"]]
        mp = mesh_path(e["lods"][0][0])
        cats = []
        if mp:
            try:
                cats = [(g.cat, g.name, len(g.tris)) for g in Mesh(mp).groups]
            except Exception as ex:
                cats = [("ERROR", str(ex), 0)]
        out["models"][m] = {"mesh": e["lods"][0][0], "mesh_found": bool(mp), "mounts": sk,
                            "family": family(sk[0][1]) if sk else "?", "kind": weapon_kind(sk[0][1]) if sk else "?",
                            "groups": cats, "tex_slots": [r[0] for r in e["tex"]]}
        out["imported"][m] = ("me_" + slug(m)) in live
    return out


def main():
    live = live_models()
    res = {}
    for p in gp.people():
        for kind in ("arq", "rifle"):
            if p[kind]:
                try:
                    res[f"{p['key']}:{kind}"] = describe(p[kind], live)
                except KeyError as ex:
                    res[f"{p['key']}:{kind}"] = {"dac_type": p[kind], "error": repr(ex)}
    if "--json" in sys.argv:
        json.dump(res, open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for k, r in res.items():
        if "error" in r:
            print(k, "ERROR", r["error"])
            continue
        l0 = r["looks"][0]
        m = r["models"].get(l0) or {}
        print(f"{k:16s} {r['dac_type']:26s} slot={r['slot']:10s} look={l0} (imported={r['imported'].get(l0)}) "
              f"soldier={r['soldier']} fam={m.get('family')} kind={m.get('kind')} skel={[s[1:3] for s in m.get('mounts', [])]}")
        print("      groups:", [(c, n) for c, n, _ in m.get("groups", [])])


if __name__ == "__main__":
    main()
