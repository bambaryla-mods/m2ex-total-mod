"""Banners without the hanging "wing" (2026-12-14, user: "go through all banners and remove the "wing" that's hanging
there and replace it with a bigger banner instead (no transparency)").

The wing = the Lithuanian tail along the top of the knight-cloth flags (build_officer_flags mode "lith"); the rest of the
cloth beside it was cut away by alpha. This pass goes over every installed bearer with that cloth (flag_knight_*,
flag_knightfit_*, bearer_* except the already tail-less Eneidain Refugees) and
  sheet : repaints the whole cloth area with the flag, opaque (the small flags too: they were drawn into a corner of a
          transparent cloth), on the sheets in place;
  mesh  : sizes the cloth to the flag's own proportions about the top of the hoist - big flags HEIGHT x BIG high, small
          ones SMALL of that. Absolute sizes, so a rerun changes nothing. Written as <mesh>_nt_<b|s>[_aspects].mesh
          because big and small entries used to share one mesh; the modeldb lods are pointed at it.
The hat bearers (flag_hat_*, bearer_hat_s_*; user, same day: "do the hat bearers too, no transparency") had no wing, but
their flag hung in the corner of a transparent square cloth: same treatment on their own cloth, HAT_HEIGHT high.
Both directions scale cleanly in the flag skeletons (checked posed in Blender 2026-12-14: stand, walk, run, ready, charge,
on foot and mounted); the cloth still sways.

Run it after anything that builds bearers (build_officer_flags, unit_banners, dec03 / batch bearers, protectorate flags).
usage: python no_tail_banners.py [--apply] [--stage DIR] [--only regex]
  default = dry run; --stage writes meshes + sheets to DIR with overrides.json {modeldb path: file} for a preview
Backup of the replaced sheets + modeldb: data/_backup_no_tail_banners_2026-12-14 (first run only)."""
import json, os, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

APPLY = "--apply" in sys.argv
STAGE = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else None
ONLY = re.compile(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else None
SS = os.path.abspath(os.path.join(HERE, "..", ".."))
P = lambda rel: os.path.join(SS, "data", *rel.replace("\\", "/").split("/"))
MODELDB = P("unit_models/battle_models.modeldb")
BK = P("_backup_no_tail_banners_2026-12-14")

# the flag drawing code lives in the build script: load it with no body selected (it then builds and writes nothing)
_argv = sys.argv
sys.argv = ["build_officer_flags.py", SS, "-", "-", os.path.join(HERE, "flag_sources", "officers_composed"), "--dry", "--only", "none"]
import build_officer_flags as bof
sys.argv = _argv
import texio
from m2mesh import Mesh
from modeldb import parse, emit
from random_sets import RANDOM

HEIGHT, BIG, SMALL = 0.994, 1.3, 0.65          # the knight cloth's height (m); the new big flag; small = this share of it
CLOTH = (202 / 512, 324 / 512, 401 / 512, 455 / 512)      # the cloth on the captain's attachment sheet (shares)
# the hat's 1648 sheet holds the cloth twice (only the second is mapped; both are painted), turned: pole on the top edge,
# up = sheet-right. 1.46 m = what its 4:3 arms flags already showed, so no hat flag gets smaller
HAT_CLOTHS = [tuple(v / 768 for v in r) for r in ((55, 48, 290, 282), (371, 47, 606, 280))]
HAT_HEIGHT = 1.46
MAN, IMGS = bof.MAN, bof.IMGS
SKIP = re.compile(r".*eneidain_refugee$")
WANT = re.compile(r"(flag_knight_|flag_knightfit_|flag_hat_|bearer_)")
is_hat = lambda name: "_hat_" in name


def aspect_of(fk):
    e = MAN[fk]
    if e["kind"] == "arms":
        return bof.ARMS_ASPECT                    # arms on a field have no proportions of their own
    fa = IMGS[fk].width / IMGS[fk].height
    if fa < 1:                                    # the tall Pogon banner: centred on its field instead of stretched
        e["fill"] = False
        return 1.2
    return fa if e.get("fill") else min(max(fa, 1.2), 1.8)


def plan(name):
    """-> (small?, [flag per sheet tile])"""
    m = re.match(r"bearer_knight_(rb?)_(.+)$", name)
    if m:
        return m.group(1) == "r", RANDOM[m.group(2)]
    fk = max((k for k in MAN if name.endswith("_" + k)), key=len)
    return bool(re.match(r"bearer_[a-z]+_s_", name)), [fk]


def tiles_of(name, size, n):
    """[(x, y, side)] in shares of the attachment sheet"""
    if name.startswith("flag_"):
        assert size == 1024, (name, size)
        return [(0, 0, 1)]
    whole_sheet = name.startswith(("bearer_knight_s_", "bearer_hat_s_"))
    assert size == (1024 if whole_sheet else 2048), (name, size)
    if whole_sheet:
        return [(0, 0, 1)]
    if name.startswith("bearer_knight_r"):
        return [((k % 2) / 2, (k // 2) / 2, .5) for k in range(n)]
    return [(.5, 0, .5)]


def resize_cloth(m, tile, aspect, height, hat=False):
    """the cloth whose UVs lie in `tile`, sized aspect*height x height about the top of the hoist; -> (old w, old h)"""
    uv = np.frombuffer(m.array(0), "<f4").reshape(-1, 2); pos = m.positions().copy()
    a = ((uv[:, 0] - .5) * 2 - tile[0]) / tile[2]; b = (uv[:, 1] - tile[1]) / tile[2]
    C, n = (HAT_CLOTHS[1], 170) if hat else (CLOTH, 474)
    u = (a - C[0]) / (C[2] - C[0]); v = (b - C[1]) / (C[3] - C[1])
    if hat:                                       # -> u from the hoist to the fly, v from the top down
        u, v = v, 1 - u
    drawn = np.zeros(m.N, bool)
    drawn[sorted({i for g in m.groups for t in g.tris for i in t})] = True
    ix = np.nonzero(drawn & (uv[:, 0] >= .5) & (u > -.02) & (u < 1.02) & (v > -.02) & (v < 1.02))[0]
    assert len(ix) and len(ix) % n == 0, ("not the flag cloth", len(ix))
    c = np.linalg.lstsq(np.c_[u[ix], v[ix], np.ones(len(ix))], pos[ix], rcond=None)[0]
    w, h = np.linalg.norm(c[0]), np.linalg.norm(c[1]); X, Y, O = c[0] / w, c[1] / h, c[2]
    assert abs(X @ Y) < .02 and abs(pos[ix] - np.c_[u[ix], v[ix], np.ones(len(ix))] @ c).max() < .12, "cloth not flat"
    d = pos[ix] - O
    pos[ix] += np.outer(d @ X * (aspect * height / w - 1), X) + np.outer(d @ Y * (height / h - 1), Y)
    rest = bytearray(m.rest); a0 = m.arr_offs[2] + 4
    for i in ix:
        struct.pack_into("<3f", rest, a0 + 12 * int(i), *pos[i])
    m.rest = bytes(rest)
    return w, h


def main():
    st = open(MODELDB, encoding="latin-1", newline="").read()
    count, _, E = parse(st)
    todo = [e for e in E if WANT.match(e["name"]) and not SKIP.match(e["name"]) and not (ONLY and not ONLY.search(e["name"]))]
    out = (lambda rel: os.path.join(STAGE, rel.replace("/", "__"))) if STAGE else P
    over, edits, sheets, meshes = {}, [], {}, {}
    if STAGE:
        os.makedirs(STAGE, exist_ok=True)
    if APPLY and not os.path.exists(BK):
        os.makedirs(BK); shutil.copy2(MODELDB, BK)
    for e in todo:
        name = e["name"]
        small, flags = plan(name)
        asp = [aspect_of(f) for f in flags]
        hat = is_hat(name)
        height = (HAT_HEIGHT if hat else HEIGHT * BIG) * (SMALL if small else 1)
        # sheet
        rels = {a[1] for a in e["att"]}; assert len(rels) == 1, (name, rels)
        rel = rels.pop(); key = (small, tuple(flags))
        assert sheets.get(rel.lower(), key) == key, ("one sheet, two flags", rel)
        im, hdr = texio.load(P(rel)); im = im.convert("RGBA")
        tiles = tiles_of(name, im.width, len(flags))
        if rel.lower() not in sheets:
            sheets[rel.lower()] = key
            for (tx, ty, ts), fk, a in zip(tiles, flags, asp):
                S = im.width
                for C in HAT_CLOTHS if hat else [CLOTH]:
                    r = (tx + C[0] * ts, ty + C[1] * ts, tx + C[2] * ts, ty + C[3] * ts)
                    bof.paint(im, fk, tuple(round(q * S) for q in r), "rot" if hat else "up", a, "whole")
            if APPLY:
                b = os.path.join(BK, *rel.split("/"))
                if not os.path.exists(b):
                    os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(P(rel), b)
            if APPLY or STAGE:
                bof.save_tc(out(rel), im, hdr); over[rel.lower()] = out(rel)
        # mesh (every lod names the same file)
        src = {p for p, _ in e["lods"]}; assert len(src) == 1, (name, src)
        src = src.pop()
        tag = ("s" if small else "b") + "".join(f"_{round(a * 100)}" for a in asp)
        dst = re.sub(r"(_nt_[bs][_\d]*)?\.mesh$", f"_nt_{tag}.mesh", src)
        if dst not in meshes:
            m = Mesh(P(src))
            meshes[dst] = [tuple(round(float(x), 2) for x in resize_cloth(m, t, a, height, hat)) for t, a in zip(tiles, asp)]
            if APPLY or STAGE:
                m.save(out(dst))
        over[src.lower()] = out(dst) if STAGE else dst
        if STAGE:
            over[f"{name}|mesh"] = out(dst)
        print(f"{name}: {', '.join(f'{f} {a:.2f}:1' for f, a in zip(flags, asp))}, {'small' if small else 'big'} "
              f"{height:.2f} m high, cloth was {meshes[dst]}")
        if dst != src:
            edits.append((e["span"], dict(e, lods=[(dst, d) for _, d in e["lods"]])))
    print(len(todo), "bearers,", len(sheets), "sheets,", len(meshes), "meshes,", len(edits), "modeldb entries")
    if STAGE:
        json.dump(over, open(os.path.join(STAGE, "overrides.json"), "w"), indent=1)
    if APPLY and edits:
        for (s, t), e in sorted(edits, key=lambda x: x[0][0], reverse=True):
            tail = re.search(r"\s*$", st[s:t]).group(0)
            st = st[:s] + emit(e).rstrip() + tail + st[t:]
        c2, _, E2 = parse(st)
        assert c2 == count and [e["name"] for e in E2] == [e["name"] for e in E]
        open(MODELDB, "w", encoding="latin-1", newline="").write(st)
        print("modeldb written")


if __name__ == "__main__":
    main()
