"""ME plan 2 survey (read-only): every loose SS6.3 model whose primary skeleton fires a gun, with the length of its gun
group(s), to find the 'shorter arquebus (not the bandolet)' the user asked for.
usage: python guns_gun_survey.py"""
import os, sys, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "unit_models")]
from modeldb import parse
from m2mesh import Mesh

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
GUNWORD = re.compile(r"musket|arquebus|handgun|gun", re.I)


def gun_groups(m):
    B, P = m.bone_idx(), m.positions()
    out = []
    for g in m.groups:
        if not g.cat.lower().startswith("primaryactive") or len(g.tris) < 4:
            continue
        vs = sorted({i for t in g.tris for i in t if B[i, 2] in (12, 20)})
        if len(vs) < 10:
            continue
        ext = P[vs].max(0) - P[vs].min(0)
        out.append((g.name, round(float(np.linalg.norm(ext)), 2), len(vs)))
    return out


def main():
    E = parse(open(os.path.join(SD, "unit_models", "battle_models.modeldb"), encoding="latin-1", newline="").read())[2]
    edu = open(os.path.join(SD, "export_descr_unit.txt"), encoding="latin-1").read()
    seen = set()
    for e in E:
        q = e["mounts"][0] if e["mounts"] else None
        if not q or not GUNWORD.search(q["pskel"]) or e["name"].lower() in seen:
            continue
        seen.add(e["name"].lower())
        mp = os.path.join(SD, *e["lods"][0][0].split("/"))
        if not os.path.exists(mp):
            continue
        try:
            gg = gun_groups(Mesh(mp))
        except Exception as ex:
            gg = [("ERR " + str(ex)[:30], 0, 0)]
        used = len(re.findall(rf"(?m)^(?:soldier|armour_ug_models)[ \t][^\r\n]*\b{re.escape(e['name'])}\b", edu))
        print(f"{e['name']:40s} {q['pskel']:22s} {q['sskel']:22s} used={used} {gg[:3]}  {e['lods'][0][0]}")


if __name__ == "__main__":
    main()
