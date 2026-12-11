"""Paint a land bridge between London and Bruges regions (SS6.3 base map).
Patches pixel bytes inside the original TGA files so header/format stay identical."""
import sys, os, shutil
import numpy as np

BASE = sys.argv[1]
DRY = "--dry" in sys.argv

BRIDGES = {
    # name: (tiles [(x,row)], west colour, east colour, split x: x<=split -> west)
    "channel": ([(89, 73), (90, 73), (91, 73),
                 (88, 74), (89, 74), (90, 74), (91, 74), (92, 74),
                 (89, 75), (90, 75)], (232, 41, 46), (232, 90, 41), 89),
    "northchannel": ([(41, 45), (42, 45),
                      (36, 46), (37, 46), (38, 46), (39, 46), (40, 46),
                      (38, 47), (39, 47), (40, 47), (41, 47)], (10, 232, 10), (133, 133, 133), 38),
}
TILES, WEST, EAST, SPLIT = BRIDGES[sys.argv[2]]


class Tga:
    def __init__(self, path):
        self.path = path
        self.raw = bytearray(open(path, "rb").read())
        idlen, cmtype, itype = self.raw[0], self.raw[1], self.raw[2]
        assert cmtype == 0 and itype == 2, (path, cmtype, itype)
        self.w = self.raw[12] | self.raw[13] << 8
        self.h = self.raw[14] | self.raw[15] << 8
        bpp = self.raw[16]
        assert bpp == 24, (path, bpp)
        self.top = bool(self.raw[17] & 0x20)
        self.off = 18 + idlen
        n = self.w * self.h * 3
        a = np.frombuffer(bytes(self.raw[self.off:self.off + n]), np.uint8).reshape(self.h, self.w, 3)
        a = a[:, :, ::-1]  # BGR->RGB
        if not self.top:
            a = a[::-1]
        self.a = a.copy()

    def save(self):
        a = self.a if self.top else self.a[::-1]
        b = np.ascontiguousarray(a[:, :, ::-1]).tobytes()
        self.raw[self.off:self.off + len(b)] = b
        open(self.path, "wb").write(self.raw)


def nearest_fill(arr, newland, donor_mask):
    ys, xs = np.where(donor_mask)
    for y, x in zip(*np.where(newland)):
        d = (ys - y) ** 2 + (xs - x) ** 2
        i = d.argmin()
        arr[y, x] = arr[ys[i], xs[i]]


reg = Tga(os.path.join(BASE, "map_regions.tga"))
hei = Tga(os.path.join(BASE, "map_heights.tga"))
gro = Tga(os.path.join(BASE, "map_ground_types.tga"))
cli = Tga(os.path.join(BASE, "map_climates.tga"))
fea = Tga(os.path.join(BASE, "map_features.tga"))

# region map
for x, y in TILES:
    cur = tuple(reg.a[y, x])
    assert cur == (41, 140, 233), ((x, y), cur)
    assert tuple(fea.a[y, x]) == (0, 0, 0), ("feature on tile", (x, y))
    reg.a[y, x] = WEST if x <= SPLIT else EAST

# hi-res mask of bridge
H, W = hei.a.shape[:2]
mask = np.zeros((H, W), bool)
for x, y in TILES:
    mask[2 * y:2 * y + 3, 2 * x:2 * x + 3] = True

h = hei.a.astype(int)
sea_h = (h[..., 0] == 0) & (h[..., 1] == 0) & (h[..., 2] > 200)
newland = mask & sea_h
print("new land hi-res pixels:", int(newland.sum()))

land_after = ~sea_h | newland
interior = np.zeros_like(land_after)
interior[1:-1, 1:-1] = np.all([np.roll(np.roll(land_after, dy, 0), dx, 1)[1:-1, 1:-1]
                               for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
for y, x in zip(*np.where(newland)):
    v = 6 if interior[y, x] else 3
    hei.a[y, x] = (v, v, v)

# ground types: copy nearest ordinary land colour
g = gro.a.astype(int)
g_sea = (g[..., 1] == 0) & (g[..., 2] == 0) & (g[..., 0] > 0)
bad = (g == (255, 255, 255)).all(-1) | (g == (64, 64, 64)).all(-1) | (g == (0, 255, 128)).all(-1) | (g == (0, 0, 0)).all(-1)
win = np.zeros_like(mask)
ys, xs = np.where(mask)
win[ys.min() - 20:ys.max() + 20, xs.min() - 20:xs.max() + 20] = True
nl_g = mask & g_sea
nearest_fill(gro.a, nl_g, win & ~g_sea & ~bad & ~mask)

c = cli.a.astype(int)
c_sea = (c[..., 0] == 0) & (c[..., 1] == 0) & (c[..., 2] > 200)
nearest_fill(cli.a, mask & c_sea, win & ~c_sea & ~mask)

from collections import Counter
print("ground used:", Counter(tuple(v) for v in gro.a[mask]))
print("climate used:", Counter(tuple(v) for v in cli.a[mask]))

if not DRY:
    for t in (reg, hei, gro, cli):
        t.save()
    print("saved")
