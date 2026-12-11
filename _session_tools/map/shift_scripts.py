"""ME plan 4, Task 2: move every SCRIPT campaign coordinate +100 rows with the Middle-earth map (2026-11-24).
descr_strat.txt is NOT touched: the staged one was already shifted (build_middle_earth.py). Rewrites:
- campaign_script.txt: "x N, y M" and "reveal_tile X,Y ;Name" (re-derived from the named settlement on the new map)
- descr_events.txt: "position X, Y"
- script/ss63/evil_marches.nut: PATHS [[x, y], ...]; script/ss63/evil_sets_data.nut: "x = N, y = M"
- script/ss63/school_choice.nut: the south-half test becomes the real midpoint (M.tilesH / 2)
Audit (like shift_coords.py): an old coordinate must show the same region colour and centre ground type on the new map
100 rows up. Coordinates that stood in a REMOVED province (South America) are shifted too and listed for Task 3.
Nothing is written while a coordinate fails the audit. Old map = data/_backup_me_map_2026-11-24 (install backup).
usage: python shift_scripts.py [--dry]"""
import os, re, sys, json
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(MOD, "data")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
NEWB = os.path.join(SD, "world", "maps", "base")
BK = os.path.join(SD, "_backup_me_map_2026-11-24")
OLDB = os.path.join(BK, "world", "maps", "base")
STATE = os.path.join(BK, "state.json")
SCRIPT = os.path.join(MOD, "script", "ss63")
DX, DY = 0, 100
rd = lambda p: open(p, "rb").read().decode("latin-1")
_c = {}


def _layers():
    if "l" not in _c:
        LD = lambda b, f: np.array(Image.open(os.path.join(b, f)).convert("RGB"))
        _c["l"] = (LD(OLDB, "map_regions.tga"), LD(OLDB, "map_ground_types.tga"),
                   LD(NEWB, "map_regions.tga"), LD(NEWB, "map_ground_types.tga"))
    return _c["l"]


def _region_colours(base):
    out, cur = {}, None
    for l in open(os.path.join(base, "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = [s.strip()]; continue
        if cur is None:
            continue
        cur.append(s.strip())
        body = [x for x in cur[1:] if not x.startswith("legion")]
        if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
            out[tuple(map(int, body[3].split()))] = cur[0]
    return out


def removed_colours():
    if "rm" not in _c:
        old, new = _region_colours(OLDB), _region_colours(NEWB)
        _c["rm"] = {c for c, n in old.items() if n not in set(new.values())}
    return _c["rm"]


def probe(x, y):
    """Old (x, y) vs new (x, y+DY): ('ok'|'removed'|'bad', info)."""
    ro, go, rn, gn = _layers()
    OH, OW = ro.shape[:2]; NH = rn.shape[0]
    r_o, r_n = OH - 1 - y, NH - 1 - (y + DY)
    if not (0 <= r_o < OH and 0 <= x < OW):
        return "bad", "outside the old map"
    a = (tuple(int(v) for v in ro[r_o, x]), tuple(int(v) for v in go[2 * r_o + 1, 2 * x + 1]))
    if a[0] in removed_colours():
        return "removed", _region_colours(OLDB)[a[0]]
    b = (tuple(int(v) for v in rn[r_n, x + DX]), tuple(int(v) for v in gn[2 * r_n + 1, 2 * (x + DX) + 1]))
    return ("ok", "") if a == b else ("bad", f"old {a} new {b}")


XY = re.compile(r"x (\d+), y (\d+)")
POS = re.compile(r"(?m)^(position\s+)(\d+)(,\s*)(\d+)")
PATHS = re.compile(r"\[\s*(\d+)\s*,\s*(\d+)\s*\]")
SETS = re.compile(r"(x = )(\d+)(, y = )(\d+)")
REV = re.compile(r"(reveal_tile\s+)(\d+),\s*(\d+)(\s*;)([^\r\n]*)")
FILES = {"campaign_script": os.path.join(CAMP, "campaign_script.txt"), "descr_events": os.path.join(CAMP, "descr_events.txt"),
         "evil_marches": os.path.join(SCRIPT, "evil_marches.nut"), "evil_sets": os.path.join(SCRIPT, "evil_sets_data.nut")}


def live_coords():
    """[(where, x, y)] of every coordinate in the files this tool shifts (the reveal_tile ones excepted: re-derived)."""
    out = []
    t = rd(FILES["campaign_script"])
    out += [("campaign_script", int(m.group(1)), int(m.group(2))) for m in XY.finditer(t)]
    t = rd(FILES["evil_marches"])
    m = re.search(r"const PATHS = (\[.*\])", t)
    out += [("evil_marches", int(a), int(b)) for a, b in PATHS.findall(m.group(1))]
    out += [("evil_sets", int(m.group(2)), int(m.group(4))) for m in SETS.finditer(rd(FILES["evil_sets"]))]
    return out


def _settlement_tiles():
    rn = _layers()[2]
    NH = rn.shape[0]
    col2sett = {c: n for c, n in _region_colours(NEWB).items()}
    names = {}
    for l in open(os.path.join(NEWB, "descr_regions.txt"), encoding="latin-1"):
        pass
    # settlement name per region colour
    cur, sett = None, {}
    for l in open(os.path.join(NEWB, "descr_regions.txt"), encoding="latin-1"):
        s = l.rstrip("\r\n")
        if not s.strip() or s.lstrip().startswith(";"):
            continue
        if not s[0].isspace():
            cur = [s.strip()]; continue
        if cur is None:
            continue
        cur.append(s.strip())
        body = [x for x in cur[1:] if not x.startswith("legion")]
        if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
            sett[tuple(map(int, body[3].split()))] = body[0]
    pos = {}
    for r_, x_ in zip(*np.where((rn == 0).all(-1))):
        nb = [tuple(int(v) for v in rn[r_ + a, x_ + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)
              if 0 <= r_ + a < NH and 0 <= x_ + b < rn.shape[1]]
        nb = [c for c in nb if c in sett]
        if nb:
            pos[sett[max(set(nb), key=nb.count)].lower()] = (int(x_), int(NH - 1 - r_))
    return pos


def apply(dry):
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if st.get("scripts_shifted"):
        raise SystemExit("already shifted (state.json)")
    bad, removed, n = [], [], {}

    def chk(x, y, where):
        v, info = probe(x, y)
        (bad if v == "bad" else removed if v == "removed" else []).append((where, x, y, info)) if v != "ok" else None

    out = {}
    t = rd(FILES["campaign_script"])

    def sxy(m):
        x, y = int(m.group(1)), int(m.group(2)); chk(x, y, "campaign_script")
        return f"x {x + DX}, y {y + DY}"
    t, n["script xy"] = XY.subn(sxy, t)
    pos = _settlement_tiles()

    def srev(m):
        label = m.group(5).strip()
        nm = label.lower().split(" - ")[0].strip()
        if nm in pos:
            return f"{m.group(1)}{pos[nm][0]},{pos[nm][1]}{m.group(4)}{m.group(5)}"
        removed.append(("reveal_tile", int(m.group(2)), int(m.group(3)), label))
        return f"{m.group(1)}{int(m.group(2)) + DX},{int(m.group(3)) + DY}{m.group(4)}{m.group(5)}"
    t, n["reveal_tile"] = REV.subn(srev, t)
    out[FILES["campaign_script"]] = t

    t = rd(FILES["descr_events"])
    t, n["event positions"] = POS.subn(lambda m: f"{m.group(1)}{int(m.group(2)) + DX}{m.group(3)}{int(m.group(4)) + DY}", t)
    out[FILES["descr_events"]] = t

    t = rd(FILES["evil_marches"])
    head, sep, rest = t.partition("const PATHS = ")
    line, nl, tail = rest.partition("\n")

    def spath(m):
        x, y = int(m.group(1)), int(m.group(2)); chk(x, y, "evil_marches")
        return f"[{x + DX}, {y + DY}]"
    line, n["march paths"] = PATHS.subn(spath, line)
    out[FILES["evil_marches"]] = head + sep + line + nl + tail

    t = rd(FILES["evil_sets"])

    def sset(m):
        x, y = int(m.group(2)), int(m.group(4)); chk(x, y, "evil_sets")
        return f"{m.group(1)}{x + DX}{m.group(3)}{y + DY}"
    t, n["ambush sets"] = SETS.subn(sset, t)
    out[FILES["evil_sets"]] = t

    p = os.path.join(SCRIPT, "school_choice.nut")
    t = rd(p)
    t2 = t.replace("return c[1] > M.tilesH - 288   // south of the old map midpoint (game y < 288); the map grew north on 2026-11-13",
                   "return c[1] > M.tilesH / 2   // the south half of the map (2026-11-24: Middle-earth added 100 rows south)")
    n["school_choice"] = int(t2 != t)
    out[p] = t2

    print(n)
    print(f"audit: {len(bad)} failing, {len(removed)} in removed provinces (Task 3)")
    for b in bad[:20]:
        print("  BAD", b)
    for r in removed[:40]:
        print("  removed-area", r)
    if dry:
        return
    if bad:
        raise SystemExit("NOT written: fix the failing coordinates first")
    for p, t in out.items():
        open(p, "wb").write(t.encode("latin-1"))
    st["scripts_shifted"] = True
    st["removed_area_coords"] = [list(r) for r in removed]
    json.dump(st, open(STATE, "w"), indent=1)
    print("written")


if __name__ == "__main__":
    apply("--dry" in sys.argv)
