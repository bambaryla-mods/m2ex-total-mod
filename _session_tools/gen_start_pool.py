"""Start randomizer pool (2026-12-03; docs/superpowers/specs/2026-12-03-start-randomizer-design.md).
A realm region (realm_data.nut `regions`) is a candidate start for the Commonwealth when:
  1. it has >= 2 provinces; 2. all are held by slave / forest / undead at turn 0;
  3. no settlement of a real faction (Commonwealth excluded: Thorn/Gdansk go to the rebels) within CUT tiles;
  4. no arrival home (arrivals_data.nut) within CUT tiles; 5. it is >= CUT tiles from Thorn;
  6. it has 2 towns with no faction leader or heir inside (those are the home towns, the bigger one the capital).
Distances are between settlement tiles read from map_regions.tga. Parts of the world come from the hand-checked PARTS
table (the map is not real geography); a candidate missing from it stops the run.
Writes script/ss63/start_pool_data.nut. usage: python gen_start_pool.py [--apply]   (re-run after map / owner changes)
"""
import collections, json, math, os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refill_plan  # noqa: E402  (owners(), arrival_homes())

MOD = os.path.dirname(HERE)
BASE = os.path.join(MOD, "data", "world", "maps", "base")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
SS = os.path.join(MOD, "script", "ss63")
OUT = os.path.join(SS, "start_pool_data.nut")
CUT = 30
from horde_split.common import BEASTS as _HS_BEASTS, DEAD as _HS_DEAD  # noqa: E402  (horde split 2026-12-11)
# the twelve evil factions (horde split 2026-12-11) hold land the Commonwealth may start on, like the old two
LAND = {"slave": "rebel", **{f: "beastmen" for f in _HS_BEASTS}, **{f: "undead" for f in _HS_DEAD}}
EMPTY = set(LAND)
TILES = 8          # free tiles listed per home town
RADIUS = 4         # within this many tiles (Chebyshev) of the town
LEVELS = ["village", "town", "large_town", "city", "large_city", "huge_city"]

PARTS = {          # realm region name -> part of the world (hand-checked, 2026-12-03)
    "Europe": {"Ireland", "Munster", "Scotland", "Argyll", "Aragon", "Valencia", "Burgundy", "Occitania", "Milano",
               "Sardinia", "Franconia", "Bavaria", "Bohemia", "Austria", "Denmark", "Dalmatia", "Bosnia", "Hungary",
               "Peloponnese", "Bulgaria", "Transylvania", "Moldova", "Ruthenia", "Belarus", "Lithuania", "Pomorie",
               "Perm", "Astrakhan", "Kazakh Steppe", "Sicily",
               "Halogaland", "Norrland", "Lapland", "Bjarmia", "Komi", "Hy-Brasil", "Greater Poland",  # towns-2026-12-18
               "Belomorie",  # split-3-2026-12-24
              
               # left by the moved factions (2026-12-18)
               "Dumnonia", "Emilia-Romagna", "Finland", "Lazio", "Liguria", "Lower Saxony", "Muscovy", "New Castile",
               "Northumbria", "Novgorod", "Pomerania", "Skane", "Southern Italy", "Sweden", "Tatarstan", "Tuscany",
               "Ukraine", "Uplands", "Vyatka", "Wessex", "Wild Fields", "Ciscaucasia", "Crimea"},          # the two steppe realms ride with Europe (spec)
    "Numerica": {
               "Inupiat Land", "Yupik Land", "Tanana", "Klondike", "Mackenzie", "Kitikmeot", "Netsilik", "Keewatin", "Missinipi", "Nunavik",  # split-na-2026-12-24
              "Alaska", "Great Slave", "Yukon", "Cascadia", "Alberta", "Assiniboia", "Hudson Bay", "James Bay",
                 "Labrador", "Dakota", "Upper Mississippi", "Great Lakes", "Ohio Country", "Kentucky", "Appalachia",
                 "Coosa", "Great Plains", "Northern Plains", "Sonora", "Chihuahua", "Llano Estacado", "Tejas", "Gulf Coast", "Florida",
                 "Bahia Sertao", "Acadia", "Carolinas", "Deep South", "Illinois Country", "Iroquoia", "Laurentia",
                 "Mississippi", "Missouri", "New England", "Ozarks", "Upper Canada"},
    "Central & South America": {  # world-2026-12-17
        "Anahuac", "Jalisco", "Nuevo Leon", "Yucatan", "Peten", "Honduras", "Nicaragua",
        "Darien", "Tairona", "Muisca", "Coquivacoa", "Paria", "Quitu", "Orinoco",
        "Guiana", "Rio Negro", "Caqueta", "Maynas", "Ucayali", "Solimoes", "Madeira",
        "Tapajos", "Xingu", "Grao-Para", "Maranhao", "Mato Grosso", "Moxos", "Chimor",
        "Chinchaysuyu", "Cuzco", "Collasuyu", "Chiquitania", "Atacama", "Tucuman", "Bahia",
        "Minas", "Guanabara", "Pernambuco", "Goias", "Guayra", "Rio Grande", "Paraguay",
        "Gran Chaco", "Rio de la Plata", "Banda Oriental", "Cuyo", "Chile", "Araucania", "Pampas",
        "Patagonia", "Tierra del Fuego",
    },
    "Africa & the Middle East": {
               "Najd",  # split-3-2026-12-24
              
               "Tafilalt", "Mzab", "Djerid", "Fezzan", "Libyan Desert", "Thebaid", "Nubia",  # split-2026-12-24
              "Morocco", "Maghreb", "Ifriqiya", "Tripolitania", "Egypt", "Hejaz", "Lycaonia", "Cappadocia", "Jazira",
                                 "Mesopotamia", "Azarbaijan", "Al-Hasa", "Media", "Fars", "Khorasan", "Sistan",
                                 "Paphlagonia"},
    "India": {"Sindh", "Saurashtra", "Punjab", "Kashmir", "Rajputana", "Malwa", "Hindustan", "Deccan", "Telingana",
              "Videha", "Gorkha", "Kalinga", "Jharkhand", "Sikkim", "Bengal"},
    "Middle-earth": {"Andrast", "Khazad-dum", "Umbar", "Near Harad", "Dale & Erebor", "Rhovanion", "Dorwinion", "Rhun",
                     "Arthedain", "Cariri", "Chapada", "Espirito Santo", "Far Harad", "Harondor", "Jequitinhonha", "Khand",
                     "Lindon", "Minas Gerais", "Rio Doce", "Sao Francisco", "Ered Luin", "The Shire"},
    # far-east Siberia (2026-12-04): its own part, LAST so the older parts keep their 1-based start_index
    "Siberia & Central Asia": {
               "Nenets Land", "Yugorsky", "Taz", "Pur", "Taymyr", "Putorana", "Iset", "Torgai", "Sary-Arka", "Betpak-Dala", "Kulunda", "Ustyurt", "Kyzylkum",  # split-2026-12-24
              "Yugra", "Yamal",  # towns-2026-12-18
                               "Mangazeya", "Narym", "Yenisei", "Chulym", "Kuznetsk", "Altai", "Upper Irtysh",
                               "Dzungaria", "Uyghuria", "Tarim Basin", "Baraba", "Ferghana", "Irtysh", "Khorezm", "Kipchak Steppe",
                               "Semirechye", "Sogdiana", "Tokharistan", "Transoxiana", "Turkestan", "Zabulistan"},
}

owners = refill_plan.owners
arrival_homes = refill_plan.arrival_homes

# ------------------------------------------------------------------ map
_reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
TH, TW = _reg.shape[:2]
_gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))[1::2, 1::2][:TH, :TW]
_feat = np.array(Image.open(os.path.join(BASE, "map_features.tga")).convert("RGB"))
_eq = lambda a, c: (a == np.array(c, dtype=a.dtype)).all(-1)
_SEA = _eq(_gro, (64, 0, 0)) | _eq(_gro, (196, 0, 0)) | _eq(_gro, (128, 0, 0)) | _eq(_reg, (41, 140, 233))
_BLOCKED = (_SEA | _eq(_gro, (64, 64, 64)) | _eq(_reg, (0, 0, 0)) | _eq(_reg, (255, 255, 255)) | _eq(_reg, (1, 1, 1))
            | ((_eq(_feat, (0, 0, 255)) | _eq(_feat, (255, 255, 255))) & ~_eq(_feat, (0, 255, 255))) | _eq(_feat, (255, 255, 0)))
for _l in open(STRAT, encoding="latin-1"):
    _m = re.match(r"\s*(?:watchtower|fort)\s+(\d+)[\s,]+(\d+)", _l)
    if _m and int(_m.group(1)) < TW and int(_m.group(2)) < TH:
        _BLOCKED[TH - 1 - int(_m.group(2)), int(_m.group(1))] = True


def _regions_file():
    """province -> (settlement, (r, g, b)) from descr_regions.txt."""
    lines = [l.rstrip("\r\n") for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1")]
    out = {}
    for i, l in enumerate(lines):
        if l and not l[0].isspace() and not l.startswith(";") and i + 1 < len(lines) and lines[i + 1].strip().startswith("legion:"):
            body = [x.strip() for x in lines[i + 1:i + 8]]
            col = next(x for x in body[3:] if re.fullmatch(r"\d+ \d+ \d+", x))
            out[l.strip()] = (body[1], tuple(int(c) for c in col.split()))
    return out


_RF = _regions_file()
PROV2SETT = {p: v[0] for p, v in _RF.items()}
_COL2PROV = {v[1]: p for p, v in _RF.items()}


def settlement_tiles():
    """settlement -> (x, y) engine coords (y up), from the black settlement pixels of map_regions.tga."""
    out = {}
    for r, c in zip(*np.nonzero(_eq(_reg, (0, 0, 0)))):
        near = collections.Counter(tuple(int(v) for v in _reg[rr, cc]) for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2)
                                   if 0 <= rr < TH and 0 <= cc < TW and tuple(int(v) for v in _reg[rr, cc]) in _COL2PROV)
        if near:
            out[PROV2SETT[_COL2PROV[near.most_common(1)[0][0]]]] = (int(c), int(TH - 1 - r))
    return out


def tile_ok(x, y, prov):
    """A land tile of `prov` an army can stand on (no sea, impassable, river, cliff, settlement, port, tower, fort)."""
    if not (0 <= x < TW and 0 <= y < TH):
        return False
    r = TH - 1 - y
    return tuple(int(v) for v in _reg[r, x]) == _RF[prov][1] and not _BLOCKED[r, x]


def free_tiles(x, y, prov):
    cand = [(x + dx, y + dy) for dx in range(-RADIUS, RADIUS + 1) for dy in range(-RADIUS, RADIUS + 1) if (dx, dy) != (0, 0)]
    cand.sort(key=lambda t: (math.hypot(t[0] - x, t[1] - y), t))
    return [list(t) for t in cand if tile_ok(t[0], t[1], prov)][:TILES]


def populations():
    """settlement -> population, and level rank, from descr_strat settlement blocks."""
    t = open(STRAT, encoding="latin-1").read()
    pop = {}
    for m in re.finditer(r"(?ms)^settlement\b.*?^\{(.*?)^\}", t):
        b = m.group(1)
        reg = re.search(r"(?m)^\s*region\s+(\S+)", b)
        p = re.search(r"(?m)^\s*population\s+(\d+)", b)
        lv = re.search(r"(?m)^\s*level\s+(\S+)", b)
        if reg:
            s = PROV2SETT.get(reg.group(1), reg.group(1))
            pop[s] = (int(p.group(1)) if p else 0, LEVELS.index(lv.group(1)) if lv and lv.group(1) in LEVELS else 0)
    return _Pop(pop)


class _Pop(dict):
    """settlement -> population; .rank(s) -> (population, level index) for the 'biggest' order."""
    def __init__(self, raw):
        super().__init__({s: v[0] for s, v in raw.items()})
        self._raw = raw

    def rank(self, s):
        return self._raw.get(s, (0, 0))


def realm_regions():
    t = open(os.path.join(SS, "realm_data.nut"), encoding="utf-8").read()
    return [{"id": i, "name": n, "provinces": re.findall(r'"([^"]+)"', ps)}
            for i, n, ps in re.findall(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "[^"]+", provinces = \[([^\]]+)\] \}', t)]


def part_of(name):
    return next((p for p, names in PARTS.items() if name in names), None)


def slave_garrison():
    t = open(os.path.join(SS, "castle_data.nut"), encoding="utf-8").read()
    m = re.search(r'(?m)^\s*"?slave"?\s*[:=]\s*\[([^\]]*)\]', t)
    return re.findall(r'"([^"]+)"', m.group(1))[:2]


def royal_tiles():
    """(x, y) of every descr_strat faction leader and heir. One standing on a town's tile is inside it; start_move
    clears any other lord with his garrison (2026-12-04) but never kills a leader or heir, so such a town is never a
    home town."""
    t = open(STRAT, encoding="utf-8", errors="replace").read()
    return {(int(x), int(y)) for line, x, y in re.findall(r"(?m)^(character\s[^\n]*?)x\s+(\d+),\s*y\s+(\d+)", t)
            if re.search(r",\s*(leader|heir)\s*,", line)}


def candidates():
    own, xy, homes = owners(), settlement_tiles(), arrival_homes()
    busy = [xy[s] for s, o in own.items() if o not in EMPTY and o != "commonwealth" and s in xy]
    busy += [xy[h] for h in homes if h in xy]
    thorn = xy["Thorn"]
    d = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
    out = []
    for r in realm_regions():
        ss = [PROV2SETT.get(p) for p in r["provinces"]]
        if len(ss) < 2 or any(own.get(s) not in EMPTY for s in ss):
            continue
        pts = [xy[s] for s in ss]
        if min(d(p, b) for p in pts for b in busy) < CUT or min(d(p, thorn) for p in pts) < CUT:
            continue
        out.append(r)
    return out


def build():
    own, xy, pop, occ = owners(), settlement_tiles(), populations(), royal_tiles()
    regions, missing = [], []
    for r in candidates():
        part = part_of(r["name"])
        if part is None:
            missing.append(r["name"])
            continue
        # the two biggest towns with no faction leader or heir inside; a region without two such towns is not a start
        free = [p for p in r["provinces"] if tuple(xy[PROV2SETT[p]]) not in occ]
        if len(free) < 2:
            continue
        provs = sorted(free, key=lambda p: pop.rank(PROV2SETT[p]), reverse=True)[:2]
        home = [{"prov": p, "settlement": PROV2SETT[p], "x": xy[PROV2SETT[p]][0], "y": xy[PROV2SETT[p]][1],
                 "tiles": free_tiles(*xy[PROV2SETT[p]], p)} for p in provs]
        holders = collections.Counter(own[PROV2SETT[p]] for p in r["provinces"])
        regions.append({"id": r["id"], "name": r["name"], "part": part, "land": LAND[holders.most_common(1)[0][0]],
                        "capital": home[0]["settlement"], "home": home, "provinces": r["provinces"]})
    if missing:
        raise ValueError(f"candidates with no part in PARTS: {sorted(missing)}")
    regions.sort(key=lambda r: (list(PARTS).index(r["part"]), r["name"]))
    parts = [p for p in PARTS if any(r["part"] == p for r in regions)]
    return {"parts": parts, "regions": regions, "thorn": {"rebels": slave_garrison()}}


def q(s):
    return json.dumps(s, ensure_ascii=False)


def nut(pool):
    L = ["// GENERATED by _session_tools/gen_start_pool.py - do not edit. Start randomizer pool (2026-12-03):",
         "// candidate realm regions for the Commonwealth's start; home[0] = capital; tiles = free land tiles near each town.",
         "return {", f"  parts = [{', '.join(q(p) for p in pool['parts'])}]", "  regions = ["]
    for r in pool["regions"]:
        homes = ", ".join("{ prov = %s, settlement = %s, x = %d, y = %d, tiles = [%s] }" % (
            q(h["prov"]), q(h["settlement"]), h["x"], h["y"], ", ".join(f"[{a}, {b}]" for a, b in h["tiles"])) for h in r["home"])
        L.append("    { id = %s, name = %s, part = %s, land = %s, capital = %s, provinces = [%s], home = [%s] }" % (
            q(r["id"]), q(r["name"]), q(r["part"]), q(r["land"]), q(r["capital"]),
            ", ".join(q(p) for p in r["provinces"]), homes))
    L += ["  ]", "  thorn = { rebels = [%s] }" % ", ".join(q(u) for u in pool["thorn"]["rebels"]), "}", ""]
    return "\n".join(L)


if __name__ == "__main__":
    if "--list" in sys.argv:
        for r in candidates():
            print(r["name"], "|", part_of(r["name"]))
        sys.exit()
    pool = build()
    c = collections.Counter((r["part"], r["land"]) for r in pool["regions"])
    print(len(pool["regions"]), "regions;", dict(collections.Counter(r["part"] for r in pool["regions"])))
    for k in sorted(c):
        print(f"  {k[0]:26} {k[1]:9} {c[k]}")
    if "--apply" in sys.argv:
        open(OUT, "w", encoding="utf-8", newline="\n").write(nut(pool))
        print("written", OUT)
