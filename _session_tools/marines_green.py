"""Green copy of the Warcraft "Stormwind Marines" in UnitLibrary/WTW (user 2026-12-13); the blue unit is never changed.
They wear the cape of "Footmen Lazarus" (white, green hem, the Lazarus cross on the back), sewn onto both bodies.

    python marines_green.py            paint the sheet, add the unit "Stormwind Marines Green" (safe to re-run)
    python marines_green.py --remove   take the unit and its files out again
"""
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import lazarus_footmen as F
from m2mesh import Mesh
from lazarus_footmen import DATA, DB, EDU, TXT, bump, entry_span, mdb, rd, texio, wr

OLD, NEW = "stormwind_marines", "stormwind_marines_green"
OLD_TYPE, TYPE = "Stormwind Marines", "Stormwind Marines Green"
SRC = F.POLISH + "stormwind_marines_a_marine_body.texture"
OUT = "unit_models/_Units/warcraft/marines_green/"
SHEET = OUT + "marine_body.texture"
SRC_MESH = "unit_models/_Units/warcraft/human/stormwind_marine_lod0.mesh"
MESH = OUT + "stormwind_marine_cape_lod0.mesh"
# the sheet is doubled to 4096 x 2048 so the cape keeps its sharpness; this corner of it was empty
SPOT = (3640, 1216, 4088, 2040)
TOP_ROW = 259                                                    # texel row of the cape art where the marines' cape begins
PICS = Path(__file__).resolve().parent / "marines_green_info"


def paint():
    im, head = texio.load(DATA / SRC)
    a = np.array(im).astype(float)
    rgb = F.blue_to_green(a[..., :3], s0=.26, muted=True)             # the plate itself is blue, down to its pale highlights
    (DATA / OUT).mkdir(parents=True, exist_ok=True)
    out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a[..., 3]]).round().astype("u1"), "RGBA")
    out = out.resize((F.W, F.H), Image.LANCZOS)
    src, _, m = F.load(3)
    c = Image.fromarray(F.cape(src[..., :3], m).round().astype("u1"), "RGB")
    x0, y0, x1, y1 = SPOT
    out.paste(c.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
    texio.save(DATA / SHEET, out, head)


def sew():
    """the footmen's cape onto the man and the woman; same skeleton, same bone order, so its weights carry over"""
    cloak, m = F.load(3)[2], Mesh(str(DATA / SRC_MESH))
    tris = np.array(next(g for g in cloak.groups if g.cat == "CLOAK").tris)
    # above this row the cape wraps over the footmen's shoulders to the throat; the marines keep their own collar
    row = np.frombuffer(cloak.array(0), "<f4").reshape(-1, 2)[:, 1] * F.H
    tris = tris[(row[tris] > TOP_ROW - 3).all(1)]
    used, tris = np.unique(tris, return_inverse=True)
    arr = [np.frombuffer(cloak.array(i), "u1").reshape(cloak.N, -1)[used] for i in range(cloak.narr)]
    uv = np.frombuffer(arr[0].tobytes(), "<f4").reshape(-1, 2) * [2 * F.W, F.H]
    (bx, by, bx1, by1), (x0, y0, x1, y1) = F.CAPE_BOX, SPOT
    top = uv[:, 1] < TOP_ROW + 3
    uv = (uv - [bx, by]) * [(x1 - x0) / (bx1 - bx), (y1 - y0) / (by1 - by)] + [x0, y0]
    uv = (uv / [2 * F.W, F.H]).astype("<f4")
    assert uv[:, 0].max() < .5
    for g in [g for g in m.groups if g.cat == "Body"]:
        pos = np.frombuffer(arr[2].tobytes(), "<f4").reshape(-1, 3).copy()
        pos = fit(pos, np.array(m.positions(), "f8")[np.array(g.tris)], "female" in g.name, top).astype("<f4")
        first = m.append_vertices([uv.tobytes(), arr[1].tobytes(), pos.tobytes(), *(k.tobytes() for k in arr[3:])], len(used))
        g.tris += [tuple(int(i) + first for i in t) for t in tris.reshape(-1, 3)]
    m.save(str(DATA / MESH))


def back(tri, x, y):
    """how far back the body reaches around (x, y): smallest z within 3 cm, nan beside the body"""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    u, v = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2]
    d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    z = [np.nan]
    for dx in (-.03, 0, .03):
        for dy in (-.03, 0, .03):
            q = np.array([x + dx, y + dy]) - a[:, :2]
            s, t = (q[:, 0] * v[:, 1] - q[:, 1] * v[:, 0]) / d, (u[:, 0] * q[:, 1] - u[:, 1] * q[:, 0]) / d
            k = (s >= 0) & (t >= 0) & (s + t <= 1)
            z += list(a[k, 2] + s[k] * (b[k, 2] - a[k, 2]) + t[k] * (c[k, 2] - a[k, 2]))
    return np.nan if len(z) == 1 else np.nanmin(z)


def fit(p, body, woman, top):
    """hang the cape from the shoulders: it lies over the back plate, its top row (`top`) tucked in under the neck guard"""
    out = p.astype("f8")
    out[top, 1] = (.55 if woman else .6) - .25 * out[top, 0] ** 2
    y = p[:, 1]
    if woman:                                                        # narrower shoulders, flatter back
        out[:, 0] *= np.interp(y, [.0, .45], [.96, .8])
        out[:, 2] += np.interp(y, [-.75, .1, .4], [0, .04, .045])
    out[:, 2] -= np.interp(y, [-.75, .1], [.05, 0])                  # clear of the marine boots
    for i in np.flatnonzero((y > -.05) & ~top):
        z = back(body, *out[i, :2])
        if not np.isnan(z):
            out[i, 2] = min(out[i, 2], z - .018)
    for i in np.flatnonzero(top):
        z = back(body, *out[i, :2])
        out[i, 2] = -.05 if np.isnan(z) else z + .045
    return out


def main(remove):
    db, edu, txt = rd(DB), rd(EDU), rd(TXT, "utf-16")
    if f"\n{len(NEW)} {NEW}" in db:
        a, b = entry_span(db, NEW)
        db = bump(db[:a] + db[b:], -1)
    edu = re.sub(rf"^type +{TYPE}\r?\n.*?(?=^type |\Z)", "", edu, flags=re.S | re.M)
    txt = re.sub(rf"^\{{{NEW}(_descr|_descr_short)?\}}[^\r\n]*\r?\n", "", txt, flags=re.M)
    if not remove:
        paint()
        sew()
        block = re.search(rf"^type +{OLD_TYPE}\r?\n.*?(?=^type )", edu, re.S | re.M)
        new = block.group(0).replace(OLD_TYPE, TYPE).replace(OLD, NEW)
        if " lazarus_banner_carrier " in db:                         # lazarus_units.py was run: their own banner
            new = new.replace("human_banner_carrier", "lazarus_banner_carrier")
        edu = edu[:block.end()] + new + edu[block.end():]
        a, b = entry_span(db, OLD)
        e = db[a:b].replace(f"{len(OLD)} {OLD}", f"{len(NEW)} {NEW}", 1)
        assert e.count(f"{len(SRC)} {SRC}") == 2                     # stormwind + slave
        assert e.count(f"{len(SRC_MESH)} {SRC_MESH}") == 4
        for was, now in ((SRC, SHEET), (SRC_MESH, MESH)):
            e = e.replace(f"{len(was)} {was}", f"{len(now)} {now}")
        db = bump(db[:b] + e + db[b:], 1)
        tail = "" if txt.endswith("\n") else "\r\n"
        txt += f"{tail}{{{NEW}}}{TYPE}\r\n{{{NEW}_descr}}The Stormwind marines in green.\r\n{{{NEW}_descr_short}}Test look\r\n"
        for pic, name in (("card.tga", "#{}.tga"), ("info.tga", "{}_info.tga")):
            for c in list((DATA / "ui").rglob(name.format(OLD))):
                if (PICS / pic).exists():
                    shutil.copy2(PICS / pic, c.with_name(name.format(NEW)))
    mdb.parse_text(db)                                               # must still read strictly before anything is written
    wr(DB, db)
    wr(EDU, edu)
    wr(TXT, txt, "utf-16")
    if remove:
        shutil.rmtree(DATA / OUT, ignore_errors=True)
        for c in [*(DATA / "ui").rglob(f"#{NEW}.tga"), *(DATA / "ui").rglob(f"{NEW}_info.tga")]:
            c.unlink()
    print("removed" if remove else "installed", TYPE)


if __name__ == "__main__":
    main("--remove" in sys.argv)
