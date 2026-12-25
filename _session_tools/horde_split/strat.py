"""Area `strat`: descr_strat.txt - each forest/undead settlement goes to its new faction (areas.json), each character
to the faction that owns the land he stands on (else the nearest settlement of his kind); one leader and one heir per
faction (extra ones demoted, missing ones promoted or created in the capital); relatives that would span two
factions are dropped; the ten ids join `nonplayable`. Generated characters carry a ';hs-generated' line so unplan()
can drop them."""
import os, re
import numpy as np
from PIL import Image
from . import common as C
from . import areas as A
from .factions import HORDE_UNITS
from . import units as UN

PATH = os.path.join(C.STRAT_DIR, "descr_strat.txt")
REGIONS_TGA = os.path.join(C.SD, "world", "maps", "base", "map_regions.tga")
DESCR_REGIONS = os.path.join(C.SD, "world", "maps", "base", "descr_regions.txt")
NAMES = os.path.join(C.SD, "descr_names.txt")
GEN = ";hs-generated"
LEVELS = ["village", "town", "large_town", "city", "large_city", "huge_city",
          "motte_and_bailey", "wooden_castle", "castle", "fortress", "citadel"]
RANK = {"village": 0, "town": 1, "large_town": 2, "city": 3, "large_city": 4, "huge_city": 5,
        "motte_and_bailey": 0, "wooden_castle": 1, "castle": 2, "fortress": 3, "citadel": 4}
ARMY = {  # army of a generated leader/heir: first unit = his bodyguard
    "ratswarm": ["bt_skavenslave_spears", "bt_skavenslaves", "bt_skavenslave_slingers"],
    "ratclans": ["bt_warlords_guard", "bt_clanrats", "bt_clanrat_spears"],
    "ironbound": ["tw_garlythi_chosen", "tw_khulari_landsknechts", "tw_montalion_grave_company"],
    **{f: [HORDE_UNITS[f][0]] + HORDE_UNITS[f] for f in HORDE_UNITS},
    "forest": ["Bestigor Herd", "Gor Herd", "Ungor Raiders"],
    "undead": ["Tomb Royal Guard", "Tomb Skeleton Warriors", "Tomb Skeleton Archers"]}


def original_text(strict=False):
    bak = os.path.join(C.BACKUP, os.path.relpath(PATH, C.SS))
    if strict and not os.path.exists(bak):
        raise FileNotFoundError(f"no pre-split backup {bak}: cannot restore the original")
    return C.rd(bak if os.path.exists(bak) else PATH)


# ---------------------------------------------------------------- parsing
def _nl(t):
    return "\r\n" if "\r\n" in t else "\n"


def _blocks(lines):
    """[(name, start, end)] of the faction blocks (end = exclusive)."""
    heads = [i for i, l in enumerate(lines) if re.match(r"faction\t\w+,", l)]
    tail = next(i for i in range(heads[-1], len(lines)) if lines[i].startswith("faction_standings"))
    out = []
    for k, h in enumerate(heads):
        e = heads[k + 1] if k + 1 < len(heads) else tail
        out.append((re.match(r"faction\t(\w+),", lines[h]).group(1), h, e))
    return out


def _items(lines):
    """Split a faction block body into items: (kind, [lines]) with kind header/settlement/character/record/relative/other."""
    items, i, n = [], 0, len(lines)
    head = []
    while i < n and not lines[i].startswith(("settlement", "character", "relative")):
        head.append(lines[i]); i += 1
    items.append(("header", head))
    gen = False
    while i < n:
        l = lines[i]
        if l.startswith("settlement"):
            j, depth = i + 1, 0
            while True:
                s = lines[j].strip()
                depth += s == "{"
                depth -= s == "}"
                j += 1
                if depth == 0:
                    break
            while j < n and lines[j].strip() == "":
                j += 1
            items.append(("settlement", lines[i:j])); i = j
        elif l.startswith("character_record"):
            items.append(("genrecord" if gen else "record", [l])); gen = False; i += 1
        elif l.startswith("character"):
            j = i + 1
            while j < n and not lines[j].startswith(("character", "relative", "settlement", ";hs-")):
                j += 1
            items.append(("gencharacter" if gen else "character", lines[i:j])); gen = False; i = j
        elif l.startswith("relative"):
            items.append(("genrelative" if gen else "relative", [l])); gen = False; i += 1
        elif l.strip() == GEN:
            gen = True; i += 1
        else:
            items.append(("other", [l])); i += 1
    return items


def _region(item):
    for l in item[1]:
        m = re.match(r"\s*region\s+(\S+)", l)
        if m:
            return m.group(1)


def _level(item):
    for l in item[1]:
        m = re.match(r"\s*level\s+(\S+)", l)
        if m:
            return m.group(1)


def _xy(item):
    m = re.search(r"x\s+(\d+),\s*y\s+(\d+)", item[1][0])
    return int(m.group(1)), int(m.group(2))


def _cname(item):
    return item[1][0].split("\t", 1)[1].split(",")[0].strip()


def region_owners(text):
    lines = text.split("\n")
    out = {}
    for name, a, b in _blocks(lines):
        for it in _items(lines[a:b]):
            if it[0] == "settlement":
                out[_region(it)] = name
    return out


def _faction_items(text, f):
    lines = text.split("\n")
    for name, a, b in _blocks(lines):
        if name == f:
            return _items(lines[a:b])
    return []


def characters(text, f):
    return [it[1][0] for it in _faction_items(text, f) if it[0] in ("character", "gencharacter")]


def records(text, f):
    return [re.match(r"character_record\s+([^,]+),", it[1][0]).group(1).strip()
            for it in _faction_items(text, f) if it[0] in ("record", "genrecord")]


def relatives(text, f):
    out = []
    for it in _faction_items(text, f):
        if it[0] in ("relative", "genrelative"):
            out.append([x.strip() for x in it[1][0].split("\t", 1)[1].split(",") if x.strip() and x.strip() != "end"])
    return out


def nonplayable(text):
    m = re.search(r"(?ms)^nonplayable\r?\n(.*?)^end", text)
    return [l.strip() for l in m.group(1).splitlines() if l.strip()]


# ---------------------------------------------------------------- geography
_GEO = {}


def _geo():
    if _GEO:
        return _GEO
    img = np.array(Image.open(REGIONS_TGA).convert("RGB"))
    H, W, _ = img.shape
    L = [l.split(";")[0].rstrip() for l in C.rd(DESCR_REGIONS).splitlines()]
    col, j = {}, 0
    while j < len(L):
        l = L[j]
        if l.strip() and not l.startswith((" ", "\t")):
            k = j + 1
            while not re.match(r"\s*\d+\s+\d+\s+\d+\s*$", L[k]):
                k += 1
            c = [int(x) for x in L[k].split()]
            col[(c[0], c[1], c[2])] = l.strip(); j = k
        j += 1
    tiles = {}
    ys, xs = np.nonzero((img[:, :, 0] == 0) & (img[:, :, 1] == 0) & (img[:, :, 2] == 0))
    for y, x in zip(ys, xs):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W:
                r = col.get(tuple(int(v) for v in img[yy, xx]))
                if r:
                    tiles[r] = (int(x), int(H - 1 - y)); break
    _GEO.update(img=img, H=H, col=col, tiles=tiles)
    return _GEO


def region_at(x, y):
    g = _geo()
    return g["col"].get(tuple(int(v) for v in g["img"][g["H"] - 1 - y, x]))


GONE = {"Linz_Province": "Salzburg_Province", "Mainz_Province": "Frankfurt_Province"}      # dropped on 2026-12-18 (world_sat/towns.py)


def settlement_tile(region):
    t = _geo()["tiles"]; return t[region if region in t else GONE.get(region, region)]


# ---------------------------------------------------------------- plan
def _template_names(f):
    t = C.FACTIONS[f]["template"]
    txt = C.rd(NAMES)
    m = re.search(rf"(?ms)^faction:\s*{t}\s*$(.*?)(?=^faction:|\Z)", txt)
    ch = re.search(r"(?ms)^\s*characters\s*$(.*?)(?=^\s*(surnames|women)\s*$|\Z)", m.group(1))
    return [l.strip() for l in ch.group(1).splitlines() if l.strip() and not l.strip().startswith(";")]


def _demote(item, role):
    ls = list(item[1])
    ls[0] = ls[0].replace(f", {role},", ",")
    tr = "Factionleader" if role == "leader" else "Factionheir"
    ls = [re.sub(rf"{tr} 1\s*,?\s*", "", l) if l.startswith("traits") else l for l in ls]
    ls = [l for l in ls if l.strip() != "traits"]
    return (item[0], ls)


def _promote(item, role):
    ls = list(item[1])
    ls[0] = re.sub(r"(named character,\s*(?:male|female),)", lambda q: q.group(1) + f" {role},", ls[0], count=1)
    tr = "Factionleader 1" if role == "leader" else "Factionheir 1"
    ti = next((k for k, l in enumerate(ls) if l.startswith("traits")), None)
    if ti is None:
        ls.insert(1, f"traits {tr}")
    else:
        ls[ti] = ls[ti].replace("traits ", f"traits {tr} , ", 1)
    return (item[0], ls)


def _new_char(f, name, role, x, y):
    tr = "Factionleader 1" if role == "leader" else "Factionheir 1"
    ls = [f"character\t{name}, named character, male, {role}, age {45 if role == 'leader' else 28}, x {x}, y {y}",
          f"traits {tr} , GoodCommander 2", "army"]
    ls += [f"unit\t\t{u}\t\t\texp 1 armour 0 weapon_lvl 0" for u in ARMY[f]]
    ls.append("")
    return ("gencharacter", ls)


_EDU = {}


def _edu():
    """type -> (category, class) of the live EDU (siege + ships left out of armies)."""
    if not _EDU:
        for blk in re.split(r"(?m)^(?=type\s)", C.rd(UN.EDU)):
            m = re.match(r"type\s+([^\r\n]+?)\s*\r?\n", blk)
            cat = re.search(r"(?m)^category\s+(\S+)", blk)
            cls = re.search(r"(?m)^class\s+(\S+)", blk)
            if m and cat and cls:
                _EDU[m.group(1)] = (cat.group(1), cls.group(1))
    return _EDU


def _family(f):
    edu = _edu()
    return [u for u, fs in UN.FAMILY.items() if f in fs and u in edu and edu[u][0] in ("infantry", "cavalry", "monster")
            and u not in UN.GENERAL.values() and u not in ("Chieftain Bodyguard", "Tomb Royal Guard")]


def _general(f):
    return UN.GENERAL.get(f) or {"forest": "Chieftain Bodyguard", "undead": "Tomb Royal Guard"}[f]


def _fix_army(f, item):
    """Units of a character's army that faction f does not own after the split -> family units of the same kind."""
    edu, fam = _edu(), _family(f)
    ls, first, changed = list(item[1]), True, False
    for k, l in enumerate(ls):
        m = re.match(r"(unit\s+)(.+?)(\s+exp\s.*)$", l)
        if not m:
            continue
        u = m.group(2).strip()
        own = UN.owners(u)
        ok = (f in own) if own is not None else True
        if first:
            rep = _general(f) if not ok else None
            first = False
        elif ok:
            rep = None
        else:
            want = edu.get(u, ("infantry", "light"))
            rep = next((x for x in fam if edu[x] == want), None) or next((x for x in fam if edu[x][0] == want[0]), None) or fam[0]
        if rep:
            ls[k] = m.group(1) + rep + m.group(3)
            changed = True
    return (item[0], ls)


def _emit(item):
    return ([GEN] if item[0].startswith("gen") else []) + item[1]


def _template_women(f):
    t = C.FACTIONS[f]["template"]
    m = re.search(rf"(?ms)^faction:\s*{t}\s*$(.*?)(?=^faction:|\Z)", C.rd(NAMES))
    w = re.search(r"(?ms)^\s*women\s*$(.*?)(?=^\s*(surnames|characters)\s*$|\Z)", m.group(1))
    return [l.strip() for l in w.group(1).splitlines() if l.strip() and not l.strip().startswith(";")] if w else []


def _age(line):
    return int(re.search(r"\bage (\d+)", line).group(1))


def spread(text):
    """A generated character standing in a settlement another character already holds moves to the faction's biggest
    settlement nobody stands in (the engine: 'trying to place an army into an already garrisoned settlement').
    Idempotent."""
    lines = text.split("\n")
    for f, a, b in _blocks(lines):
        if f not in C.FACTIONS:
            continue
        items = _items(lines[a:b])
        towns = [settlement_tile(_region(it)) for it in
                 sorted((it for it in items if it[0] == "settlement"), key=lambda it: -RANK.get(_level(it), 0))]
        seen = set()
        for it in items:
            if it[0] not in ("character", "gencharacter"):
                continue
            xy = _xy(it)
            if xy in towns and xy in seen and it[0] == "gencharacter":
                free = next((t for t in towns if t not in seen), None)
                if free is not None:
                    k = a + lines[a:b].index(it[1][0])
                    lines[k] = re.sub(r"x \d+, y \d+", f"x {free[0]}, y {free[1]}", lines[k], count=1)
                    xy = free
            seen.add(xy)
    return "\n".join(lines)


def tie_heirs(text):
    """Every faction's heir must be in the family tree (the engine logs 'set as faction heir but is not in the family
    tree' and drops him): an heir with no relative line under his leader becomes the leader's son - a generated
    wife record and relative line (both ;hs-generated), the leader at least 20 years older. Idempotent."""
    nl = _nl(text)
    lines = text.split("\n")
    for f, a, b in sorted(_blocks(lines), key=lambda x: -x[1]):    # bottom up, so earlier offsets stay valid
        if f not in C.FACTIONS:
            continue
        items = _items(lines[a:b])
        chars = [it for it in items if it[0] in ("character", "gencharacter")]
        lead = next((c for c in chars if ", leader," in c[1][0]), None)
        heir = next((c for c in chars if ", heir," in c[1][0]), None)
        if lead is None or heir is None:
            continue
        ln, hn = _cname(lead), _cname(heir)
        rels = [[x.strip() for x in it[1][0].split("\t", 1)[1].split(",") if x.strip() and x.strip() != "end"]
                for it in items if it[0] in ("relative", "genrelative")]
        if any(r[0] == ln and hn in r[2:] for r in rels):
            continue
        li = a + lines[a:b].index(lead[1][0])
        need = _age(heir[1][0]) + 20
        if _age(lines[li]) < need:
            lines[li] = re.sub(r"\bage \d+", f"age {need}", lines[li], count=1)
        taken = {re.match(r"character_record\s+([^,]+),", it[1][0]).group(1).strip()
                 for it in items if it[0] in ("record", "genrecord")} | {_cname(c) for c in chars}
        wife = next((w for w in _template_women(f) if w not in taken), None) or "Ayla"
        cr = "\r" if nl == "\r\n" else ""
        add = [GEN, f"character_record\t\t{wife}, \tfemale, age {_age(lines[li]) - 3}, alive, never_a_leader",
               GEN, f"relative \t{ln},\t{wife},\t{hn},\tend"]
        end = b
        while end > a and lines[end - 1].strip() == "":
            end -= 1
        lines[end:end] = [x + cr for x in add]
    return "\n".join(lines)


def plan(text):
    if re.search(r"(?m)^faction\tratswarm,", text):
        return tie_heirs(spread(text))
    nl = _nl(text)
    lines = text.split("\n")
    areas = A.load()
    blocks = {n: (a, b) for n, a, b in _blocks(lines)}
    target = {f: {"settlement": [], "character": [], "record": [], "relative": []} for f in C.FACTIONS}
    headers = {}
    for t in ("forest", "undead"):
        a, b = blocks[t]
        items = _items(lines[a:b])
        headers[t] = items[0][1]
        kind_facs = [f for f, v in C.FACTIONS.items() if v["template"] == t]
        where = {}                                           # character name -> faction
        for it in items[1:]:
            if it[0] == "settlement":
                target[areas[_region(it)]]["settlement"].append(it)
        for it in items[1:]:
            if it[0] in ("character", "gencharacter"):
                x, y = _xy(it)
                f = areas.get(region_at(x, y) or "")
                if f not in kind_facs:
                    best = None
                    for s in [s for ff in kind_facs for s in target[ff]["settlement"]]:
                        sx, sy = settlement_tile(_region(s))
                        d = (sx - x) ** 2 + (sy - y) ** 2
                        if best is None or d < best[0]:
                            best = (d, areas[_region(s)])
                    f = best[1]
                target[f]["character"].append(it)
                where[_cname(it)] = f
        recs = {re.match(r"character_record\s+([^,]+),", it[1][0]).group(1).strip(): it for it in items if it[0] == "record"}
        for it in items:
            if it[0] != "relative":
                continue
            names = [x.strip() for x in it[1][0].split("\t", 1)[1].split(",") if x.strip() and x.strip() != "end"]
            fs = {where[n] for n in names if n in where}
            if len(fs) == 1:
                f = fs.pop()
                target[f]["relative"].append(it)
                target[f]["record"] += [recs[n] for n in names if n in recs]
    for f, tg in target.items():
        tg["character"] = [_fix_army(f, c) for c in tg["character"]]
    # one leader + one heir each
    used = {_cname(c) for tg in target.values() for c in tg["character"]}
    for f, tg in target.items():
        for role in ("leader", "heir"):
            have = [k for k, c in enumerate(tg["character"]) if f", {role}," in c[1][0]]
            for k in have[1:]:
                tg["character"][k] = _demote(tg["character"][k], role)
        caps = sorted(tg["settlement"], key=lambda s: -RANK.get(_level(s), 0))
        cap = _region(caps[0])
        cx, cy = settlement_tile(cap)
        pool = [n for n in _template_names(f) if n not in used]
        k0 = (list(C.FACTIONS).index(f) * 7) % max(1, len(pool))
        pool = pool[k0:] + pool[:k0]
        for role in ("leader", "heir"):
            if any(f", {role}," in c[1][0] for c in tg["character"]):
                continue
            free = [k for k, c in enumerate(tg["character"]) if ", leader," not in c[1][0] and ", heir," not in c[1][0]]
            if free:
                tg["character"][free[0]] = _promote(tg["character"][free[0]], role)
            else:
                name = pool.pop(0)
                used.add(name)
                tg["character"].append(_new_char(f, name, role, cx, cy))
        # the capital (where the leader stands, else the biggest settlement) is listed first
        lead = next(c for c in tg["character"] if ", leader," in c[1][0])
        lr = region_at(*_xy(lead))
        tg["settlement"].sort(key=lambda s: (0 if _region(s) == lr else 1, -RANK.get(_level(s), 0)))
    def body(f, head):
        out = list(head)
        tg = target[f]
        for k in ("settlement", "character", "record", "relative"):
            for it in tg[k]:
                out += _emit(it)
        if out and out[-1].strip() != "":
            out.append("")
        return out
    new = {}
    for t in ("forest", "undead"):
        new[t] = body(t, headers[t])
    for f in C.NEW:
        t = C.FACTIONS[f]["template"]
        head = [f"faction\t{f}, balanced smith treacherous", f"ai_label\t\t{t}"] + \
               [l for l in headers[t] if l.startswith(("denari", "denari_kings_purse"))]
        new[f] = body(f, head)
    # rebuild: replace template blocks, insert the new ones before slave
    order = sorted(blocks.items(), key=lambda kv: kv[1][0])
    out, pos = [], 0
    for name, (a, b) in order:
        out += lines[pos:a]
        if name == "slave":
            for f in C.NEW:
                out += new[f]
        out += new[name] if name in new else lines[a:b]
        pos = b
    out += lines[pos:]
    text2 = "\n".join(out)
    m = re.search(r"(?ms)^nonplayable\r?\n(.*?)^end", text2)
    add = "".join(f"\t{f}{nl}" for f in C.NEW)
    return tie_heirs(spread(text2[:m.end(1)] + add + text2[m.end(1):]))


def unplan(text):
    if not re.search(r"(?m)^faction\tratswarm,", text):
        return text
    lines = text.split("\n")
    blocks = {n: (a, b) for n, a, b in _blocks(lines)}
    # every character goes back exactly as the pre-split file had him (rank, traits, army, tile, age), in its order
    olines = original_text(strict=True).split("\n")
    was, spot = {}, {}
    for n, a, b in _blocks(olines):
        if n in ("forest", "undead"):
            for k, it in enumerate(_items(olines[a:b])):
                if it[0] == "character":
                    was[_cname(it)] = (k, it)
                elif it[0] == "settlement":
                    spot[_region(it)] = k
    back = {"forest": [], "undead": []}
    for f in ("forest", "undead") + tuple(C.NEW):
        a, b = blocks[f]
        back[C.FACTIONS[f]["template"]] += [it for it in _items(lines[a:b])[1:] if not it[0].startswith("gen")
                                            and it[0] in ("settlement", "character", "record", "relative")]
    kinds = ["settlement", "character", "record", "relative"]
    for t, its in back.items():
        its = [was[_cname(it)][1] if it[0] == "character" and _cname(it) in was else it for it in its]
        its.sort(key=lambda it: (kinds.index(it[0]), was[_cname(it)][0] if it[0] == "character" and _cname(it) in was
                                 else spot.get(_region(it), 1 << 30) if it[0] == "settlement" else 0))
        back[t] = its
    out, pos = [], 0
    for name, (a, b) in sorted(blocks.items(), key=lambda kv: kv[1][0]):
        out += lines[pos:a]
        if name in C.NEW:
            pos = b
            continue
        if name in back:
            body = list(_items(lines[a:b])[0][1])
            for it in back[name]:
                body += it[1]
            while body and body[-1].strip() == "":
                body.pop()
            out += body + [""]
        else:
            out += lines[a:b]
        pos = b
    out += lines[pos:]
    text2 = "\n".join(out)
    for f in C.NEW:
        text2 = re.sub(rf"(?m)^\t{f}\r?\n", "", text2)
    return text2


def apply(dry=False):
    cur = C.rd(PATH)
    new = plan(cur)
    if dry:
        return f"strat: {'unchanged' if new == cur else 'would rewrite'}"
    if new != cur:
        C.backup(PATH)
        C.wr(PATH, new)
    return "strat: applied"


def remove():
    cur = C.rd(PATH)
    new = unplan(cur)
    if new != cur:
        C.wr(PATH, new)
    return "strat: removed"
