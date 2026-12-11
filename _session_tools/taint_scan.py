"""Read-only scan for the evil-taint design doc: who borders the evil factions at turn 0, forest shares, sizes.
Reads map_regions.tga, map_ground_types.tga, descr_regions.txt, descr_strat.txt. Writes nothing into the mod."""
import os, re, json, sys
import numpy as np
from PIL import Image

MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3"
BASE = os.path.join(MOD, "data", "world", "maps", "base")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
EVIL = {"undead", "hell", "forest"}

reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
TH, TW = reg.shape[:2]
gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
eq = lambda a, c: (a == np.array(c, dtype=a.dtype)).all(-1)
dense = eq(gro, (0, 64, 0))
sparse = eq(gro, (0, 128, 0))

col2prov = {}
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

key = reg[..., 0].astype(np.int64) * 65536 + reg[..., 1].astype(np.int64) * 256 + reg[..., 2]
plist = sorted(set(col2prov.values()))
pid = np.full((TH, TW), -1, np.int32)
for c, p in col2prov.items():
    pid[key == c[0] * 65536 + c[1] * 256 + c[2]] = plist.index(p)

owner, fac = {}, None
for l in open(STRAT, encoding="latin-1"):
    m = re.match(r"faction\s+(\w+),", l)
    if m:
        fac = m.group(1)
    m = re.match(r"\s+region\s+(\S+)", l)
    if m and fac:
        owner[m.group(1)] = fac

# 4-neighbour land adjacency between provinces
adj = {i: set() for i in range(len(plist))}
for a, b in ((pid[:, :-1], pid[:, 1:]), (pid[:-1, :], pid[1:, :])):
    m = (a >= 0) & (b >= 0) & (a != b)
    for x, y in set(zip(a[m].tolist(), b[m].tolist())):
        adj[x].add(y); adj[y].add(x)

counts = {}
for p in plist:
    o = owner.get(p, "?")
    counts[o] = counts.get(o, 0) + 1
print("provinces", len(plist), "owners:", sorted(counts.items(), key=lambda kv: -kv[1])[:12])
evil_n = sum(v for k, v in counts.items() if k in EVIL)
print("evil-held provinces at turn 0:", evil_n, {k: counts.get(k, 0) for k in EVIL})

def own(i):
    return owner.get(plist[i], "?")

front = [i for i in range(len(plist)) if own(i) not in EVIL and own(i) != "?" and any(own(j) in EVIL for j in adj[i])]
print("non-evil provinces bordering evil land:", len(front))
byf = {}
for i in front:
    byf[own(i)] = byf.get(own(i), 0) + 1
print("  by holder:", sorted(byf.items(), key=lambda kv: -kv[1])[:15])

cw = [i for i in range(len(plist)) if own(i) == "commonwealth"]
print("commonwealth provinces:", len(cw))
for i in cw:
    ev = sorted({own(j) for j in adj[i] if own(j) in EVIL})
    nb = sorted(plist[j] for j in adj[i] if own(j) in EVIL)
    print("  ", plist[i], "borders evil:", ev, nb[:6])

# forest tiles per province (dense + sparse), top forest-faction provinces
tot = np.bincount(pid[pid >= 0], minlength=len(plist))
den = np.bincount(pid[(pid >= 0) & dense], minlength=len(plist))
spa = np.bincount(pid[(pid >= 0) & sparse], minlength=len(plist))
fz = [(plist[i], own(i), int(den[i]), int(spa[i]), int(tot[i])) for i in range(len(plist))]
forest_owned = [f for f in fz if f[1] == "forest"]
print("forest-faction provinces with >=40 forest tiles:", sum(1 for f in forest_owned if f[2] + f[3] >= 40), "of", len(forest_owned))
big = sorted(fz, key=lambda f: -(f[2] + f[3]))[:10]
print("most forest tiles:", big)
print("median province tiles:", int(np.median(tot[tot > 0])), "max:", int(tot.max()))

# --- extra counts for tuning ---
dead_front = [i for i in range(len(plist)) if own(i) not in EVIL and own(i) != "?" and any(own(j) in ("undead", "hell") for j in adj[i])]
wild_front = [i for i in range(len(plist)) if own(i) not in EVIL and own(i) != "?" and any(own(j) == "forest" for j in adj[i])]
print("non-evil provinces bordering undead/hell:", len(dead_front), " bordering forest:", len(wild_front))
ff = [i for i in range(len(plist)) if own(i) == "forest" and any(own(j) not in EVIL and own(j) not in ("slave", "?") for j in adj[i])]
ffr = [i for i in range(len(plist)) if own(i) == "forest" and any(own(j) not in EVIL and own(j) != "?" for j in adj[i])]
print("forest-held provinces bordering a real (non-rebel) faction:", len(ff), " incl. rebels:", len(ffr))
# CW distance-2 ring: provinces within 2 steps of CW and their owners
cw_ring = set()
for i in cw:
    for j in adj[i]:
        cw_ring.add(j)
        for k in adj[j]:
            cw_ring.add(k)
cw_ring -= set(cw)
from collections import Counter
print("within 2 frontiers of the CW:", Counter(own(i) for i in cw_ring))
spa_share = [(plist[i], int(spa[i]), int(den[i])) for i in range(len(plist)) if own(i) == "forest"]
print("forest-held: median sparse(woodland) tiles", int(np.median([s for _, s, _ in spa_share])), " median dense", int(np.median([d for _, _, d in spa_share])))
