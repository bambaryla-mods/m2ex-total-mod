"""Reassign settlements between factions in descr_strat.txt, data-driven by faction_moves.json (2026-11-13).
usage: python reassign.py [moves.json] [--apply]          (dry run by default; prints every change)

- settlement blocks move to the new owner's faction section (after its own settlements)
- characters standing in a province that changes hands, whose faction does not own it afterwards:
    factions listed in "relocate" -> their destination settlements (the leader gets the first one's tile)
    other named characters -> the nearest settlement their faction still owns
    rebel armies (sub_faction ...) and anything that has nowhere to go -> removed
- "headers": drop / set faction header lines; "upgrade": level, population and buildings of a settlement
- "add_units": extra units for an existing character's army; "spawn": new characters with armies
  (units are checked against export_descr_unit ownership; units the faction cannot own are dropped with a warning)
- "family": character_record + relative lines for factions that get a new leader and heir
- "drop_named": factions whose (non leader/heir) characters are removed, not moved, when their land changes hands
- "upgrade" may set "castle": true (the settlement line becomes "settlement castle")
Idempotent: settlements already with their new owner and characters already placed are left alone.
"""
import os, re, sys, json
import numpy as np
from PIL import Image

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(MOD, "data", "world", "maps", "base")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
args = [a for a in sys.argv[1:] if not a.startswith("--")]
MOVES = json.load(open(args[0] if args else os.path.join(MOD, "_session_tools", "faction_moves.json"), encoding="utf-8"))
APPLY = "--apply" in sys.argv
log = []

# ---------------------------------------------------------------- map: tile -> province, province -> settlement
reg = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
gro = np.array(Image.open(os.path.join(BASE, "map_ground_types.tga")).convert("RGB"))
hei = np.array(Image.open(os.path.join(BASE, "map_heights.tga")).convert("RGB"))
TH, TW = reg.shape[:2]
SPECIAL = {(41, 140, 233), (255, 255, 255), (0, 0, 0), (1, 1, 1)}
col2prov, prov2sett, sett2prov = {}, {}, {}
cur = None
for l in open(os.path.join(BASE, "descr_regions.txt"), encoding="latin-1"):
    s = l.rstrip("\r\n")
    if not s.strip() or s.lstrip().startswith(";"):
        continue
    if not s[0].isspace():
        cur = [s.strip()]
        continue
    if cur is None:
        continue
    cur.append(s.strip())
    body = [x for x in cur[1:] if not x.startswith("legion")]
    if len(body) == 4 and re.fullmatch(r"\d+\s+\d+\s+\d+", body[3]):
        col2prov[tuple(map(int, body[3].split()))] = cur[0]
        prov2sett[cur[0]] = body[0]; sett2prov[body[0]] = cur[0]
T = lambda r, x: tuple(int(v) for v in reg[r, x])


def prov_at(x, y):
    r = TH - 1 - y
    if not (0 <= r < TH and 0 <= x < TW):
        return None
    c = T(r, x)
    if c in col2prov:
        return col2prov[c]
    if c in ((0, 0, 0), (255, 255, 255)):
        nb = [T(r + a, x + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        nb = [v for v in nb if v in col2prov]
        return col2prov[max(set(nb), key=nb.count)] if nb else None
    return None


sett_tile = {}
for r, x in zip(*np.where((reg == 0).all(-1))):
    p = prov_at(int(x), TH - 1 - int(r))
    if p:
        sett_tile[prov2sett[p]] = (int(x), TH - 1 - int(r))
cg = gro[1::2, 1::2][:TH, :TW]
IMPG = [(196, 128, 128), (98, 65, 65), (0, 64, 0), (64, 64, 64)]
passable = ~np.any([(cg == np.array(c)).all(-1) for c in IMPG], axis=0)
passable &= ~((hei[1::2, 1::2, 0][:TH, :TW] == 0) & (hei[1::2, 1::2, 1][:TH, :TW] == 0))

# ---------------------------------------------------------------- EDU ownership
own = {}
t_ = None
for l in open(os.path.join(MOD, "data", "export_descr_unit.txt"), encoding="cp1252", errors="replace"):
    w = l.split(None, 1)
    if not w:
        continue
    if w[0] == "type":
        t_ = w[1].strip()
    elif w[0] == "ownership" and t_:
        own[t_] = {x.strip() for x in w[1].split(",")}

# ---------------------------------------------------------------- descr_strat sections
raw = open(STRAT, "rb").read().decode("latin-1")
NL = "\r\n" if "\r\n" in raw else "\n"
L = raw.split(NL)
fstarts = [i for i, l in enumerate(L) if re.match(r"faction\s+\w+,", l)]
end = next(i for i in range(fstarts[-1], len(L)) if L[i].startswith(("faction_standings", "faction_relationships", "core_attitudes")))
pre, post = L[:fstarts[0]], L[end:]
BLOCK_START = re.compile(r"^(character\s|character_record|relative\s|settlement\b)")


def parse(sec_lines):
    head, setts, chars, tail = [], [], [], []
    i, n = 0, len(sec_lines)
    while i < n and not BLOCK_START.match(sec_lines[i]):
        head.append(sec_lines[i]); i += 1
    while i < n:
        l = sec_lines[i]
        if re.match(r"^settlement\b", l):
            j, depth, seen = i + 1, 0, False
            while j < n:
                depth += sec_lines[j].count("{") - sec_lines[j].count("}")
                seen |= "{" in sec_lines[j]
                j += 1
                if seen and depth == 0:
                    break
            blk = sec_lines[i:j]
            name = next(re.search(r"region\s+(\S+)", x).group(1) for x in blk if re.search(r"^\s*region\s+\S+", x))
            setts.append([name, blk]); i = j
        elif l.startswith("character\t") or l.startswith("character "):
            j = i + 1
            while j < n and not BLOCK_START.match(sec_lines[j]):
                j += 1
            chars.append(sec_lines[i:j]); i = j
        else:
            tail.append(l); i += 1
    return dict(head=head, setts=setts, chars=chars, tail=tail)


secs = []
for a, b in zip(fstarts, fstarts[1:] + [end]):
    fac = re.match(r"faction\s+(\w+),", L[a]).group(1)
    secs.append([fac, parse(L[a:b])])
S = dict(secs)
owner_before = {}
for fac, d in secs:
    for name, blk in d["setts"]:
        owner_before[name] = fac
owner_after = dict(owner_before)
for sett, fac in MOVES["owners"].items():
    p = sett2prov.get(sett)
    assert p in owner_before, f"{sett}: no settlement block for {p}"
    owner_after[p] = fac
changed = {p for p in owner_after if owner_after[p] != owner_before[p]}

# ---------------------------------------------------------------- 1. settlements
for fac, d in secs:
    keep = []
    for name, blk in list(d["setts"]):
        if name in changed and owner_after[name] != fac:
            S[owner_after[name]]["setts"].append([name, blk])
            log.append(f"settlement {prov2sett[name]}: {fac} -> {owner_after[name]}")
        else:
            keep.append([name, blk])
    d["setts"] = keep

# ---------------------------------------------------------------- 2. characters
XY = re.compile(r"x\s+(\d+)\s*,\s*y\s+(\d+)")
occupied = set()
for fac, d in secs:
    for blk in d["chars"]:
        m = XY.search(blk[0])
        if m:
            occupied.add((int(m.group(1)), int(m.group(2))))


def free_tile(sett, first):
    sx, sy = sett_tile[sett]
    if first and (sx, sy) not in occupied:
        occupied.add((sx, sy)); return sx, sy
    prov = sett2prov[sett]
    for rad in range(1, 6):
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if max(abs(dx), abs(dy)) != rad:
                    continue
                x, y = sx + dx, sy + dy
                r = TH - 1 - y
                if (x, y) in occupied or not (0 <= r < TH and 0 <= x < TW) or not passable[r, x]:
                    continue
                if T(r, x) in SPECIAL or col2prov.get(T(r, x)) != prov:
                    continue
                occupied.add((x, y)); return x, y
    raise SystemExit(f"no free tile near {sett}")


owned_after = {}
for p, f in owner_after.items():
    owned_after.setdefault(f, []).append(prov2sett[p])
reloc_count = {}
removed_garrisons = {}
for fac, d in secs:
    keep = []
    for blk in d["chars"]:
        head = blk[0]
        m = XY.search(head)
        if not m:
            keep.append(blk); continue
        x, y = int(m.group(1)), int(m.group(2))
        p = prov_at(x, y)
        nm = head.split("\t", 1)[1].split(",")[0].strip() if "sub_faction" not in head else head.split(",")[1].strip()
        if p is None or p not in changed or owner_after[p] == fac:
            keep.append(blk); continue
        rebel = "sub_faction" in head or fac == "slave"
        if fac in MOVES.get("drop_named", []) and "leader" not in head and "heir" not in head:
            rebel = True   # dropped like a rebel army (e.g. beastmen warbands in land the horde loses)
        dest = None
        if not rebel and fac in MOVES.get("relocate", {}):
            lst = MOVES["relocate"][fac]
            k = reloc_count.get(fac, 0)
            dest = lst[0] if "leader" in head else lst[min(k, len(lst) - 1) if k < len(lst) else k % len(lst)]
            reloc_count[fac] = k + 1
        elif not rebel and "named character" in head and owned_after.get(fac):
            dest = min(owned_after[fac], key=lambda s: (sett_tile[s][0] - x) ** 2 + (sett_tile[s][1] - y) ** 2)
        if dest is None:
            log.append(f"  removed {fac} {nm} at ({x},{y}) in {prov2sett[p]} (now {owner_after[p]})")
            if sett_tile.get(prov2sett[p]) == (x, y):   # the settlement's garrison: keep what the new owner can field
                nf = owner_after[p]
                keep_u = [re.split(r"\s{2,}|	", l.strip())[1] for l in blk if l.strip().startswith("unit")]
                keep_u = [u for u in keep_u if nf in own.get(u, set())]
                if keep_u:
                    removed_garrisons[prov2sett[p]] = keep_u
            occupied.discard((x, y)); continue
        occupied.discard((x, y))
        nx, ny = free_tile(dest, "leader" in head or "heir" in head)
        blk = [XY.sub(f"x {nx}, y {ny}", head, count=1)] + blk[1:]
        log.append(f"  moved {fac} {nm} ({x},{y}) {prov2sett[p]} -> ({nx},{ny}) {dest}")
        keep.append(blk)
    d["chars"] = keep

# ---------------------------------------------------------------- 3. headers, upgrades, units, spawns, family
for fac, h in MOVES.get("headers", {}).items():
    hd = S[fac]["head"]
    hd[:] = [l for l in hd if (l.split() or [""])[0] not in h.get("drop", [])]
    for k, v in h.get("set", {}).items():
        for i, l in enumerate(hd):
            if (l.split() or [""])[0] == k:
                hd[i] = re.sub(r"^(\S+\s+).*$", lambda m: m.group(1) + v, l); break
        else:
            hd.insert(2, f"{k}\t{v}")
    log.append(f"header {fac}: {h}")
for sett, u in MOVES.get("upgrade", {}).items():
    prov = sett2prov[sett]
    for fac, d in secs:
        for item in d["setts"]:
            if item[0] != prov:
                continue
            blk = item[1]
            if u.get("castle"):
                blk[0] = "settlement castle"
            out, skip, depth = [], False, 0
            for l in blk[:-1]:
                if re.match(r"^\s*building\s*$", l):
                    skip = True; depth = 0; continue
                if skip:
                    depth += l.count("{") - l.count("}")
                    if "}" in l and depth <= 0:
                        skip = False
                    continue
                if re.match(r"^\s*level\s", l):
                    l = f"\tlevel {u['level']}"
                if re.match(r"^\s*population\s", l) and "pop" in u:
                    l = f"\tpopulation {u['pop']}"
                out.append(l)
            for b in u["buildings"]:
                out += ["\tbuilding", "\t{", f"\t\ttype {b}", "\t}"]
            item[1] = out + [blk[-1]]
            log.append(f"upgrade {sett}: {u['level']}, {len(u['buildings'])} buildings")


def unit_lines(fac, units, who):
    out = []
    for u in units:
        if fac not in own.get(u, set()):
            log.append(f"  !! {who}: {u} is not ownable by {fac} - dropped"); continue
        out.append(f"unit\t\t{u}\t\t\t\texp 1 armour 0 weapon_lvl 0")
    return out


for key, units in MOVES.get("add_units", {}).items():
    fac, nm = key.split(":")
    for blk in S[fac]["chars"]:
        if blk[0].split("\t", 1)[1].startswith(nm + ","):
            have = [re.split(r"\t+", l.strip())[1] for l in blk if l.startswith("unit")]
            if all(have.count(u) >= units.count(u) for u in set(units)):
                log.append(f"add_units {key}: already applied"); break
            last = max(i for i, l in enumerate(blk) if l.startswith("unit"))
            if sum(1 for l in blk if l.startswith("unit")) >= 20:
                log.append(f"add_units {key}: army already full"); break
            add = unit_lines(fac, units, key)[:20 - sum(1 for l in blk if l.startswith("unit"))]
            blk[last + 1:last + 1] = add
            log.append(f"add_units {key}: +{len(add)}")
            break
existing_names = {fac: {b[0].split("\t", 1)[1].split(",")[0].strip() for b in d["chars"]} for fac, d in secs}
for sp in MOVES.get("spawn", []):
    fac = sp["faction"]; nm = sp["line"].split(",")[0].strip()
    if nm in existing_names.get(fac, set()):
        log.append(f"spawn {fac} {nm}: already there"); continue
    first = all(XY.search(b[0]) is None or (int(XY.search(b[0]).group(1)), int(XY.search(b[0]).group(2))) != sett_tile[sp["at"]] for b in S[fac]["chars"])
    x, y = free_tile(sp["at"], first)
    blk = [f"character\t{sp['line']}, x {x}, y {y}", f"traits {sp['traits']}", "army"] + unit_lines(fac, sp["units"], nm) + [""]
    S[fac]["chars"].append(blk)
    log.append(f"spawn {fac} {nm} at {sp['at']} ({x},{y}), {len(blk) - 4} units")
for fac, fam in MOVES.get("family", {}).items():
    tail = S[fac]["tail"]
    rec = f"character_record\t\t{fam['record']}"
    if not any(l.startswith("character_record") and fam["record"].split(",")[0] in l for l in tail):
        tail += [rec, "", f"relative \t{fam['relative']}", ""]
        log.append(f"family {fac}: {fam['relative']}")

# ---------------------------------------------------------------- write
out = list(pre)
for fac, d in secs:
    out += d["head"]
    for name, blk in d["setts"]:
        out += blk
    for blk in d["chars"]:
        out += blk
        if blk[-1].strip():
            out.append("")
    out += d["tail"]
out += post
print("\n".join(log))
print(f"{len(changed)} settlements change owner; {sum(1 for l in log if 'moved' in l)} characters moved, {sum(1 for l in log if 'removed' in l)} removed")
if APPLY:
    open(STRAT, "wb").write(NL.join(out).encode("latin-1"))
    if removed_garrisons:
        json.dump(removed_garrisons, open(os.path.join(MOD, "_session_tools", "removed_garrisons.json"), "w"), indent=0)
        print(len(removed_garrisons), "removed garrisons kept for the new owners -> _session_tools/removed_garrisons.json")
    print("written", STRAT)
else:
    print("dry run; pass --apply to write")
