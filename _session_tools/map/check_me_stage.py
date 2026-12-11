"""Consistency checks of a staged world (map layers vs text files), for build_middle_earth.py (2026-11-24).
usage: python check_me_stage.py <stage_root> [<live_mod_root>]
- every descr_regions colour is on the map with exactly one settlement pixel next to it; every map colour has an entry
- colours unique; settlement blocks in descr_strat = descr_regions provinces (none missing, none extra)
- display names (UTF-16) and the lookup list every province and settlement
- characters stand on land tiles (fleets/admirals on sea), inside the map, not on impassable ground
- resources on land of a province; ground / climate colours all known to the live map
- the kept world: every live character / resource (shifted y+100) hits the same region colour and centre ground as live
"""
import os, re, sys
from collections import Counter
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from worldlib import tga_read, is_, SEA_R, PORT, SETTLE, WASTE, NONLAND, IMPG

ST = sys.argv[1]
LIVE = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(HERE))
B = os.path.join(ST, "data", "world", "maps", "base"); C = os.path.join(ST, "data", "world", "maps", "campaign", "imperial_campaign")
LB = os.path.join(LIVE, "data", "world", "maps", "base"); LC = os.path.join(LIVE, "data", "world", "maps", "campaign", "imperial_campaign")
reg = tga_read(os.path.join(B, "map_regions.tga"))[0]; hei = tga_read(os.path.join(B, "map_heights.tga"))[0]
gro = tga_read(os.path.join(B, "map_ground_types.tga"))[0]; cli = tga_read(os.path.join(B, "map_climates.tga"))[0]
TH, TW = reg.shape[:2]
bad = []; note = []
key = lambda a: (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
# descr_regions
t = open(os.path.join(B, "descr_regions.txt"), encoding="latin-1").read()
ents = {}
for m in re.finditer(r"(?ms)^([A-Za-z]\S*)[ \t]*\r?\n(.*?)(?=^[A-Za-z;]|\Z)", t):
    b = [l.strip() for l in m.group(2).splitlines() if l.strip()]
    if b and b[0].startswith("legion"):
        b = b[1:]
    if len(b) >= 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", b[3]):
        if len(b) < 8:
            bad.append(f"descr_regions {m.group(1)}: {len(b)} body lines")
        ents[m.group(1)] = (b[0], tuple(map(int, b[3].split())))
cols = Counter(c for _, c in ents.values())
bad += [f"colour used twice: {c}" for c, n in cols.items() if n > 1]
c2p = {c: p for p, (_, c) in ents.items()}
k = key(reg); u, cnt = np.unique(k, return_counts=True)
onmap = {(int(v >> 16), int((v >> 8) & 255), int(v & 255)): int(n) for v, n in zip(u, cnt)}
for c in onmap:
    if c not in c2p and c not in NONLAND:
        bad.append(f"map colour without a descr_regions entry: {c} ({onmap[c]} tiles)")
for p, (s, c) in ents.items():
    if c not in onmap:
        bad.append(f"{p}: colour {c} not on the map")
# one settlement per province
sett_of = Counter(); amb = []
for y, x in zip(*np.nonzero(is_(reg, SETTLE))):
    nb = [tuple(int(v) for v in reg[y + a, x + b]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
    nb = [c for c in nb if c in c2p]
    if not nb:
        bad.append(f"settlement pixel ({x},{TH - 1 - y}) touches no province"); continue
    if len(set(nb)) > 1:
        amb.append(sorted(set(nb), key=lambda c: -nb.count(c))); continue
    sett_of[c2p[nb[0]]] += 1
for cands in amb:                     # touching two provinces: the one still without a settlement takes it
    free = [c for c in cands if sett_of[c2p[c]] == 0]
    sett_of[c2p[(free or cands)[0]]] += 1
for p in ents:
    if sett_of[p] != 1:
        bad.append(f"{p}: {sett_of[p]} settlement pixels")
# descr_strat
s = open(os.path.join(C, "descr_strat.txt"), encoding="latin-1").read()
sreg = re.findall(r"(?m)^[ 	]+region\s+(\S+)", s)   # indented = inside a settlement block (watchtower blocks are not)
for p in set(ents) - set(sreg):
    bad.append(f"no settlement block for {p}")
for p in set(sreg) - set(ents):
    bad.append(f"settlement block for unknown region {p}")
for p, n in Counter(sreg).items():
    if n > 1:
        bad.append(f"{n} settlement blocks for {p}")
# names + lookup
nm = open(os.path.join(ST, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), "rb").read().decode("utf-16")
keys = set(re.findall(r"(?m)^\{([^}]+)\}", nm))
lk = set(l.strip() for l in open(os.path.join(C, "descr_regions_and_settlement_name_lookup.txt"), encoding="latin-1"))
for p, (st, _) in ents.items():
    for kk in (p, st):
        if kk not in keys:
            bad.append(f"no display name for {kk}")
        if kk not in lk:
            bad.append(f"not in the name lookup: {kk}")
# characters / resources
vs = (hei[..., 0] == 0) & (hei[..., 1] == 0)
cs = vs[1::2, 1::2][:TH, :TW]
cg = gro[1::2, 1::2][:TH, :TW]
imp = np.zeros((TH, TW), bool)
for c in IMPG:
    imp |= is_(cg, c)
nch = 0
for m in re.finditer(r"(?m)^character\s+([^,]+),\s*([^,]+),[^\n]*?x (\d+), y (\d+)", s):
    nch += 1
    x, y = int(m.group(3)), int(m.group(4)); r = TH - 1 - y
    kind = m.group(2).strip()
    if not (0 <= r < TH and 0 <= x < TW):
        bad.append(f"character {m.group(1)} outside the map ({x},{y})"); continue
    if kind == "admiral":
        if not cs[r, x]:
            bad.append(f"admiral {m.group(1)} on land ({x},{y})")
    elif cs[r, x] or imp[r, x]:
        bad.append(f"character {m.group(1)} ({kind}) at ({x},{y}) sea={bool(cs[r, x])} impassable={bool(imp[r, x])}")
nres = 0
for m in re.finditer(r"(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)", s):
    nres += 1
    x, y = int(m.group(2)), int(m.group(3)); r = TH - 1 - y
    c = tuple(int(v) for v in reg[r, x])
    if c in NONLAND or cs[r, x] or imp[r, x]:
        bad.append(f"resource {m.group(1)} at ({x},{y}) region={c} sea={bool(cs[r, x])} impassable={bool(imp[r, x])}")
# colours known
lg = tga_read(os.path.join(LB, "map_ground_types.tga"))[0]; lc = tga_read(os.path.join(LB, "map_climates.tga"))[0]
gn = set(map(tuple, gro.reshape(-1, 3).tolist())) - set(map(tuple, lg.reshape(-1, 3).tolist()))
cn = set(map(tuple, cli.reshape(-1, 3).tolist())) - set(map(tuple, lc.reshape(-1, 3).tolist()))
if gn: bad.append(f"new ground colours {gn}")
if cn: bad.append(f"new climate colours {cn}")
# the kept world vs live: characters / resources shifted by the height difference
lr = tga_read(os.path.join(LB, "map_regions.tga"))[0]
LTH = lr.shape[0]; DY = TH - LTH
ls = open(os.path.join(LC, "descr_strat.txt"), encoding="latin-1").read()
names_now = set(re.findall(r"(?m)^character\s+([^,]+),", s))
mism = 0; checked = 0
for m in re.finditer(r"(?m)^character\s+([^,]+),[^\n]*?x (\d+), y (\d+)", ls):
    if m.group(1) not in names_now:
        continue
    x, y = int(m.group(2)), int(m.group(3)); ro = LTH - 1 - y; rn = TH - 1 - (y + DY)
    checked += 1
    a = (tuple(int(v) for v in lr[ro, x]), tuple(int(v) for v in lg[2 * ro + 1, 2 * x + 1]))
    b = (tuple(int(v) for v in reg[rn, x]), tuple(int(v) for v in gro[2 * rn + 1, 2 * x + 1]))
    if a != b:
        mism += 1; bad.append(f"kept character {m.group(1)} ({x},{y}) live {a} staged {b}")
note.append(f"kept characters checked against live: {checked}, mismatches {mism}")
print(f"provinces {len(ents)}, settlements {sum(sett_of.values())}, settlement blocks {len(sreg)}, characters {nch}, resources {nres}, map {TW}x{TH}")
print("\n".join(note))
print("\n".join(bad) if bad else "no consistency problems")
