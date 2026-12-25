"""Spread the factions' map colours (primary_colour in data/descr_sm_factions.txt) so no two look alike.

Each faction keeps the colour closest to its current one, subject to a minimum perceptual distance (CIEDE2000) to
every other faction. The largest minimum distance that still places every faction is found by bisection; several
placement orders are tried and the one that moves the colours least wins. Fixed: slave (rebel grey) and the
commonwealth (the player's white). secondary_colour is not touched.

Run:   python _session_tools/faction_colour_spread.py            (dry run: prints the table)
       python _session_tools/faction_colour_spread.py --apply    (backs up, writes descr_sm_factions.txt, then
                                                                  re-run gen_region_map_colours.py)
"""
import math
import random
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import numpy as np

MOD = Path(__file__).resolve().parent.parent
FACTIONS = MOD / "data/descr_sm_factions.txt"
FIXED = {"slave", "commonwealth"}
L_MIN, L_MAX = 22.0, 85.0      # map readability: no near-black, no near-white (the commonwealth keeps white)
C_MIN = 22.0                   # some chroma, so a colour reads as a colour and not as rebel grey
ORDERS = 300
DMIN = 15.0                    # minimum CIEDE2000 between any two factions (--min N overrides; --max searches)
# factions whose look matters most (big map holders, strong identity) move least: weight on their shift
WEIGHT = {"hell": 4, "undead": 3, "forest": 3, "gondor": 2, "rohan": 2, "harad": 2, "imperium": 2}
SEED = 1648


# --- colour maths -------------------------------------------------------------------------------------------
def srgb_to_lab(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = (0.2126 * r + 0.7152 * g + 0.0722 * b)
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def de2000(a, b):
    L1, a1, b1 = a
    L2, a2, b2 = b
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0:
        dh = 0
    elif dh > 180:
        dh -= 360
    elif dh < -180:
        dh += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) > 180:
        hbp = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    else:
        hbp = (h1p + h2p) / 2
    T = (1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dTheta = 30 * math.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -math.sin(math.radians(2 * dTheta)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


# --- data ---------------------------------------------------------------------------------------------------
def read_factions(text):
    out = []   # [name, (r, g, b), char offset of the primary_colour line's numbers]
    for m in re.finditer(r"^faction\s+([A-Za-z_]+)", text, re.M):
        name = m.group(1)
        pm = re.compile(r"^primary_colour\s+red\s+(\d+),\s*green\s+(\d+),\s*blue\s+(\d+)", re.M).search(text, m.end())
        out.append([name, tuple(int(pm.group(i)) for i in (1, 2, 3)), pm.span()])
    return out


def de2000_vec(A, b):
    """CIEDE2000 from every row of A (n x 3 Lab) to one Lab colour b."""
    L1, a1, b1 = A[:, 0], A[:, 1], A[:, 2]
    L2, a2, b2 = b
    C1, C2 = np.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(C1p * C2p == 0, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hbp = np.where(np.abs(h1p - h2p) > 180, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2), hs / 2)
    hbp = np.where(C1p * C2p == 0, hs, hbp)
    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dTheta = 30 * np.exp(-(((hbp - 275) / 25) ** 2))
    Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / np.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dTheta)) * Rc
    return np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


def candidates():
    rgb, lab = [], []
    for r in range(0, 256, 8):
        for g in range(0, 256, 8):
            for b in range(0, 256, 8):
                L = srgb_to_lab((r, g, b))
                if L_MIN <= L[0] <= L_MAX and math.hypot(L[1], L[2]) >= C_MIN:
                    rgb.append((r, g, b))
                    lab.append(L)
    return rgb, np.array(lab)


def place(order, toOrig, fixedD, poolRgb, poolLab, dmin):
    """Each faction in order takes the free candidate nearest its original colour that keeps dmin to all placed."""
    ok = np.ones(len(poolRgb), dtype=bool)
    for d in fixedD:
        ok &= d >= dmin
    chosen = {}
    for name in order:
        if not ok.any():
            return None
        dist = np.where(ok, toOrig[name], np.inf)
        i = int(np.argmin(dist))
        chosen[name] = (poolRgb[i], float(dist[i]))
        ok &= de2000_vec(poolLab, poolLab[i]) >= dmin
    return chosen


def solve(facs):
    orig = {n: srgb_to_lab(c) for n, c, _ in facs}
    movable = [n for n, _, _ in facs if n not in FIXED]
    poolRgb, poolLab = candidates()
    toOrig = {n: de2000_vec(poolLab, orig[n]) for n in movable}
    fixedD = [de2000_vec(poolLab, orig[n]) for n, _, _ in facs if n in FIXED]
    rng = random.Random(SEED)
    crowd = {n: min(de2000(orig[n], orig[m]) for m in orig if m != n) for n in movable}
    orders = [sorted(movable, key=lambda n: (-WEIGHT.get(n, 1), -crowd[n])), sorted(movable, key=lambda n: (-WEIGHT.get(n, 1), crowd[n]))]
    for _ in range(ORDERS):
        o = movable[:]
        rng.shuffle(o)
        o.sort(key=lambda n: -WEIGHT.get(n, 1) + rng.random() * 2)   # heavy ones tend to go first
        orders.append(o)
    cost = lambda r: sum(WEIGHT.get(n, 1) * v[1] for n, v in r.items())
    if "--max" not in sys.argv:
        dmin = float(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else DMIN
        best = None
        for o in orders:
            r = place(o, toOrig, fixedD, poolRgb, poolLab, dmin)
            if r is not None and (best is None or cost(r) < cost(best)):
                best = r
        if best is None:
            sys.exit(f"no placement keeps dE2000 >= {dmin}")
        return dmin, best, orig
    lo, hi, best = 5.0, 45.0, None
    while hi - lo > 0.25:                                 # the largest dmin some order can still place
        mid = (lo + hi) / 2
        found = None
        for o in orders:
            r = place(o, toOrig, fixedD, poolRgb, poolLab, mid)
            if r is not None:
                found = r
                break
        if found:
            lo, best = mid, found
        else:
            hi = mid
    dmin = lo - 1.0                                       # a little slack so the "least movement" search has room
    for o in orders:
        r = place(o, toOrig, fixedD, poolRgb, poolLab, dmin)
        if r is not None and cost(r) < cost(best):
            best = r
    return dmin, best, orig


def min_pair(colours):
    labs = {n: srgb_to_lab(c) for n, c in colours.items()}
    names = list(labs)
    worst = (1e9, None, None)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = de2000(labs[a], labs[b])
            if d < worst[0]:
                worst = (d, a, b)
    return worst


def main():
    with open(FACTIONS, encoding="latin-1", newline="") as fh:   # keep the file's mixed CRLF/LF line ends
        text = fh.read()
    facs = read_factions(text)
    if "--only" in sys.argv:   # --only a,b,c: move just these, every other faction keeps its colour
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
        FIXED.update(n for n, _, _ in facs if n not in only)
    before = {n: c for n, c, _ in facs}
    dmin, chosen, _orig = solve(facs)
    after = {n: (chosen[n][0] if n in chosen else c) for n, c, _ in facs}
    wb, wa = min_pair(before), min_pair(after)
    print(f"closest pair before: {wb[1]} / {wb[2]}  dE2000 {wb[0]:.1f}")
    print(f"closest pair after:  {wa[1]} / {wa[2]}  dE2000 {wa[0]:.1f}   (target {dmin:.1f})")
    print(f"{'faction':<14} {'before':<15} {'after':<15} shift")
    for n, c, _ in facs:
        shift = chosen[n][1] if n in chosen else 0.0
        print(f"{n:<14} {str(c):<15} {str(after[n]):<15} {shift:5.1f}{'  (fixed)' if n in FIXED else ''}")
    if "--apply" not in sys.argv:
        print("dry run; --apply writes descr_sm_factions.txt")
        return
    bdir = MOD / f"data/_backup_faction_colours_{date.today().isoformat()}"
    bdir.mkdir(exist_ok=True)
    if not (bdir / FACTIONS.name).exists():
        shutil.copy2(FACTIONS, bdir / FACTIONS.name)
    for n, c, (s, e) in sorted(facs, key=lambda f: f[2][0], reverse=True):
        r, g, b = after[n]
        old = text[s:e]
        new = re.sub(r"red\s+\d+,\s*green\s+\d+,\s*blue\s+\d+", f"red {r}, green {g}, blue {b}", old)
        text = text[:s] + new + text[e:]
    with open(FACTIONS, "w", encoding="latin-1", newline="") as fh:
        fh.write(text)
    print(f"written; backup in {bdir}")


if __name__ == "__main__":
    main()
