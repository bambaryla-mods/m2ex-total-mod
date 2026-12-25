"""Custom battle locations (data/custom_locations.txt) and the one tile every historical look battle is fought on.
User 2026-12-18: "fix the custom battle map positions because they point at sea now": the file still held the tiles of the
510x288 map. Each place is put at its real spot: the nearest tile of the right ground, climate and surroundings.
usage: python custom_locations.py [--apply]     (no flag: only print). Part of world_sat/regen.sh: run after any map change."""
import glob, os, re, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "world_sat")]
import worldlib as wl
import proj

SD = os.path.abspath(os.path.join(HERE, "..", "..", "data"))
BASE = os.path.join(SD, "world", "maps", "base")
FILE = os.path.join(SD, "custom_locations.txt")
BATTLES = os.path.join(SD, "world", "maps", "battle", "custom", "*", "descr_battle.txt")
LOOK = "Lombardy"            # the historical battles' tile
CLIMATES = {wl.CONIF: "temperate_coniferous_forest", wl.DECID: "temperate_deciduous_forest", wl.STEPPE: "steppe", wl.SANDY: "sandy_desert",
            wl.ROCKY: "rocky_desert", wl.SEMI: "semi_arid", wl.MEDIT: "mediterranean", wl.HIGHL: "highland", wl.ALPINE: "alpine"}
PLAIN, HILL, WOOD, SWAMP = (wl.LOWF, wl.MEDF, wl.HIGHF), (wl.HILLS,), (wl.SPARSE,), (wl.SWAMP,)
DESERT = PLAIN + (wl.WILD,)
C, D, S, SA, R, SE, M, H, A = (wl.CONIF, wl.DECID, wl.STEPPE, wl.SANDY, wl.ROCKY, wl.SEMI, wl.MEDIT, wl.HIGHL, wl.ALPINE)
# name: lon, lat, ground, climates, what must be near ("" = away from water, "sea", "lake", "ford")
PLACES = {
    "Scottish Glen": (-4.6, 57.0, HILL, (C, D, H, A), ""), "Welsh Highland": (-3.7, 52.5, HILL, (C, D, H, A), ""),
    "Bretagne": (-3.0, 48.1, PLAIN, (D,), ""), "Open Forest": (24.6, 46.0, WOOD, (C, D, A), ""),
    "Swiss Alp": (8.2, 46.8, HILL, (A,), ""), "Eifel Mountains": (6.8, 50.3, HILL, (D, C), ""),
    "Morocco": (-7.0, 32.0, DESERT + HILL, (R, SE), ""), "Tuscany": (11.3, 43.4, PLAIN + HILL, (M, D), ""),
    "Baranya": (18.2, 46.1, PLAIN, (D, M), ""), "Estonia": (26.0, 58.8, PLAIN, (C, D), ""),
    "Andalusia": (-4.8, 37.5, PLAIN, (M, SE), ""), "Spanish Plain": (-3.4, 39.3, PLAIN, (SE, M, S), ""),
    "English Plain": (-0.9, 52.4, PLAIN, (D,), ""), "Armenia": (44.0, 40.3, HILL + DESERT, (R, SE, S, M, A), ""),
    "Spanish Hills": (-5.2, 40.4, HILL, (M, SE, D), ""), "Cuman Steppe": (38.5, 48.3, PLAIN + (wl.WILD,), (S,), ""),
    "Saharan Sands": (3.0, 30.5, DESERT, (SA,), ""), "Lebanon": (36.0, 34.0, HILL, (R, M, SE), ""),
    "Arabia": (46.0, 23.0, DESERT, (SA,), ""), "The Sea of Grass": (33.0, 47.6, PLAIN + (wl.WILD,), (S,), ""),
    "Carpathia": (24.4, 48.3, HILL, (A, C, D), ""), "Spanish Shore": (-0.7, 38.0, DESERT + HILL, (M, SE, S, R, H), "sea"),
    "Irish Shore": (-9.0, 53.0, PLAIN, (D, C), "sea"), "Palm Beach": (56.4, 25.0, DESERT, (SA, R), "sea"),
    "Lombardy": (9.8, 45.4, PLAIN, (M, D), ""), "Nordic Lake": (14.5, 60.0, PLAIN + WOOD, (C,), "lake"),
    "Russian Swamps": (28.0, 52.3, SWAMP, (C, D), ""), "River Seine": (2.8, 48.6, None, (D, M), "ford"),
    "River Jordan": (35.5, 32.2, None, (R, SE, M, SA), "ford"),       # no Jordan on this map: a Nile ford
    "River Po": (10.5, 45.0, None, (M, D), "ford"),
}


class Map:
    def __init__(self):
        self.reg, self.hei, self.gro, self.cli, self.fea = (wl.tga_read(os.path.join(BASE, f))[0] for f in wl.FILES)
        self.H, self.W = self.reg.shape[:2]
        self.ground, self.climate = self.gro[1::2, 1::2], self.cli[1::2, 1::2]
        is_ = wl.is_
        self.water = is_(self.reg, wl.SEA_R) | is_(self.reg, wl.PORT)
        lab, n = ndimage.label(is_(self.reg, wl.SEA_R)); size = np.bincount(lab.ravel()); size[0] = 0
        self.ocean, self.lake = size[lab] > 20000, (lab > 0) & (size[lab] < 20000) & (size[lab] >= 4)
        self.town = is_(self.reg, wl.SETTLE)
        self.rock = np.any([is_(self.gro, c) for c in wl.IMPG], 0)
        self.rock = self.rock[1::2, 1::2]
        self.river = is_(self.fea, wl.RIVER) | is_(self.fea, wl.FORD) | is_(self.fea, wl.SOURCE)
        self.ford = is_(self.fea, wl.FORD)
        self.land = ~self.water & ~is_(self.reg, wl.WASTE) & ~self.town
        self.far = lambda m: ndimage.distance_transform_cdt(~m, "chessboard")
        self.dw, self.dt, self.dr = self.far(self.water), self.far(self.town), self.far(self.river)
        self.do, self.dl, self.dk = self.far(self.ocean), self.far(self.lake), self.far(self.rock)

    def legal(self, x, y):
        """game tile on open land: not sea, port, town, rock or the ice frame"""
        r = self.H - 1 - y
        return 0 <= x < self.W and 0 <= r < self.H and bool(self.land[r, x] and not self.rock[r, x])


def find(m, name):
    lon, lat, ground, climates, near = PLACES[name]
    x0, r0 = proj.fwd(lon, lat)
    yy, xx = np.mgrid[0:m.H, 0:m.W]
    dist = np.hypot(xx + .5 - x0, yy + .5 - r0)
    ok = m.land & ~m.rock & (m.dt >= 3) & (dist < 130)
    ok &= np.any([wl.is_(m.climate, c) for c in climates], 0)
    if ground:
        ok &= np.any([wl.is_(m.ground, c) for c in ground], 0)
        same = np.any([wl.is_(m.ground, c) for c in ground], 0)
        dist = dist + 12 * (1 - ndimage.uniform_filter(same.astype(float), 3))       # the same ground all around
    if near == "ford":
        ok &= m.ford & (m.dw >= 3)
    else:
        ok &= m.dr >= 2
        ok &= {"": m.dw >= 4, "sea": m.do == 1, "lake": (m.dl == 1) & (m.do > 4)}[near]
    if not ok.any():
        sys.exit(f"{name}: no tile")
    dist[~ok] = np.inf
    r, x = np.unravel_index(np.argmin(dist), dist.shape)
    return int(x), int(m.H - 1 - r), CLIMATES[tuple(int(v) for v in m.climate[r, x])], float(np.hypot(x + .5 - x0, r + .5 - r0))


def locations(text):
    return {n.strip(): (int(x), int(y)) for n, x, y in
            re.findall(r"custom_location[ \t]+([^\r\n]+)\r?\n\{\s*location[ \t]+(\d+)[ \t]+(\d+)", text)}


def apply_text(text, got):
    for n, (x, y, cli, _d) in got.items():
        pat = re.compile(r"(custom_location[ \t]+" + re.escape(n) + r"[ \t]*\r?\n\{\s*location[ \t]+)\d+[ \t]+\d+([^\r\n]*?)(\r?\n.*?climate[ \t]+)\w+", re.S)
        text, k = pat.subn(lambda q: f"{q[1]}{x}\t{y}{q[3]}{cli}", text, count=1)
        assert k == 1, n
    return text


def main():
    m = Map()
    raw = open(FILE, "rb").read().decode("latin-1")
    assert set(locations(raw)) == set(PLACES), set(locations(raw)) ^ set(PLACES)
    got = {n: find(m, n) for n in PLACES}
    for n, (x, y, cli, d) in got.items():
        print(f"{n:17} {x:5} {y:5}  {cli:28} {d:5.1f} tiles from the real spot")
    if "--apply" not in sys.argv:
        return
    out = apply_text(raw, got)
    open(FILE, "wb").write(out.encode("latin-1"))
    x, y = got[LOOK][:2]
    n = 0
    for p in glob.glob(BATTLES):
        t = open(p, "rb").read().decode("latin-1")
        t2 = re.sub(r"(?m)^(battle[ \t]+)\d+,[ \t]*\d+", rf"\g<1>{x}, {y}", t)
        t2 = re.sub(r"(?m)^(character\t.*, x )\d+, y \d+", rf"\g<1>{x}, y {y}", t2)
        if t2 != t:
            open(p, "wb").write(t2.encode("latin-1")); n += 1
    print(f"written: {len(got)} locations, {n} historical battles -> {LOOK} {x}, {y}")


if __name__ == "__main__":
    main()
