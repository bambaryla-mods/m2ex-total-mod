# Read-only research scan for the winter-campaign design: climate per tile, cold provinces, watchtower coverage.
import sys, re, collections
import numpy as np
from PIL import Image

MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3"
BASE = MOD + r"\data\world\maps\base"
STRAT = MOD + r"\data\world\maps\campaign\imperial_campaign\descr_strat.txt"

CLIM = {
    (236, 0, 140): (0, "mediterranean"), (102, 45, 145): (1, "sandy_desert"), (146, 39, 143): (2, "rocky_desert"),
    (237, 20, 91): (3, "unused1_snow"), (237, 28, 36): (4, "steppe"), (242, 101, 34): (5, "deciduous"),
    (247, 148, 29): (6, "coniferous"), (255, 242, 0): (7, "unused2_permafrost"), (141, 198, 63): (8, "highland"),
    (57, 181, 74): (9, "alpine"), (0, 166, 81): (10, "tropical"), (0, 114, 188): (11, "semi_arid"),
}

reg = np.array(Image.open(BASE + r"\map_regions.tga").convert("RGB"))
W, H = reg.shape[1], reg.shape[0]
cl = np.array(Image.open(BASE + r"\map_climates.tga").convert("RGB"))
gt = np.array(Image.open(BASE + r"\map_ground_types.tga").convert("RGB"))
print("tiles", W, H, "vertex", cl.shape[1], cl.shape[0])

# centre vertex of tile (tx,row) = (2tx+1, 2row+1)
clc = cl[1::2, 1::2][:H, :W]
gtc = gt[1::2, 1::2][:H, :W]

# climate index grid
cidx = np.full((H, W), -1, dtype=np.int16)
for col, (i, _n) in CLIM.items():
    m = np.all(clc == np.array(col, dtype=np.uint8), axis=2)
    cidx[m] = i

# region colours -> names
names = {}
raw = open(BASE + r"\descr_regions.txt", encoding="latin-1").read().splitlines()
curname = None
body = []
def flush():
    if curname is None:
        return
    for b in body:
        parts = b.split()
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            names[tuple(int(p) for p in parts)] = curname
            return
for l in raw:
    if not l.strip() or l.lstrip().startswith(";"):
        continue
    if not l[0].isspace():
        flush()
        curname = l.strip()
        body = []
    else:
        body.append(l.strip())
flush()
print("regions parsed", len(names))

# ground-type colours of interest
DENSE = (0, 64, 0)
gt_counts = collections.Counter()
# north strip in new frame: game y >= 801  <=> row <= 887-1-801 = 85
rows_north = slice(0, 86)
for row in range(0, 86):
    for tx in range(0, W, 3):
        gt_counts[tuple(int(v) for v in gtc[row, tx])] += 1
print("ground types sampled in north strip rows 0-85 (every 3rd col):")
for c, n in gt_counts.most_common(15):
    print("  ", c, n)

# climate histogram overall and by band
def hist(mask):
    out = collections.Counter()
    vals, cnts = np.unique(cidx[mask], return_counts=True)
    for v, c in zip(vals, cnts):
        out[int(v)] = int(c)
    return out

rowsgrid = np.arange(H)[:, None].repeat(W, axis=1)
colsgrid = np.arange(W)[None, :].repeat(H, axis=0)
gy = H - 1 - rowsgrid
print("climate histogram whole map:", dict(sorted(hist(np.ones((H, W), bool)).items())))
print("climate histogram north strip (y>=801):", dict(sorted(hist(gy >= 801).items())))
print("climate histogram east strip x>=1420 y>=700:", dict(sorted(hist((colsgrid >= 1420) & (gy >= 700)).items())))
print("climate histogram west x<400 (Americas NA band) y>=600:", dict(sorted(hist((colsgrid < 400) & (gy >= 600)).items())))

# region per tile
regname = np.empty((H, W), dtype=object)
flat = reg.reshape(-1, 3)
keys = flat[:, 0].astype(np.int32) * 65536 + flat[:, 1].astype(np.int32) * 256 + flat[:, 2].astype(np.int32)
lut = {c[0] * 65536 + c[1] * 256 + c[2]: n for c, n in names.items()}
uniq, inv = np.unique(keys, return_inverse=True)
nm_u = np.array([lut.get(int(u), None) for u in uniq], dtype=object)
regname = nm_u[inv].reshape(H, W)

dense = np.all(gtc == np.array(DENSE, dtype=np.uint8), axis=2)
COLD = {3, 6, 7}
cold = np.isin(cidx, list(COLD))

# per region: tiles, passable-ish (not dense forest) cold tiles, mean y
stats = collections.defaultdict(lambda: [0, 0, 0, 0.0])  # tiles, cold, cold_open, sum_y
for row in range(H):
    for tx in range(W):
        n = regname[row, tx]
        if n is None:
            continue
        s = stats[n]
        s[0] += 1
        s[3] += (H - 1 - row)
        if cold[row, tx]:
            s[1] += 1
            if not dense[row, tx]:
                s[2] += 1

# settlements per region from descr_strat (owner)
txt = open(STRAT, encoding="latin-1").read()
owner = {}
cur = None
for l in txt.splitlines():
    m = re.match(r"^faction\s+([a-z_]+)", l)
    if m:
        cur = m.group(1)
    m = re.match(r"^\s*region\s+(\S+)", l)
    if m and cur:
        owner.setdefault(m.group(1), cur)
towers = []
for m in re.finditer(r"^watchtower\s+(\d+)\s+(\d+)", txt, re.M):
    towers.append((int(m.group(1)), int(m.group(2))))
print("watchtowers", len(towers))

rows_out = []
for n, s in stats.items():
    if n is None or n.endswith("Sea") or s[0] == 0:
        continue
    share = s[1] / s[0]
    if share >= 0.25:
        rows_out.append((share, n, s[0], s[1], s[2], s[3] / s[0], owner.get(n, "?")))
rows_out.sort(reverse=True)
print(f"regions with >=25% cold-climate tiles (snow/conifer/permafrost): {len(rows_out)}")
for r in rows_out[:200]:
    print(f"  {r[1]:32s} tiles {r[2]:5d} cold {r[3]:5d} ({r[0]*100:5.1f}%) open-cold {r[4]:5d} meanY {r[5]:6.1f} owner {r[6]}")

# watchtower coverage of open cold land
tw = np.zeros((H, W), bool)
for (x, y) in towers:
    row = H - 1 - y
    if 0 <= row < H and 0 <= x < W:
        tw[row, x] = True
from scipy.ndimage import maximum_filter
for R in (3, 5, 8):
    cov = maximum_filter(tw.astype(np.uint8), size=2 * R + 1) > 0
    open_cold = cold & ~dense & (regname != None)
    print(f"open cold land tiles {int(open_cold.sum())}; within {R} tiles (Chebyshev) of a watchtower: {int((open_cold & cov).sum())} ({100.0*(open_cold & cov).sum()/max(1,open_cold.sum()):.1f}%)")
print("towers on cold tiles:", sum(1 for (x, y) in towers if cold[H - 1 - y, x]))

# ---- realm aggregation (realm_data.nut regions) ----
rd = open(MOD + r"\script\ss63\realm_data.nut", encoding="utf-8").read()
realms = []
for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "([^"]+)", provinces = \[([^\]]*)\] \}', rd):
    provs = re.findall(r'"([^"]+)"', m.group(4))
    realms.append((m.group(1), m.group(2), provs))
print("realms parsed", len(realms))
perm = (cidx == 7) | (cidx == 3)
conif = (cidx == 6)
pstats = collections.defaultdict(lambda: [0, 0, 0])  # tiles, permafrost/snow, conifer
for row in range(H):
    for tx in range(W):
        n = regname[row, tx]
        if n is None:
            continue
        s = pstats[n]
        s[0] += 1
        if perm[row, tx]:
            s[1] += 1
        elif conif[row, tx]:
            s[2] += 1
out = []
for rid, rname, provs in realms:
    t = sum(pstats[p][0] for p in provs)
    a = sum(pstats[p][1] for p in provs)
    b = sum(pstats[p][2] for p in provs)
    if t == 0:
        continue
    ys = [stats[p][3] / max(1, stats[p][0]) for p in provs if stats[p][0]]
    own = ",".join(sorted(set(owner.get(p, "?") for p in provs)))
    if (a + b) / t >= 0.30:
        out.append(((a + b) / t, rname, rid, len(provs), a / t, b / t, sum(ys) / len(ys), own))
out.sort(reverse=True)
print(f"realms with >=30% cold tiles: {len(out)}")
for r in out:
    print(f"  {r[1]:26s} ({r[2]:22s}) {r[3]} prov cold {r[0]*100:5.1f}% (perm/snow {r[4]*100:4.1f}%, conifer {r[5]*100:4.1f}%) meanY {r[6]:6.1f} owners {r[7]}")
cwp = [p for p, o in owner.items() if o == "commonwealth"]
print("commonwealth start provinces:", len(cwp))
for p in cwp:
    s = pstats[p]
    print(f"   {p:28s} cold {100.0*(s[1]+s[2])/max(1,s[0]):5.1f}%  meanY {stats[p][3]/max(1,stats[p][0]):6.1f}")

# ---- tower coverage per selected realms ----
sel = ["Novgorod", "Muscovy", "Livonia", "Pomorie", "Vyatka", "Perm", "Tatarstan", "Finland", "Uplands", "Norway", "Sweden", "Sibir", "Baraba", "Lituania", "Lithuania", "Belarus"]
realm_by_name = {r[1]: r for r in realms}
covs = {}
for R in (4, 6):
    covs[R] = maximum_filter(tw.astype(np.uint8), size=2 * R + 1) > 0
for nm in sel:
    r = realm_by_name.get(nm)
    if r is None:
        continue
    mask = np.isin(regname, r[2])
    oc = mask & cold & ~dense
    ntw = sum(1 for (x, y) in towers if mask[H - 1 - y, x])
    print(f"  {nm:12s} towers {ntw:3d}  open-cold {int(oc.sum()):6d}  <=4: {100.0*(oc&covs[4]).sum()/max(1,oc.sum()):5.1f}%  <=6: {100.0*(oc&covs[6]).sum()/max(1,oc.sum()):5.1f}%")
# north strip passable tiles
ns = (gy >= 801)
print("north strip tiles:", int(ns.sum()), " not dense forest & has region:", int((ns & ~dense & (regname != None)).sum()))
# which provinces have tiles in the north strip
cnt = collections.Counter(regname[ns & (regname != None)].tolist())
print("provinces touching the north strip (tiles):", cnt.most_common(30))

# ---- per faction: start provinces in cold (>=40% cold tiles) ----
byfac = collections.defaultdict(lambda: [0, 0, []])
for p, o in owner.items():
    s = pstats[p]
    if s[0] == 0:
        continue
    c = (s[1] + s[2]) / s[0]
    byfac[o][0] += 1
    if c >= 0.40:
        byfac[o][1] += 1
        byfac[o][2].append(p.replace("_Province", ""))
print("faction: start provinces, of which cold>=40%")
for o, v in sorted(byfac.items(), key=lambda kv: -kv[1][1] / max(1, kv[1][0])):
    print(f"  {o:14s} {v[0]:4d} {v[1]:4d}  {100.0*v[1]/max(1,v[0]):5.1f}%  {', '.join(v[2][:8])}")

print("---- R=10 (vanilla tower sight) ----")
cov10 = maximum_filter(tw.astype(np.uint8), size=21) > 0
for nm in sel:
    r = realm_by_name.get(nm)
    if r is None:
        continue
    mask = np.isin(regname, r[2])
    oc = mask & cold & ~dense
    print(f"  {nm:12s} <=10: {100.0*(oc&cov10).sum()/max(1,oc.sum()):5.1f}%")

print("---- tiers of provinces with >=40% cold tiles ----")
sumx = collections.defaultdict(float)
for row in range(0, H, 1):
    rn = regname[row]
    for tx in range(0, W, 1):
        n = rn[tx]
        if n is not None:
            sumx[n] += tx
prov_realm = {}
for rid, rname, provs in realms:
    for p in provs:
        prov_realm[p] = rname
BRIT = {"Scotland", "Argyll", "Ireland", "Northumbria", "Wales", "Britannia", "Hibernia", "Caledonia"}
HIMAL = {"Kashmir", "Altishahr"}
tiers = collections.defaultdict(list)
for n, s in stats.items():
    if n is None or s[0] == 0 or n == "Wasteland_Province":
        continue
    ps = pstats[n]
    c = (ps[1] + ps[2]) / ps[0]
    if c < 0.40:
        continue
    mx = sumx[n] / s[0]
    my = s[3] / s[0]
    rn = prov_realm.get(n, "?")
    if rn in BRIT or n.split("_")[0] in ("Caernarvon",):
        t = "british_isles"
    elif rn in HIMAL or n.split("_")[0] in ("Gilgit", "Srinagar", "Khotan", "Kashgar", "Faizabad", "Aksu", "Osh", "Yarkand", "Thanesar"):
        t = "himalaya_tarim"
    elif mx < 420 or my < 650 and mx < 700:
        t = "numerica"
    else:
        t = "old_world_north"
    tiers[t].append((n.replace("_Province", ""), rn, owner.get(n, "?"), round(c * 100), round(mx), round(my)))
for t, lst in tiers.items():
    print(t, len(lst))
    print("   ", "; ".join(f"{a} ({b}, {c}, {d}%)" for a, b, c, d, _x, _y in sorted(lst, key=lambda r: r[1])))

print("---- numerica cold provinces mean x/y ----")
for t, lst in tiers.items():
    if t != "numerica":
        continue
    xs = [r[4] for r in lst]
    print("x range", min(xs), max(xs))
    print(", ".join(f"{a}({x},{y})" for a, b, c, d, x, y in sorted(lst, key=lambda r: -r[4])[:12]))
wl = (regname == "Wasteland_Province") & cold
cols = np.where(wl)[1]
rowsw = np.where(wl)[0]
print("wasteland cold tiles:", int(wl.sum()), " with x<400:", int((cols < 400).sum()), " x>=400 & y>=801:", int(((cols >= 400) & ((H - 1 - rowsw) >= 801)).sum()), " x>=400 & y<801:", int(((cols >= 400) & ((H - 1 - rowsw) < 801)).sum()))
