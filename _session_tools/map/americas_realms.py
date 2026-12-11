"""Realms for the denser Americas (2026-11-15): writes a new freeze file in which every realm made only of Americas
provinces is replaced by fresh clusters of 2-4 neighbouring Americas provinces (old + new), named after the nearest
geographic anchor (with Polish names, printed for gen_realms.POLISH).
usage: python americas_realms.py <old_freeze.nut> <new_freeze.nut>
Then: python _session_tools/gen_realms.py --freeze <new_freeze.nut> --apply
"""
import os, re, sys, json, math
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from worldlib import tga_read
MOD = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
OLD, NEW = sys.argv[1], sys.argv[2]

src = open(os.path.join(HERE, "americas_spec.py"), encoding="utf-8").read()
ns = {}
exec(src.split("POP = ")[0], ns)
key = lambda n: n.replace(" ", "_").replace("-", "_") + "_Province"
dense = json.load(open(os.path.join(HERE, "regions_americas_dense.json"), encoding="utf-8"))["new"]
GROUP = {}
for e in ns["NA"]:
    GROUP[key(e[0])] = "NA"
for e in ns["SA"] + ns["CARIB"]:
    GROUP[key(e[0])] = "SA"
for e in dense:
    GROUP[e["prov"]] = "NA" if e["part"] == "NA" else "SA"

# ---- province colours, tiles, centroids, adjacency
rt = open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1").read()
pcol = {}
for m in re.finditer(r"(?ms)^(\S+)\s*\n(.*?)(?=^\S|\Z)", rt):
    ls = [l.strip() for l in m.group(2).splitlines() if l.strip()]
    if ls and ls[0].startswith("legion"):
        ls = ls[1:]
    if len(ls) > 3 and re.fullmatch(r"\d+ \d+ \d+", ls[3]):
        pcol[m.group(1)] = tuple(map(int, ls[3].split()))
GROUP = {p: g for p, g in GROUP.items() if p in pcol}
reg = tga_read(os.path.join(BASE, "map_regions.tga"))[0]
k = (reg[..., 0].astype(np.int64) << 16) | (reg[..., 1].astype(np.int64) << 8) | reg[..., 2]
kid = {((c[0] << 16) | (c[1] << 8) | c[2]): p for p, c in pcol.items() if p in GROUP}
cent = {}
for p, c in pcol.items():
    if p in GROUP:
        ys, xs = np.where(k == ((c[0] << 16) | (c[1] << 8) | c[2]))
        cent[p] = (float(xs.mean()), float(ys.mean()))
adj = {p: set() for p in GROUP}
for a, b in ((k[:, 1:], k[:, :-1]), (k[1:, :], k[:-1, :])):
    d = a != b
    for u, v in set(zip(a[d].tolist(), b[d].tolist())):
        if u in kid and v in kid and GROUP[kid[u]] == GROUP[kid[v]]:
            adj[kid[u]].add(kid[v]); adj[kid[v]].add(kid[u])
for p in GROUP:   # islands: the nearest province of the group
    if not adj[p]:
        q = min((q for q in GROUP if q != p and GROUP[q] == GROUP[p]), key=lambda q: math.dist(cent[p], cent[q]))
        adj[p].add(q); adj[q].add(p)

# ---- clustering: lowest free degree first, grow to 3 by the nearest adjacent free province
clusters, of = [], {}
for g in ("NA", "SA"):
    pool = {p for p in GROUP if GROUP[p] == g}
    while pool:
        seed = min(sorted(pool), key=lambda p: (len(adj[p] & pool), -cent[p][1]))
        cl = [seed]; pool.discard(seed)
        while len(cl) < 3:
            cand = {n for c in cl for n in adj[c] if n in pool}
            if not cand:
                break
            cx = np.mean([cent[c][0] for c in cl]); cy = np.mean([cent[c][1] for c in cl])
            nxt = min(sorted(cand), key=lambda n: math.dist(cent[n], (cx, cy)))
            cl.append(nxt); pool.discard(nxt)
        clusters.append(cl)
        for c in cl:
            of[c] = len(clusters) - 1
for _ in range(10):   # singletons join the smallest neighbouring cluster
    for ci, cl in enumerate(clusters):
        if len(cl) == 1:
            p = cl[0]
            nb = sorted({of[n] for n in adj[p] if of[n] != ci}, key=lambda c: (len(clusters[c]), c))
            if nb and len(clusters[nb[0]]) < 5:
                clusters[nb[0]].append(p); of[p] = nb[0]; clusters[ci] = []
clusters = [c for c in clusters if c]
of = {p: i for i, c in enumerate(clusters) for p in c}

# ---- names: geographic anchors (lon, lat) projected; nearest unique anchor per cluster
NA_A = [
 ("New England", "Nowa Anglia", -71.5, 43.5), ("Acadia", "Akadia", -65.5, 46.0), ("Newfoundland", "Nowa Fundlandia", -56.0, 49.0),
 ("Vinland", "Winlandia", -57.5, 52.5), ("Labrador", "Labrador", -62.5, 55.0), ("Laurentia", "Laurentia", -71.5, 47.5),
 ("Upper Canada", "Górna Kanada", -79.0, 44.5), ("Algonquia", "Algonkia", -80.5, 48.5), ("James Bay", "Zatoka Jamesa", -80.0, 52.0),
 ("Hudson Bay", "Zatoka Hudsona", -92.0, 57.0), ("Iroquoia", "Irokezja", -76.0, 43.0), ("Mid-Atlantic", "Środkowy Atlantyk", -75.5, 40.0),
 ("Chesapeake", "Chesapeake", -77.0, 38.0), ("Appalachia", "Appalachy", -81.0, 37.5), ("Carolinas", "Karoliny", -79.5, 35.0),
 ("Coosa", "Coosa", -84.0, 33.0), ("Florida", "Floryda", -81.5, 28.0), ("Deep South", "Głębokie Południe", -87.5, 32.5),
 ("Tennessee", "Tennessee", -86.5, 35.8), ("Kentucky", "Kentucky", -85.0, 37.8), ("Ohio Country", "Kraj Ohio", -83.0, 40.0),
 ("Great Lakes", "Wielkie Jeziora", -85.5, 43.5), ("Illinois Country", "Kraj Illinois", -89.0, 40.5), ("Upper Mississippi", "Górna Missisipi", -92.0, 44.5),
 ("Mississippi", "Missisipi", -90.5, 33.0), ("Louisiana", "Luizjana", -91.5, 30.5), ("Ozarks", "Ozarki", -92.5, 36.0),
 ("Missouri", "Missouri", -94.0, 39.0), ("Prairie", "Preria", -95.5, 42.0), ("Great Plains", "Wielkie Równiny", -99.0, 39.0),
 ("Dakota", "Dakota", -98.0, 45.0), ("Northern Plains", "Równiny Północne", -103.0, 47.0), ("Assiniboia", "Asyniboja", -98.0, 51.0),
 ("Saskatchewan", "Saskatchewan", -106.0, 52.5), ("Alberta", "Alberta", -114.0, 52.0), ("Athabasca", "Athabaska", -113.0, 57.0),
 ("Great Slave", "Wielkie Niewolnicze", -116.0, 61.5), ("Yukon", "Jukon", -137.0, 62.0), ("Alaska", "Alaska", -150.0, 62.0),
 ("Beringia", "Beringia", -162.0, 61.0), ("New Caledonia", "Nowa Kaledonia", -123.0, 53.5), ("Cascadia", "Kaskadia", -122.0, 47.0),
 ("Oregon", "Oregon", -120.5, 43.5), ("Snake River", "Rzeka Snake", -115.0, 43.5), ("Montana", "Montana", -110.0, 46.5),
 ("Rockies", "Góry Skaliste", -107.0, 42.5), ("Colorado", "Kolorado", -105.0, 39.0), ("Great Basin", "Wielka Kotlina", -116.5, 39.5),
 ("Deseret", "Deseret", -111.5, 39.0), ("California", "Kalifornia", -120.5, 37.5), ("Alta California", "Alta Kalifornia", -117.0, 34.0),
 ("Oasisamerica", "Oazoameryka", -111.0, 33.5), ("New Mexico", "Nowy Meksyk", -106.0, 34.5), ("Tejas", "Tejas", -97.0, 30.5),
 ("Llano Estacado", "Llano Estacado", -102.0, 33.0), ("Indian Territory", "Terytorium Indiańskie", -97.0, 35.5), ("Gulf Coast", "Wybrzeże Zatoki", -94.5, 30.0),
 ("Sonora", "Sonora", -110.5, 29.5), ("Chihuahua", "Chihuahua", -106.0, 28.5), ("Nueva Vizcaya", "Nowa Biskaja", -104.5, 25.0),
 ("Nuevo Leon", "Nowy León", -100.0, 25.5), ("Sinaloa", "Sinaloa", -107.5, 24.5), ("Baja California", "Kalifornia Dolna", -113.0, 28.0),
 ("Nueva Galicia", "Nowa Galicja", -103.0, 21.0), ("Bajio", "Bajío", -101.0, 21.0), ("Anahuac", "Anahuak", -99.0, 19.5),
 ("Huasteca", "Huasteka", -98.5, 22.0), ("Totonacapan", "Totonakapan", -96.5, 18.5),
]
SA_A = [
 ("Tierra Firme", "Tierra Firme", -75.0, 10.0), ("Magdalena", "Magdalena", -74.0, 8.0), ("New Granada", "Nowa Granada", -73.5, 6.0),
 ("Muisca", "Muisca", -74.0, 4.5), ("Antioquia", "Antiokia", -75.8, 6.5), ("Cauca", "Cauca", -76.5, 2.5),
 ("Quito", "Quito", -78.5, -0.5), ("Guayas", "Guayas", -80.0, -2.5), ("Chimor", "Chimor", -79.0, -7.0),
 ("Maranon", "Marañón", -77.0, -5.5), ("Ucayali", "Ukajali", -74.5, -8.5), ("Loreto", "Loreto", -73.5, -4.0),
 ("Putumayo", "Putumayo", -75.0, 0.0), ("Venezuela", "Wenezuela", -67.0, 10.0), ("Maracaibo", "Maracaibo", -71.5, 10.0),
 ("Lara", "Lara", -69.5, 9.0), ("Llanos", "Llanos", -68.0, 7.0), ("Orinoco", "Orinoko", -64.0, 7.5),
 ("Paria", "Paria", -63.0, 10.0), ("Guiana", "Gujana", -58.5, 5.5), ("Suriname", "Surinam", -55.5, 4.5),
 ("Cayenne", "Kajenna", -52.5, 3.5), ("Roraima", "Roraima", -61.0, 3.0), ("Rio Negro", "Rio Negro", -66.0, 0.0),
 ("Vaupes", "Vaupés", -70.5, 1.5), ("Amazonas", "Amazonia", -61.0, -4.0), ("Solimoes", "Solimões", -67.0, -4.0),
 ("Acre", "Akre", -69.5, -8.5), ("Rondonia", "Rondônia", -63.0, -9.5), ("Tapajos", "Tapajós", -56.0, -5.0),
 ("Xingu", "Xingu", -52.5, -5.5), ("Para", "Pará", -49.0, -2.0), ("Tocantins", "Tocantins", -48.5, -7.5),
 ("Maranhao", "Maranhão", -45.0, -4.0), ("Piaui", "Piauí", -42.5, -6.5), ("Ceara", "Ceará", -39.5, -4.5),
 ("Pernambuco", "Pernambuco", -36.0, -8.0), ("Sertao", "Sertão", -40.0, -9.0), ("Amapa", "Amapá", -51.5, 1.0),
 ("Matto Grosso", "Mato Grosso", -56.0, -9.5), ("Tallan", "Tallán", -80.5, -4.8), ("Lambayeque", "Lambayeque", -79.7, -6.3),
 ("Potiguara", "Potiguara", -36.5, -5.5), ("Lower Amazon", "Dolna Amazonka", -55.0, -2.0), ("Paraiba", "Paraíba", -35.8, -7.0),
]
# the Caribbean sits in the meadow band: anchors on its own settlements
sett_xy = {}
for y, x in zip(*np.where((reg == 0).all(-1))):
    nb = [int(v) for v in k[y - 1:y + 2, x - 1:x + 2].ravel() if v in kid]
    if nb:
        sett_xy[kid[max(set(nb), key=nb.count)]] = (float(x), float(y))
CAR = [("Cuba", "Kuba", "Cubanacan_Province"), ("Hispaniola", "Hispaniola", "Xaragua_Province"), ("Antilles", "Antyle", "Higuey_Province"),
       ("Cibao", "Cibao", "Maguana_Province"), ("Jamaica", "Jamajka", "Kingston_Province"), ("Borinquen", "Borinquen", "San_Juan_Province"),
       ("Occidente", "Kuba Zachodnia", "Havana_Province"), ("Oriente", "Oriente", "Santiago_de_Cuba_Province"), ("Bahamas", "Bahamy", "Nassau_Province")]
anchors = [(n, pl, tuple(ns["na"](lo, la)), "NA") for n, pl, lo, la in NA_A] + [(n, pl, tuple(ns["sa"](lo, la)), "SA") for n, pl, lo, la in SA_A]
anchors += [(n, pl, sett_xy[p], "SA") for n, pl, p in CAR if p in sett_xy]
# names already used by realms elsewhere (not Americas)
old_src = open(OLD, encoding="utf-8").read()
rows = re.findall(r'(\s*\{ id = "[^"]*", name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\] \})', old_src)
keep_rows, dropped = [], []
for full, nm, provs in rows:
    mem = re.findall(r'"([^"]+)"', provs)
    (dropped if mem and all(p in GROUP for p in mem) else keep_rows).append((full, nm, mem))
taken = {nm for _, nm, _ in keep_rows}
anchors = [a for a in anchors if a[0] not in taken]
ccent = [(np.mean([cent[p][0] for p in c]), np.mean([cent[p][1] for p in c])) for c in clusters]
pairs = sorted((math.dist(ccent[i], a[2]), i, j) for i, c in enumerate(clusters) for j, a in enumerate(anchors) if a[3] == GROUP[c[0]])
name, used = {}, set()
for d, i, j in pairs:
    if i in name or j in used or d > 70:
        continue
    name[i] = j; used.add(j)
disp = dict(re.findall(r"\{(\w+_Province)\}([^\r\n]+)", open(os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), encoding="utf-16").read()))
out_names, polish = [], {}
lv = {}
strat = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
L = ["village", "town", "large_town", "city", "large_city", "huge_city"]
for m in re.finditer(r"(?ms)^settlement[^\n]*\n\{\s*level\s+(\w+)\s*region\s+(\w+)", strat):
    lv[m.group(2)] = L.index(m.group(1))
new_rows = []
for i, c in enumerate(clusters):
    c.sort(key=lambda p: -lv.get(p, 0))
    if i in name:
        n, pl = anchors[name[i]][0], anchors[name[i]][1]
        polish[n] = pl
    else:
        n = disp.get(c[0], c[0][:-9])
        if n in {a[0] for a in anchors} | taken:
            n = c[0][:-9].replace("_", " ") + " Lands"
        print("  (no anchor) realm named after its capital province:", n)
    new_rows.append(f'    {{ id = "x", name = "{n}", capital = "x", provinces = [{", ".join(chr(34) + p + chr(34) for p in c)}] }}')
assert len({r.split('name = "')[1].split('"')[0] for r in new_rows}) == len(new_rows), "duplicate realm names"
# write: the old file with the Americas rows removed, the new rows appended before the closing of the list
txt = old_src
for full, nm, mem in dropped:
    txt = txt.replace(full, "", 1)
last = keep_rows[-1][0]
i = txt.index(last) + len(last)
txt = txt[:i] + "\n" + "\n".join(new_rows) + txt[i:]
open(NEW, "w", encoding="utf-8", newline="\n").write(txt)
from collections import Counter
print(f"dropped {len(dropped)} Americas realms ({', '.join(nm for _, nm, _ in dropped)})")
print(f"new: {len(clusters)} realms, sizes {dict(Counter(len(c) for c in clusters))}")
json.dump(polish, open(os.path.join(HERE, "americas_realm_polish.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("polish names ->", os.path.join(HERE, "americas_realm_polish.json"))
