"""Shift every campaign coordinate for a map that grew west (DX columns) and south (DY rows) (2026-11-13).
usage: python shift_coords.py <old_base_dir> <new_base_dir> DX DY [--apply]

Game x counts from the west edge and y from the south edge, so x += DX and y += DY.
Rewrites:
- descr_strat.txt: "x N, y M" (characters, armies, fleets, agents) and "resource\ttype,\tX,\tY"
- campaign_script.txt: "x N, y M" (spawns) and "reveal_tile X,Y ;Name" (re-derived from the named settlement:
  those lines still held pre-rescale coordinates)
- descr_events.txt: "position X, Y"
- script/ss63/map_overlays.nut: MAP_TILES_W / MAP_TILES_H
Audit: each shifted coordinate must hit the same region colour and the same centre ground type in the new map as
the old coordinate did in the old map (100% required, otherwise nothing is written).
"""
import os, re, sys
import numpy as np
from PIL import Image

OLDB, NEWB, DX, DY = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
APPLY = "--apply" in sys.argv
MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAMP = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")
LD = lambda b, f: np.array(Image.open(os.path.join(b, f)).convert("RGB"))
ro, go = LD(OLDB, "map_regions.tga"), LD(OLDB, "map_ground_types.tga")
rn, gn = LD(NEWB, "map_regions.tga"), LD(NEWB, "map_ground_types.tga")
OH, OW = ro.shape[:2]; NH, NW = rn.shape[:2]
assert NH - OH == DY, (NH, OH, DY)
bad = []
NEWLINE_CHARS = chr(13) + chr(10)
REV = re.compile(r"(reveal_tile\s+)\d+,\s*\d+(\s*;)([^" + NEWLINE_CHARS + r"]*)")


def probe(x, y, where):
    r_o = OH - 1 - y; r_n = NH - 1 - (y + DY)
    if not (0 <= r_o < OH and 0 <= x < OW):
        bad.append(f"{where}: ({x},{y}) outside the old map"); return
    a = (tuple(int(v) for v in ro[r_o, x]), tuple(int(v) for v in go[2 * r_o + 1, 2 * x + 1]))
    b = (tuple(int(v) for v in rn[r_n, x + DX]), tuple(int(v) for v in gn[2 * r_n + 1, 2 * (x + DX) + 1]))
    if a != b:
        bad.append(f"{where}: ({x},{y}) old {a} new {b}")


def rd(p):
    return open(p, "rb").read().decode("latin-1")


out, n = {}, {}


def sub_xy(m, where):
    x, y = int(m.group(1)), int(m.group(2)); probe(x, y, where)
    return f"x {x + DX}, y {y + DY}"


def sub_res(m):
    x, y = int(m.group(3)), int(m.group(5)); probe(x, y, "resource " + m.group(1))
    return f"{m.group(1)}{m.group(2)}{x + DX}{m.group(4)}{y + DY}"


# descr_strat
p = os.path.join(CAMP, "descr_strat.txt"); t = rd(p)
t2, n["strat xy"] = re.subn(r"x (\d+), y (\d+)", lambda m: sub_xy(m, "descr_strat"), t)
t2, n["resources"] = re.subn(r"(?m)^(resource\s+\w+,)(\s*)(\d+)(,\s*)(\d+)", sub_res, t2)
out[p] = t2

# settlement positions in the NEW map (for reveal_tile), by name
col2sett, cur = {}, None
for l in open(os.path.join(NEWB, "descr_regions.txt"), encoding="latin-1"):
    s = l.rstrip(NEWLINE_CHARS)
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        cur = [s.strip()]; continue
    if cur is None:
        continue
    cur.append(s.strip())
    body = [x for x in cur[1:] if not x.startswith("legion")]
    if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
        col2sett[tuple(map(int, body[3].split()))] = body[0]
pos = {}
for r_, x_ in zip(*np.where((rn == 0).all(-1))):
    nb = [tuple(int(v) for v in rn[r_ + a, x_ + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    nb = [c for c in nb if c in col2sett]
    if nb:
        pos[col2sett[max(set(nb), key=nb.count)].lower()] = (int(x_), int(NH - 1 - r_))
ALIAS = {"leon - santiago": "leon"}


def sub_rev(m):
    label = m.group(3).strip()
    nm = ALIAS.get(label.lower(), label.lower()).split(" - ")[0].strip()
    if nm in pos:
        return f"{m.group(1)}{pos[nm][0]},{pos[nm][1]}{m.group(2)}{m.group(3)}"
    bad.append(f"reveal_tile: no settlement named {label!r}")
    return m.group(0)


# campaign_script
p = os.path.join(CAMP, "campaign_script.txt"); t = rd(p)
t2, n["script xy"] = re.subn(r"x (\d+), y (\d+)", lambda m: sub_xy(m, "campaign_script"), t)
t2, n["reveal_tile"] = REV.subn(sub_rev, t2)
out[p] = t2


def sub_pos(m):
    x, y = int(m.group(2)), int(m.group(4)); probe(x, y, "event position")
    return f"{m.group(1)}{x + DX}{m.group(3)}{y + DY}"


# descr_events
p = os.path.join(CAMP, "descr_events.txt"); t = rd(p)
t2, n["event positions"] = re.subn(r"(?m)^(position\s+)(\d+)(,\s*)(\d+)", sub_pos, t)
out[p] = t2
# overlays
p = os.path.join(MOD, "script", "ss63", "map_overlays.nut"); t = rd(p)
t2 = re.sub(r"const MAP_TILES_W = \d+", f"const MAP_TILES_W = {NW}", t)
t2 = re.sub(r"const MAP_TILES_H = \d+", f"const MAP_TILES_H = {NH}", t2)
out[p] = t2
print(n)
real = [b for b in bad if not b.startswith("event position")]
print(f"audit: {len(bad)} mismatches ({len(bad) - len(real)} of them event positions, which may sit anywhere)")
for b in bad[:30]:
    print("  ", b)
if APPLY and not real:
    for p, t in out.items():
        open(p, "wb").write(t.encode("latin-1"))
    print("written")
elif APPLY:
    print("NOT written: fix the mismatches first")
