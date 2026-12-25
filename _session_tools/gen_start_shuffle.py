"""Randomized AI starts (user 2026-12-18): factions of one group may swap their whole start holdings at a new campaign.
Groups: the non-emergent orcs; Rohan/Dale/Eriador/Anduin/Angmar; Gondor/Dol Amroth/Arnor/Adunaim;
Lindon/Noldor/Galadhrim/Eldar/Sindar; Duergar with at most one other dwarven faction.

How it works:
  - this script reads the installed (default) descr_strat and writes
      youneuoy_data/plugins/lua/start_shuffle/descr_strat_default.txt   the default file, byte for byte
      youneuoy_data/plugins/lua/start_shuffle/campaign_script_default.txt   the same for campaign_script.txt
      youneuoy_data/plugins/lua/start_shuffle/data.lua                  groups, every faction's default body (its
          settlements + characters + records) and, for every other home of its group, the body it gets there;
          and the campaign_script spawns (reinforcements, heirs, surges) of each faction moved to each other home
      script/ss63/start_shuffle_data.nut                                 groups and homes for the turn-0 fixes
  - start_shuffle.lua, on Start Campaign (newGameStart, before the world is built): draws the shuffle, writes the shuffled
    descr_strat over the live one; on newGameLoaded it writes the default back (so the tools only ever see the default)
  - script/ss63/start_shuffle.nut, at newGameLoaded: reads who holds which home, swaps the realm cores, fixes the
    faith of the moved homes and hands the start garrisons the holder's units
A variant body: the home's settlement blocks with the new holder as creator and its buildings re-checked for the new
holder (a building it may not have drops to the highest level it may, else goes); the faction's own characters, each in
the town that matches its old one (capital -> capital, then in turn), on the town tile if free, else beside it.

usage: python gen_start_shuffle.py [--check]      (run LAST, after anything that writes descr_strat; regen.sh does)"""
import os, re, sys, json, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, "map")]
import worldlib as wl
import settlement_presets as SP

CAMP = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign")
STRAT = os.path.join(CAMP, "descr_strat.txt")
BASE = os.path.join(MOD, "data", "world", "maps", "base")
LUA_DIR = os.path.join(MOD, "youneuoy_data", "plugins", "lua", "start_shuffle")
NUT = os.path.join(MOD, "script", "ss63", "start_shuffle_data.nut")
TOWERS = set()                      # watchtower tiles of the default descr_strat (no army may stand on one)
MARK = ";;; SHUFFLED START"          # start_shuffle.lua puts this on line 1 of a shuffled descr_strat / campaign_script
SCRIPT = os.path.join(CAMP, "campaign_script.txt")

GROUPS = [  # kind "perm": any permutation; kind "pair": the first faction swaps with at most one of the others
    {"id": "orcs", "kind": "perm", "factions": ["yrch", "goblins", "uruks", "ondonti", "scros"]},
    {"id": "northmen", "kind": "perm", "factions": ["rohan", "dale", "eriador", "anduin", "dominion"]},
    {"id": "eneidain", "kind": "perm", "factions": ["gondor", "amroth", "arnor", "adunaim"]},
    {"id": "elves", "kind": "perm", "factions": ["lindon", "noldor", "galadhrim", "eldar", "silvan"]},
    {"id": "dwarves", "kind": "pair", "factions": ["duergar", "norgebor", "alpenluin", "laconum", "svart"]},
]


def rd(p):
    return open(p, "rb").read().decode("latin-1")


def sections(t):
    """faction -> (start, end) offsets of its section (the faction line up to the next faction line / the standings)"""
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^faction\t(\w+),", t)]
    stop = re.search(r"(?m)^(faction_standings|faction_relationships|;;; WATCHTOWERS)", t)
    out = {}
    for i, (s, f) in enumerate(starts):
        e = starts[i + 1][0] if i + 1 < len(starts) else (stop.start() if stop else len(t))
        out[f] = (s, e)
    return out


def parse_body(sec):
    """(header, body): the body starts at the first settlement line"""
    m = re.search(r"(?m)^settlement\b", sec)
    assert m, "a group faction without settlements"
    return sec[:m.start()], sec[m.start():]


def blocks_and_rest(body):
    """settlement blocks (list of text), then the rest (characters, records, relatives)"""
    L = body.split("\n"); i = 0; blocks = []
    while i < len(L) and (L[i].startswith("settlement") or not L[i].strip()):
        if not L[i].strip():
            i += 1; continue
        j, depth, seen = i + 1, 0, False
        while True:
            depth += L[j].count("{") - L[j].count("}"); seen |= "{" in L[j]; j += 1
            if seen and depth == 0:
                break
        blocks.append("\n".join(L[i:j])); i = j
    return blocks, "\n".join(L[i:])


def block_info(b):
    g = lambda k: re.search(rf"(?m)^\s*{k}\s+(\S+)", b).group(1)
    blds = re.findall(r"(?m)^\s*type\s+(\S+)\s+(\S+)", b)
    return dict(castle=b.startswith("settlement castle"), level=g("level"), region=g("region"), blds=blds)


def rebuild(b, fac):
    """the block for a new holder: creator = fac, each building allowed for it or lowered, else dropped"""
    i = block_info(b)
    keep = []
    for ch, lv in i["blds"]:
        if ch in ("core_building", "core_castle_building"):
            keep.append((ch, lv)); continue
        got = lv if SP.allowed(ch, lv, fac, i["level"], i["castle"]) else SP.best(ch, lv, fac, i["level"], i["castle"])
        if got:
            keep.append((ch, got))
    head = b[:b.index("\tbuilding")] if "\tbuilding" in b else b[:b.rindex("}")]
    head = re.sub(r"(?m)^(\s*faction_creator\s+)\S+", lambda m: m.group(1) + fac, head)
    out = head.rstrip("\n").split("\n")
    for ch, lv in keep:
        out += ["\tbuilding", "\t{", f"\t\ttype {ch} {lv}", "\t}"]
    return "\n".join(out + ["}"])


def char_chunks(rest):
    """[(text, x, y)] for every character (its line up to the next character / record / relative / blank-blank),
    and the tail text (records, relatives) kept as it is"""
    L = rest.split("\n"); out = []; i = 0; tail = []
    while i < len(L):
        if L[i].startswith("character\t") or L[i].startswith("character "):
            j = i + 1
            while j < len(L) and not re.match(r"(character[\t ]|character_record|relative)", L[j]):
                j += 1
            m = re.search(r"\bx (\d+), y (\d+)", L[i]); out.append(("\n".join(L[i:j]), int(m.group(1)), int(m.group(2)))); i = j
        else:
            tail.append(L[i]); i += 1
    return out, "\n".join(tail)


class Map:
    def __init__(self):
        self.reg = wl.tga_read(os.path.join(BASE, "map_regions.tga"))[0]
        hei = wl.tga_read(os.path.join(BASE, "map_heights.tga"))[0]
        gro = wl.tga_read(os.path.join(BASE, "map_ground_types.tga"))[0][1::2, 1::2]
        fea = wl.tga_read(os.path.join(BASE, "map_features.tga"))[0]
        self.H, self.W = self.reg.shape[:2]
        sea = ((hei[..., 0] == 0) & (hei[..., 1] == 0))[1::2, 1::2][:self.H, :self.W]
        isc = lambda a, c: (a[..., 0] == c[0]) & (a[..., 1] == c[1]) & (a[..., 2] == c[2])
        ok = ~sea & ~fea.any(-1)[:self.H, :self.W] & ~isc(self.reg, wl.SETTLE) & ~isc(self.reg, wl.PORT) & ~isc(self.reg, wl.SEA_R)
        for c in wl.IMPG + (wl.SWAMP,):
            ok &= ~isc(gro[:self.H, :self.W], c)
        self.ok = ok
        self.key = (self.reg[..., 0].astype(int) << 16) | (self.reg[..., 1].astype(int) << 8) | self.reg[..., 2]
        t = rd(os.path.join(BASE, "descr_regions.txt"))
        self.col = {}
        for m in re.finditer(r"(?m)^(\S+_Province)\s*\r?\n(?:\s*legion[^\n]*\n)?\s*(\S+)\s*\r?\n\s*\S+\s*\r?\n\s*\S+\s*\r?\n\s*(\d+)\s+(\d+)\s+(\d+)", t):
            self.col[m.group(1)] = (int(m.group(3)) << 16) | (int(m.group(4)) << 8) | int(m.group(5))
        self.town = {}                              # province -> (x, game y) of its settlement (the world map's places)
        towns = json.load(open(os.path.join(HERE, "map", "world_sat", "ws_stage", "places.json")))["towns"]
        for m in re.finditer(r"(?m)^(\S+_Province)\s*\r?\n(?:\s*legion[^\n]*\n)?\s*(\S+)\s*\r?\n", t):
            w = towns.get(m.group(2))
            if w:
                self.town[m.group(1)] = (w["x"], self.H - 1 - w["y"])

    def near(self, prov, x, gy, taken):
        row = self.H - 1 - gy; c = self.col[prov]
        for R in (3, 6, 12, 25, 50):
            y0, y1, x0, x1 = max(0, row - R), min(self.H, row + R + 1), max(0, x - R), min(self.W, x + R + 1)
            m = self.ok[y0:y1, x0:x1] & (self.key[y0:y1, x0:x1] == c)
            ys, xs = np.nonzero(m)
            cand = sorted(((xx + x0 - x) ** 2 + (yy + y0 - row) ** 2, xx + x0, self.H - 1 - (yy + y0)) for yy, xx in zip(ys, xs))
            for _, qx, qy in cand:
                if (qx, qy) not in taken:
                    return qx, qy
        raise AssertionError(("no tile", prov, x, gy))


def build():
    t = rd(STRAT)
    assert not t.startswith(MARK), "descr_strat is a SHUFFLED copy: start the game once (the panel writes the default back)"
    assert "\r\n" not in t
    S = sections(t); M = Map()
    taken = set()                                   # every coordinate already used by anything in descr_strat
    for m in re.finditer(r"(?m)^character[^\n]*?\bx (\d+), y (\d+)", t):
        taken.add((int(m.group(1)), int(m.group(2))))
    for m in re.finditer(r"(?m)^(?:resource|watchtower|fort)\b[^\n]*?(\d+)[,\s]+(\d+)\s*$", t):     # "1297 1359" or "1285,\t1358"
        taken.add((int(m.group(1)), int(m.group(2))))
    TOWERS.update((int(a), int(b)) for a, b in re.findall(r"(?m)^watchtower\s+(\d+)\s+(\d+)", t))
    body, homes, info = {}, {}, {}
    for g in GROUPS:
        for f in g["factions"]:
            s, e = S[f]; head, b = parse_body(t[s:e]); body[f] = b
            blocks, rest = blocks_and_rest(b)
            info[f] = (blocks, rest)
            homes[f] = [block_info(x)["region"] for x in blocks]
    variant = collections.defaultdict(dict); log = collections.Counter()
    for g in GROUPS:
        fs = g["factions"]
        pairs = [(f, h) for f in fs for h in fs if f != h] if g["kind"] == "perm" else \
            [(fs[0], h) for h in fs[1:]] + [(h, fs[0]) for h in fs[1:]]
        for f, h in pairs:
            hb, _ = info[h]; _, rest = info[f]
            nb = [rebuild(x, f) for x in hb]
            chars, tail = char_chunks(rest)
            fh, hh = homes[f], homes[h]
            used = set(taken) - {(c[1], c[2]) for c in chars}
            on_town = set()
            out = []
            for txt, x, y in chars:
                # the town this character belongs to: the nearest of the faction's own towns
                i = min(range(len(fh)), key=lambda k: (M.town[fh[k]][0] - x) ** 2 + (M.town[fh[k]][1] - y) ** 2)
                prov = hh[i % len(hh)]; tx, ty = M.town[prov]
                at_town = (x, y) == M.town[fh[i]]
                if at_town and prov not in on_town:
                    q = (tx, ty); on_town.add(prov)
                else:
                    ox, oy = (0, 0) if at_town else (x - M.town[fh[i]][0], y - M.town[fh[i]][1])
                    q = M.near(prov, tx + ox, ty + oy, used)
                used.add(q); log["characters"] += 1
                out.append(re.sub(r"\bx \d+, y \d+", f"x {q[0]}, y {q[1]}", txt, count=1))
            variant[f][h] = "\n".join(nb) + "\n" + "\n".join(out) + ("\n" if out else "") + tail
            log["variants"] += 1
    spawns = script_spawns(M, taken, homes, log, variant)
    return t, body, variant, homes, log, M, spawns


def script_spawns(M, taken, homes, log, variant):
    """campaign_script armies of a group faction stand in its default home: for every other home of its group, the same
    spawn in that home (the matching town, same offset from it; a town tile stays a town tile). -> f -> h -> [(line, old, new)]"""
    st = rd(SCRIPT); assert "\r" not in st, "campaign_script.txt has CR: Lua long strings would change it"
    L = st.split("\n"); fac = None; mine = collections.defaultdict(list)
    for n, l in enumerate(L, 1):
        if l.strip().startswith(";"):
            continue
        m = re.match(r"\s*faction\s+(\w+)", l); fac = m.group(1) if m else fac
        m = re.search(r"\bx\s+(\d+),\s*y\s+(\d+)", l)
        if m and fac in homes:
            mine[fac].append((n, l, int(m.group(1)), int(m.group(2)), m))
    out = collections.defaultdict(dict)
    for g in GROUPS:
        fs = g["factions"]
        pairs = [(f, h) for f in fs for h in fs if f != h] if g["kind"] == "perm" else \
            [(fs[0], h) for h in fs[1:]] + [(h, fs[0]) for h in fs[1:]]
        for f, h in pairs:
            fh, hh = homes[f], homes[h]; rows = []
            used = set(taken) | {(int(a), int(b)) for a, b in re.findall(r"(?m)^character[^\n]*\bx (\d+), y (\d+)", variant[f][h])}
            for n, l, x, y, m in mine[f]:
                i = min(range(len(fh)), key=lambda k: (M.town[fh[k]][0] - x) ** 2 + (M.town[fh[k]][1] - y) ** 2)
                prov = hh[i % len(hh)]; tx, ty = M.town[prov]
                if (x, y) == M.town[fh[i]]:
                    q = (tx, ty)
                else:
                    q = M.near(prov, tx + x - M.town[fh[i]][0], ty + y - M.town[fh[i]][1], used); used.add(q)
                rows.append((n, l, l[:m.start()] + f"x {q[0]}, y {q[1]}" + l[m.end():]))
                log["spawn lines"] += 1
            out[f][h] = rows
    return out


def lua_str(s):
    n = 1
    while f"]{'=' * n}]" in s:
        n += 1
    return f"[{'=' * n}[\n{s}]{'=' * n}]"


def write(t, body, variant, homes, spawns):
    os.makedirs(LUA_DIR, exist_ok=True)
    open(os.path.join(LUA_DIR, "descr_strat_default.txt"), "wb").write(t.encode("latin-1"))
    open(os.path.join(LUA_DIR, "campaign_script_default.txt"), "wb").write(open(SCRIPT, "rb").read())
    o = ["-- GENERATED by _session_tools/gen_start_shuffle.py. Do not edit by hand.", "return {", "  groups = {"]
    for g in GROUPS:
        o.append(f'    {{ id = "{g["id"]}", kind = "{g["kind"]}", factions = {{ {", ".join(json.dumps(f) for f in g["factions"])} }} }},')
    o += ["  },", "  body = {"]
    for f, b in body.items():
        o.append(f"    {f} = {lua_str(b)},")
    o += ["  },", "  variant = {"]
    for f, d in variant.items():
        o.append(f"    {f} = {{")
        for h, b in d.items():
            o.append(f"      {h} = {lua_str(b)},")
        o.append("    },")
    o += ["  },", "  spawns = {          -- f -> h -> { line number, default line, line in h }"]
    for f, d in spawns.items():
        o.append(f"    {f} = {{")
        for h, rows in d.items():
            o.append(f"      {h} = {{")
            for n, a, b in rows:
                o.append(f"        {{ {n}, {lua_str(a)}, {lua_str(b)} }},")
            o.append("      },")
        o.append("    },")
    o += ["  },", "}", ""]
    open(os.path.join(LUA_DIR, "data.lua"), "wb").write("\n".join(o).encode("latin-1"))
    q = json.dumps
    n = ["// GENERATED by _session_tools/gen_start_shuffle.py (randomized AI starts, 2026-12-18). Do not edit by hand.",
         "// groups: the factions that may swap homes; homes: faction -> its default start provinces (capital first)",
         "return {", "  groups = ["]
    for g in GROUPS:
        n.append(f"    {{ id = {q(g['id'])}, kind = {q(g['kind'])}, factions = [{', '.join(q(f) for f in g['factions'])}] }}")
    n += ["  ]", "  homes = {"]
    for f, h in homes.items():
        n.append(f"    {f} = [{', '.join(q(p) for p in h)}]")
    n += ["  }", "}", ""]
    open(NUT, "w", encoding="utf-8", newline="\n").write("\n".join(n))


def check(t, body, variant, homes, M):
    """every variant body: settlement count = the home's, the characters' tiles distinct and on the home's land"""
    for f, d in variant.items():
        for h, b in d.items():
            assert b.count("\nsettlement") + b.startswith("settlement") == body[h].count("\nsettlement") + body[h].startswith("settlement"), (f, h)
            assert len(re.findall(r"(?m)^character[\t ]", b)) == len(re.findall(r"(?m)^character[\t ]", body[f])), (f, h)
            assert len(re.findall(r"(?m)^relative", b)) == len(re.findall(r"(?m)^relative", body[f])), (f, h)
            land = {M.col[p] for p in homes[h]}
            for x, y in re.findall(r"(?m)^character[^\n]*\bx (\d+), y (\d+)", b):
                assert (int(x), int(y)) not in TOWERS, ("character on a watchtower", f, h, x, y)
                assert M.key[M.H - 1 - int(y), int(x)] in land or (int(x), int(y)) in {M.town[p] for p in homes[h]}, ("character off its new home", f, h, x, y)
    # a full shuffle of every group at once is a valid permutation of bodies
    out = t
    for g in GROUPS:
        fs = g["factions"]
        for f, h in zip(fs, fs[1:] + fs[:1]) if g["kind"] == "perm" else [(fs[0], fs[1]), (fs[1], fs[0])]:
            out = out.replace(body[f], variant[f][h], 1)
    xy = re.findall(r"(?m)^character[^\n]*\bx (\d+), y (\d+)", out)
    dup = [k for k, n in collections.Counter(xy).items() if n > 1]
    assert not dup, ("shared character tiles in a full shuffle", dup[:5])
    return out


if __name__ == "__main__":
    t, body, variant, homes, log, M, spawns = build()
    for f, d in spawns.items():                     # every moved spawn on its new home's land
        for h, rows in d.items():
            land = {M.col[p] for p in homes[h]}; towns = {M.town[p] for p in homes[h]}
            for n, a, b in rows:
                x, y = map(int, re.search(r"\bx (\d+), y (\d+)", b).groups())
                assert M.key[M.H - 1 - y, x] in land or (x, y) in towns, ("spawn off its new home", f, h, n, x, y)
                assert (x, y) not in TOWERS, ("spawn on a watchtower", f, h, n, x, y)
    out = check(t, body, variant, homes, M)
    print(dict(log), {f: len(h) for f, h in homes.items()})
    if "--check" in sys.argv:
        open(os.path.join(os.environ.get("TEMP", "."), "descr_strat_shuffled_sample.txt"), "wb").write(out.encode("latin-1"))
        print("sample written to %TEMP%/descr_strat_shuffled_sample.txt")
    else:
        write(t, body, variant, homes, spawns)
        print("written", LUA_DIR, NUT)
