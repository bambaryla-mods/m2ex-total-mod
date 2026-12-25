"""Castle site finder (2026-11-27, analysis draft - writes nothing into the mod).
usage: python -I castle_sites.py <out_dir> [Province ...]

For every province: least-cost routes from each neighbouring town to the province's town (ground-type + slope cost).
A castle should sit where such a route is pinched - a valley or pass between high or impassable ground - on a tile
a settlement may stand on, overlooking the route, well away from the town. Renders a preview PNG per province asked
for (old site = the castles.nut ring-search replica, new site = best score) and writes sites.json.
"""
import os, re, sys, json, heapq
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
OUT = sys.argv[1]
ASK = sys.argv[2:]; JOBS = 6; PART = None
if "--part" in ASK:
    PART = int(ASK[ASK.index("--part") + 1]); ASK = ASK[:ASK.index("--part")]
os.makedirs(OUT, exist_ok=True)

reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
TH, TW = reg.shape[:2]
gv = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))
hv = np.array(Image.open(os.path.join(BASE, "map_heights.tga")).convert("RGB"))[..., 0].astype(np.float32)
feat = np.array(Image.open(os.path.join(BASE, "map_features.tga")).convert("RGB"))
gro = gv[1::2, 1::2][:TH, :TW]
# tile height = mean of its 3x3 vertices
hgt = ndimage.uniform_filter(hv, 3)[1::2, 1::2][:TH, :TW]

eq = lambda a, c: (a == np.array(c, dtype=a.dtype)).all(-1)
sea = eq(gro, (64, 0, 0)) | eq(gro, (196, 0, 0)) | eq(gro, (128, 0, 0)) | eq(reg, (41, 140, 233))
impass = eq(gro, (64, 64, 64)) | sea
mtn_hi = eq(gro, (196, 128, 128))
mtn_lo = eq(gro, (98, 65, 65))
dense = eq(gro, (0, 64, 0))
sparse = eq(gro, (0, 128, 0))
hills = eq(gro, (128, 128, 64))
swamp = eq(gro, (0, 255, 128))
# map_features: blue river, white river source, cyan ford (the only place an army crosses), yellow cliff
ford = eq(feat, (0, 255, 255))
river = eq(feat, (0, 0, 255)) | eq(feat, (255, 255, 255)) | ford
cliff = eq(feat, (255, 255, 0))
settle_px = eq(reg, (0, 0, 0))
port_px = eq(reg, (255, 255, 255))
# watchtowers (descr_strat, engine coords: y up)
tower_px = np.zeros((TH, TW), bool)
for l in open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1"):
    m = re.match(r"\s*watchtower\s+(\d+)[\s,]+(\d+)", l)
    if m:
        x, y = int(m.group(1)), int(m.group(2))
        if 0 <= x < TW and 0 <= y < TH:
            tower_px[TH - 1 - y, x] = True

# movement cost per tile
cost = np.ones((TH, TW), np.float32)
cost[hills | sparse] = 1.6
cost[dense | swamp] = 2.5
cost[mtn_lo] = 4.0
cost[mtn_hi] = 7.0
gy, gx = np.gradient(hgt)
cost += np.clip(np.hypot(gx, gy) / 6.0, 0, 3)
cost[ford] = np.maximum(cost[ford], 1.5)
blocked = impass | (river & ~ford) | cliff
cost[blocked] = np.inf
walk = ~blocked

# "rough" = ground an army avoids; a pass is easy ground hemmed in by rough ground (or a ford over a river)
rough = blocked | mtn_hi | mtn_lo
# where a settlement may stand (engine: not dense forest/mountains/impassable/river; not bordering a settlement, port,
# watchtower or fort)
near_sett = ndimage.binary_dilation(settle_px | port_px, iterations=2) | ndimage.binary_dilation(tower_px, iterations=1)
can_build = walk & ~(mtn_hi | mtn_lo | dense | swamp | river | near_sett | settle_px)

RING8 = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def cuts_passage(r, c):
    """True when a settlement on (r, c) could split the walkable ground: its walkable neighbours must form ONE group
    moving only between neighbours, side to side (no squeezing past the castle's corner diagonally) - then any path
    through the tile can step around it."""
    cells = [(dr, dc) for dr, dc in RING8 if 0 <= r + dr < TH and 0 <= c + dc < TW and walk[r + dr, c + dc]]
    if not cells:
        return True
    seen, todo = {cells[0]}, [cells[0]]
    while todo:
        a = todo.pop()
        for b in cells:
            if b not in seen and abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1:
                seen.add(b); todo.append(b)
    return len(seen) != len(cells)

# --- provinces ---------------------------------------------------------------------------------------------------------
col2prov, prov2sett = {}, {}
cur = None
for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = l.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        cur = [s.strip()]; continue
    if cur is None:
        continue
    cur.append(s.strip().split(";")[0].strip())
    body = [x for x in cur[1:] if not x.startswith("legion")]
    if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
        col2prov[tuple(map(int, body[3].split()))] = cur[0]
        prov2sett[cur[0]] = body[0]
key = reg[..., 0].astype(np.int64) * 65536 + reg[..., 1].astype(np.int64) * 256 + reg[..., 2]
plist = sorted(col2prov.values())
pid = np.full((TH, TW), -1, np.int32)
for c, p in col2prov.items():
    pid[key == c[0] * 65536 + c[1] * 256 + c[2]] = plist.index(p)
# settlement pixel -> the province it belongs to (the one surrounding it)
town = {}
for r, c in zip(*np.where(settle_px)):
    win = pid[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].ravel()
    win = win[win >= 0]
    if len(win):
        town[int(np.bincount(win).argmax())] = (int(r), int(c))
for i, (r, c) in town.items():
    pid[r, c] = i


def dijkstra(src, allowed):
    """8-neighbour least-cost search inside `allowed`, on the bounding box only (scipy csgraph)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra as cs_dijkstra
    rows, cols = np.where(allowed)
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    a = allowed[r0:r1, c0:c1] & np.isfinite(cost[r0:r1, c0:c1])
    a[src[0] - r0, src[1] - c0] = True
    h, w = a.shape
    idx = np.arange(h * w).reshape(h, w)
    cst = np.where(a, cost[r0:r1, c0:c1], 0)
    I, J, V = [], [], []
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        # source / destination windows of the same shape (b = a shifted by dr, dc)
        sa = (slice(0, h - dr), slice(max(0, -dc), w - max(0, dc)))
        sb = (slice(dr, h), slice(max(0, dc), max(0, dc) + (w - abs(dc))))
        m = a[sa] & a[sb]
        ia, ib = idx[sa][m], idx[sb][m]
        f = 1.414 if dr and dc else 1.0
        I += [ia, ib]; J += [ib, ia]; V += [cst[sb][m] * f, cst[sa][m] * f]
    g = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(h * w, h * w)).tocsr()
    d, pred = cs_dijkstra(g, indices=idx[src[0] - r0, src[1] - c0], return_predecessors=True)
    dist = np.full((TH, TW), np.inf, np.float32)
    dist[r0:r1, c0:c1] = d.reshape(h, w)
    prev = {}

    class Prev(dict):
        def __getitem__(self, rc):
            p = pred[idx[rc[0] - r0, rc[1] - c0]]
            return (int(p // w + r0), int(p % w + c0))
    return dist, Prev()


DISK = np.hypot(*np.mgrid[-3:4, -3:4]) <= 3.2
rough_share = ndimage.convolve(rough.astype(np.float32), DISK.astype(np.float32), mode="nearest") / DISK.sum()
relief = ndimage.maximum_filter(hgt, size=9) - hgt          # how far the ground rises around the tile
over = hgt - ndimage.uniform_filter(hgt, size=5)              # standing above its surroundings (a spur / knoll)


def old_site(i):
    """castles.nut findSite replica: rings 3..7, dx outer loop from -rad, dy inner; engine y is up (row flipped)."""
    r0, c0 = town[i]
    for rad in range(3, 8):
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                if abs(dx) != rad and abs(dy) != rad:
                    continue
                r, c = r0 - dy, c0 + dx
                if 0 <= r < TH and 0 <= c < TW and pid[r, c] == i and can_build[r, c]:
                    return (r, c)
    return None


def analyse(i):
    p = plist[i]
    mask = pid == i
    if i not in town:
        return None
    t = town[i]
    ring = ndimage.binary_dilation(mask, iterations=1) & ~mask
    neigh = sorted(set(int(v) for v in pid[ring] if v >= 0 and v in town))
    allowed = mask.copy()
    for n in neigh:
        allowed |= pid == n
    area = allowed & walk
    dist, prev = dijkstra(t, area)
    border_d = ndimage.distance_transform_edt(mask)
    town_d = np.hypot(*np.mgrid[0:TH, 0:TW] - np.array(t)[:, None, None])
    routes = []
    for n in neigh:
        tn = town[n]
        if not np.isfinite(dist[tn]):
            continue
        path, cur = [], tn
        while cur != t:
            if pid[cur] == i:
                path.append(cur)
            cur = prev[cur]
        routes.append((plist[n], path))
    on_route = {rc for _n, path in routes for rc in path}
    cand = {}
    for nname, path in routes:
        for (r, c) in path:
            if town_d[r, c] < 6:
                continue
            pinch = rough_share[r, c]
            # candidates: tiles BESIDE the route that overlook it (never on it)
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    rr, cc = r + dr, c + dc
                    if not (0 <= rr < TH and 0 <= cc < TW) or pid[rr, cc] != i or not can_build[rr, cc]:
                        continue
                    if (rr, cc) in on_route or town_d[rr, cc] < 6 or border_d[rr, cc] < 2:
                        continue
                    s = (3.0 * pinch + 1.5 * min(relief[r, c] / 40.0, 1.0) + 0.6 * np.clip(over[rr, cc] / 10.0, -1, 1)
                         + 0.4 * min(town_d[rr, cc] / 20.0, 1.0) - 0.25 * np.hypot(dr, dc)
                         + (0.3 if hills[rr, cc] else 0.0))
                    if (rr, cc) not in cand or s > cand[(rr, cc)][0]:
                        cand[(rr, cc)] = (s, (rr, cc), nname, pinch, float(relief[r, c]))
    fallback = False
    if not cand:
        # no land route (island, or every neighbour across water): the highest buildable ground away from the town
        fallback = True
        for rr, cc in zip(*np.where(mask & can_build)):
            if town_d[rr, cc] < 4 or border_d[rr, cc] < 1:
                continue
            s = 0.8 * np.clip(over[rr, cc] / 10.0, -1, 1) + 0.4 * min(town_d[rr, cc] / 12.0, 1.0) + (0.3 if hills[rr, cc] else 0.0)
            cand[(rr, cc)] = (s, (rr, cc), "", 0.0, float(relief[rr, cc]))
    # passage check, best first: the castle must not split the walkable ground locally, nor cut any two towns of the
    # province and its neighbours apart, nor make any route much longer
    S8 = np.ones((3, 3), bool)
    lab0, _ = ndimage.label(area, S8)
    towns = [t] + [town[n] for n in neigh]
    best, check = None, None
    for s in sorted(cand.values(), key=lambda v: -v[0])[:40]:
        rc = s[1]
        if cuts_passage(*rc):
            continue
        a2 = area.copy(); a2[rc] = False
        lab1, _ = ndimage.label(a2, S8)
        split = any(lab0[x] == lab0[y] and lab0[x] and lab1[x] != lab1[y] for x in towns for y in towns if x < y)
        if split:
            continue
        d2, _p = dijkstra(t, a2)
        worst = 0.0
        for n in neigh:
            tn = town[n]
            if np.isfinite(dist[tn]) and dist[tn] > 0:
                worst = max(worst, float(d2[tn] / dist[tn] - 1))
        if worst > 0.05:
            continue
        best, check = s, round(worst * 100, 1)
        break
    old = old_site(i)
    out = dict(province=p, town=xy(t), old=xy(old) if old else None)
    if best:
        out.update(site=xy(best[1]), score=round(float(best[0]), 2), guards=best[2], pinch=round(float(best[3]), 2),
                   relief=round(best[4], 1), dist=round(float(town_d[best[1]]), 1), route_cost_up_pct=check,
                   fallback=fallback)
    out["_routes"] = routes
    out["_best"] = best
    return out


def xy(rc):
    return [int(rc[1]), int(TH - 1 - rc[0])]


def render(info, path):
    i = plist.index(info["province"])
    mask = pid == i
    rows, cols = np.where(mask)
    r0, r1 = max(rows.min() - 12, 0), min(rows.max() + 13, TH)
    c0, c1 = max(cols.min() - 12, 0), min(cols.max() + 13, TW)
    S = 8
    h = hgt[r0:r1, c0:c1]
    shade = np.clip((h - h.min()) / max(np.ptp(h), 1) * 160 + 70, 0, 255)
    img = np.stack([shade] * 3, -1)
    tint = lambda m, col, a: np.where(m[..., None], img * (1 - a) + np.array(col) * a, img)
    sl = (slice(r0, r1), slice(c0, c1))
    img = tint(sea[sl], (40, 80, 160), 0.8)
    img = tint(mtn_hi[sl] | mtn_lo[sl], (140, 90, 70), 0.45)
    img = tint(dense[sl] | sparse[sl], (30, 110, 40), 0.35)
    img = tint(impass[sl] & ~sea[sl], (30, 30, 30), 0.6)
    img = tint(river[sl], (60, 140, 255), 0.7)
    outside = ~mask[sl] & ~sea[sl]
    img = np.where(outside[..., None], img * 0.55, img)
    im = Image.fromarray(img.astype(np.uint8)).resize(((c1 - c0) * S, (r1 - r0) * S), Image.NEAREST)
    d = ImageDraw.Draw(im)
    edge = mask[sl] & ~ndimage.binary_erosion(mask[sl])
    for r, c in zip(*np.where(edge)):
        d.rectangle([c * S, r * S, c * S + S - 1, r * S + S - 1], outline=(255, 230, 0))
    for nname, rt in info["_routes"]:
        for r, c in rt:
            d.rectangle([(c - c0) * S + 2, (r - r0) * S + 2, (c - c0) * S + S - 3, (r - r0) * S + S - 3], fill=(255, 255, 255))
    dot = lambda rc, col, rad: d.ellipse([(rc[1] - c0) * S + S / 2 - rad, (rc[0] - r0) * S + S / 2 - rad,
                                          (rc[1] - c0) * S + S / 2 + rad, (rc[0] - r0) * S + S / 2 + rad], fill=col, outline=(0, 0, 0))
    i_t = town[i]
    dot(i_t, (0, 0, 0), 7)
    o = old_site(i)
    if o:
        dot(o, (230, 40, 40), 7)
    if info.get("_best"):
        dot(info["_best"][1], (40, 220, 60), 9)
    for n, _rt in info["_routes"]:
        tn = town[plist.index(n)]
        if r0 <= tn[0] < r1 and c0 <= tn[1] < c1:
            dot(tn, (90, 90, 90), 5)
            d.text(((tn[1] - c0) * S + 10, (tn[0] - r0) * S - 4), n.replace("_Province", ""), fill=(255, 255, 255))
    d.text((6, 6), f"{info['province']}  black=town  red=old castle  green=new site  white=routes", fill=(255, 255, 0))
    im.save(path)


def nation_provinces():
    """provinces of every realm region that has a regional nation (protectorate_data regionNation), plus every other
    region's capital province (nation ""): a legion headquarters can stand in any region (2026-12-14)"""
    p = open(os.path.join(MOD, "script", "ss63", "protectorate_data.nut"), encoding="utf-8").read()
    rn = dict(re.findall(r'\["([^"]+)"\]\s*=\s*"([a-z_]+)"', p[p.index("regionNation"):]))
    r = open(os.path.join(MOD, "script", "ss63", "realm_data.nut"), encoding="utf-8").read()
    out = []
    for m in re.finditer(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "([^"]+)", provinces = \[([^\]]*)\]', r):
        if m.group(1) in rn:
            out += [(q, m.group(2), rn[m.group(1)]) for q in re.findall(r'"([^"]+)"', m.group(4))]
        else:
            out.append((m.group(3), m.group(2), ""))
    return out


if ASK == ["--nations"]:
    meta = {q: (rname, nat) for q, rname, nat in nation_provinces()}
else:
    meta = {q: ("", "") for q in ASK}
targets = [plist.index(p) for p in meta if p in plist] if meta else list(town.keys())
res = {}
if ASK == ["--nations"] and PART is None:            # the provinces do not depend on each other: JOBS processes, every JOBS-th province each
    import subprocess
    kids = [subprocess.Popen([sys.executable, os.path.abspath(__file__), *sys.argv[1:], "--part", str(k)]) for k in range(JOBS)]
    assert not any([k.wait() for k in kids]), "a part failed"
    parts = [json.load(open(os.path.join(OUT, f"sites_part{k}.json"))) for k in range(JOBS)]; done = {p: v for q in parts for p, v in q.items()}
    [os.remove(os.path.join(OUT, f"sites_part{k}.json")) for k in range(JOBS)]
    res = {plist[i]: done[plist[i]] for i in targets if plist[i] in done}; targets = []
elif PART is not None:
    targets = targets[PART::JOBS]
for n, i in enumerate(targets):
    info = analyse(i)
    if not info:
        continue
    if meta:
        render(info, os.path.join(OUT, info["province"] + ".png"))
    res[info["province"]] = {k: v for k, v in info.items() if not k.startswith("_")}
    res[info["province"]]["region"], res[info["province"]]["nation"] = meta.get(info["province"], ("", ""))
    print(n + 1, len(targets), json.dumps(res[info["province"]]), flush=True)
if PART is not None:
    json.dump(res, open(os.path.join(OUT, f"sites_part{PART}.json"), "w")); sys.exit()
json.dump(res, open(os.path.join(OUT, "sites.json"), "w"), indent=1)

if meta:
    # one browsable page, grouped by realm region
    cards = []
    for p, v in sorted(res.items(), key=lambda kv: (kv[1]["region"], kv[0])):
        what = (f"guards the way to {v['guards'].replace('_Province', '')}, {v['dist']} tiles from the town, "
                f"pass {v['pinch']}, relief {v['relief']}") if v.get("site") else "NO SITE FOUND"
        cards.append(f'<figure><img src="{p}.png" loading="lazy"><figcaption><b>{p.replace("_Province", "")}</b> '
                     f'({v["region"]}, {v["nation"]}) - site {v.get("site")} - {what}</figcaption></figure>')
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
        "<!doctype html><meta charset=utf-8><title>Castle sites</title><style>body{background:#222;color:#ddd;"
        "font:14px sans-serif}figure{display:inline-block;vertical-align:top;margin:8px;max-width:640px}"
        "img{max-width:640px;image-rendering:pixelated}</style><h2>Castle sites - black town, red old castle, "
        "green new site, white routes</h2>" + "".join(cards))
