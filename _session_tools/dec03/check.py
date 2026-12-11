"""Batch gate: every model the EDU names (soldier, armour_ug_models, officer) is in battle_models.modeldb, every
armour_ug_models count matches armour_ug_levels, every d3_ model's files exist, and the modeldb count matches.
usage: python -m dec03.check   (exit 1 on any problem)"""
import sys
from dec03.common import *
from modeldb import parse


def problems():
    count, _, ents = parse(rd(MODDB))
    out = []
    if len(ents) + 1 != count:
        out.append(f"modeldb count {count} vs {len(ents)} entries")
    E = {e["name"].lower(): e for e in ents}
    t = rd(EDU)
    for name, s, e in edu_blocks(t):
        b = t[s:e]
        refs = []
        sold = get_line(b, "soldier")
        if sold:
            refs.append(sold.split(",")[0].strip())
        for m in re.finditer(r"(?m)^officer[ \t]+([^\s;]+)", b):
            refs.append(m.group(1))
        lv, md = get_line(b, "armour_ug_levels"), get_line(b, "armour_ug_models")
        if lv is not None and md is not None:
            ms = [x.strip() for x in md.split(",") if x.strip()]
            if len([x for x in lv.split(",") if x.strip()]) != len(ms):
                out.append(f"{name}: armour_ug_levels/models count differ")
            refs += ms
        for r in refs:
            if r.lower() not in E:
                out.append(f"{name}: model {r} not in modeldb")
        # a unit with a secondary weapon needs a secondary skeleton on every soldier model (else the engine logs
        # "Missing skeleton for secondary weapon" at startup); the mount row is the unit's kind (foot = None)
        # the engine takes a model's FIRST mount row: a foot unit on a rider model whose Horse row comes first
        # "rides" under the ground (user 2026-12-03, Army Handguns)
        if not re.search(r"(?m)^(mount|engine|ship)\b", b) and not re.search(r"(?m)^category\s+(siege|handler)", b):
            for r in refs[:1] + [x.strip() for x in (md or "").split(",") if x.strip()]:
                me = E.get(r.lower())
                # (batch models only: Northguard, me_angmar_shadowmaces, me_troll_avengers predate it - reported)
                if r.startswith(P) and me and me["mounts"] and me["mounts"][0]["type"].lower() != "none":
                    out.append(f"{name}: foot unit on {r} whose first mount row is {me['mounts'][0]['type']}")
        sec = [x.strip() for x in (get_line(b, "stat_sec") or "").split(",")]
        if len(sec) > 8 and sec[5] != "no" and sec[8] != "none" and not re.search(r"(?m)^engine\b", b):
            mounted = bool(re.search(r"(?m)^mount\b", b))
            for r in refs[:1]:          # the engine checks the soldier model only (upgrade models are not checked)
                me = E.get(r.lower())
                rows = [m for m in (me["mounts"] if me else []) if m["type"].lower() == ("horse" if mounted else "none")]
                if me and rows and not rows[0]["sskel"]:
                    out.append(f"{name}: secondary weapon but model {r} has no secondary skeleton")
    for e in ents:
        if not e["name"].startswith(P):
            continue
        # user 2026-12-03: the dismounted Sejmguard walked like zombies (mtw2_zomb_pistol) - no undead rigs on our men
        for m in e["mounts"]:
            if "zomb" in (m["pskel"] + m["sskel"]).lower():
                out.append(f"{e['name']}: zombie skeleton {m['pskel']} on a human model")
        # user 2026-12-03 (Sejmguard "armpit" glitch): reiters_old had 12 drawn vertices bound to no bone (255, w 0)
        if unbound(e["lods"][0][0]):
            out.append(f"{e['name']}: {unbound(e['lods'][0][0])} drawn vertices bound to no bone")
        files = [e["lods"][0][0]] + [x for row in e["tex"] + e["att"] for x in row[1:3]]
        for f in files:
            if f and not os.path.exists(os.path.join(SD, *f.replace("\\", "/").split("/"))) and not in_pack(f):
                out.append(f"{e['name']}: missing file {f}")
    return list(dict.fromkeys(out))


_UNB = {}


def unbound(rel):
    """drawn vertices whose primary bone is 255 (none): the engine skins them to garbage"""
    if rel not in _UNB:
        import guns_mesh
        p = os.path.join(SD, *rel.replace("\\", "/").split("/"))
        try:
            m = guns_mesh.Mesh(p)
        except Exception:
            _UNB[rel] = 0
            return 0
        B = m.bone_idx()
        used = {i for g in m.groups if len(g.tris) > 1 for t in g.tris for i in t}
        _UNB[rel] = sum(1 for i in used if B[i, 2] == 255)
    return _UNB[rel]


_PACK = {}


def in_pack(rel):
    """True when the base game's packs hold `rel` (vanilla attachment sets are not loose)"""
    rel = rel.replace("\\", "/")
    if rel not in _PACK:
        game = os.path.abspath(os.path.join(SS, "..", ".."))
        sys.path.insert(0, os.path.join(game, "mods", "Medieval2-GUI-Toolkit"))
        from unittransfer import gamepack
        from pathlib import Path
        try:
            _PACK[rel] = bool(gamepack.read_bytes(rel, Path(game)))
        except Exception:
            _PACK[rel] = False
    return _PACK[rel]


if __name__ == "__main__":
    p = problems()
    print("\n".join(p[:60]) or "check: OK")
    sys.exit(1 if p else 0)
