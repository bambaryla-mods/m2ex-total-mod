"""Starting-building presets per settlement level, validated against the EDB (2026-11-15).
- presets(castle, level, faction, port=False) -> ["chain level", ...]: every building is one the faction (or its
  culture) may build, of a level allowed at that settlement size; if a preset level is not allowed it falls back to
  the highest lower level of the chain that is.
- upgrade CLI: python settlement_presets.py <plan.json> [--apply]
  plan = {"Region_Province": {"level": "city", "pop": 12000}, ...}; existing buildings are kept (the higher level
  of a chain wins), the core building follows the level.
"""
import os, re, sys, json

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDB = os.path.join(MOD, "data", "export_descr_buildings.txt")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
LEVELS = ["village", "town", "large_town", "city", "large_city", "huge_city"]
RANK = {l: i for i, l in enumerate(LEVELS)}

# chain -> [(level, type, factions set, extra requirement text, settlement_min)]
_EDB = None


def edb():
    global _EDB
    if _EDB is None:
        t = open(EDB, encoding="latin-1").read()
        _EDB = {}
        for m in re.finditer(r"(?ms)^building\s+(\w+)\s*$(.*?)(?=^building\s|\Z)", t):
            body = m.group(2)
            heads = list(re.finditer(r"(?m)^\s{4}(\w[\w+]*)\s+(?:(city|castle)\s+)?requires\s+(.*)$", body))
            out = []
            for i, h in enumerate(heads):
                seg = body[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(body)]
                req = h.group(3).strip()
                fm = re.match(r"factions\s*\{([^}]*)\}\s*(.*)", req)
                facs = set(fm.group(1).replace(",", " ").split()) if fm else set()
                extra = fm.group(2).strip() if fm else req
                sm = re.search(r"settlement_min\s+(\w+)", seg)
                out.append((h.group(1), h.group(2), facs, extra, sm.group(1) if sm else "village"))
            _EDB[m.group(1)] = out
    return _EDB


_CULT = None


def culture(fac):
    global _CULT
    if _CULT is None:
        t = open(os.path.join(MOD, "data", "descr_sm_factions.txt"), encoding="latin-1").read()
        _CULT = dict(re.findall(r"(?m)^faction\s+(\w+)[^\n]*\n\s*culture\s+(\w+)", t))
    return _CULT.get(fac)


def allowed(chain, lvl, fac, slevel, castle):
    for name, typ, facs, extra, smin in edb().get(chain, []):
        if name != lvl:
            continue
        # the castle-keep twin rule (secondary castles, 2026-11-27) is no bar to a settlement's own start buildings
        extra = re.sub(r"^and not building_present_min_level castle_keep \w+$", "", extra.strip())
        if (typ and (typ == "castle") != castle) or extra:
            return False
        if not ({fac, culture(fac), "all"} & facs):
            return False
        return RANK.get(smin, 0) <= RANK[slevel]
    return False


def best(chain, want, fac, slevel, castle):
    """want, or the highest lower level of the chain that is allowed"""
    lv = [x[0] for x in edb().get(chain, [])]
    if want not in lv:
        return None
    for l in reversed(lv[:lv.index(want) + 1]):
        if allowed(chain, l, fac, slevel, castle):
            return l
    return None


CORE = {False: dict(town="wooden_pallisade", large_town="wooden_wall", city="stone_wall", large_city="large_stone_wall", huge_city="huge_stone_wall"),
        True: dict(village="motte_and_bailey", town="wooden_castle", large_town="castle", city="fortress", large_city="citadel")}
TOWN = {
    "village": [],
    "town": ["barracks town_watch", "market corn_exchange", "hinterland_roads roads", "hinterland_farms farms", "taverns brothel"],
    "large_town": ["barracks town_guard", "market market", "hinterland_roads roads", "hinterland_farms farms+1", "city_hall town_hall",
                   "smith leather_tanner", "taverns inn", "siege ballista_range"],
    "city": ["barracks city_watch", "market fairground", "hinterland_roads paved_roads", "hinterland_farms farms+2", "city_hall council_chambers",
             "smith blacksmith", "taverns tavern", "siege catapult_range"],
    "large_city": ["barracks militia_drill_square", "market great_market", "hinterland_roads paved_roads", "hinterland_farms farms+3",
                   "city_hall city_hall", "smith armourer", "taverns coaching_house", "siege siege_works"],
    "huge_city": ["barracks army_barracks", "market merchants_quarter", "hinterland_roads paved_roads", "hinterland_farms farms+3",
                  "city_hall mayors_palace", "smith heavy_armourer", "taverns pleasure_palace", "siege siege_works"],
}
CASTLE = {
    "village": [],
    "town": ["castle_barracks garrison_quarters", "equestrian stables", "hinterland_castle_roads c_roads", "missiles bowyer"],
    "large_town": ["castle_barracks drill_square", "equestrian knights_stables", "hinterland_castle_roads c_roads", "missiles practice_range",
                   "castle_smith c_leather_tanner", "castle_siege c_ballista_range", "hinterland_farms farms+1"],
    "city": ["castle_barracks barracks", "equestrian barons_stables", "hinterland_castle_roads c_paved_roads", "missiles archery_range",
             "castle_smith c_blacksmith", "castle_siege c_catapult_range", "hinterland_farms farms+2"],
    "large_city": ["castle_barracks armoury", "equestrian earls_stables", "hinterland_castle_roads c_paved_roads", "missiles marksmans_range",
                   "castle_smith c_armourer", "castle_siege c_siege_works", "hinterland_farms farms+3"],
}
PORT = {False: dict(town="port port", large_town="port port", city="port shipwright", large_city="port dockyard", huge_city="port dockyard"),
        True: dict(town="castle_port c_port", large_town="castle_port c_port", city="castle_port c_shipwright", large_city="castle_port c_dockyard")}
POP = dict(village=700, town=2000, large_town=5000, city=10000, large_city=18000, huge_city=30000)


def presets(castle, level, fac, port=False):
    out = []
    if level in CORE[castle]:
        out.append(("core_castle_building " if castle else "core_building ") + CORE[castle][level])
    want = list((CASTLE if castle else TOWN)[level])
    if port and level in PORT[castle]:
        want.append(PORT[castle][level])
    for b in want:
        ch, lv = b.split()
        got = best(ch, lv, fac, level, castle)
        if got:
            out.append(f"{ch} {got}")
    return out


def merge(old, new):
    """keep the higher level of each chain; old buildings of chains not in new stay"""
    lv = lambda ch: [x[0] for x in edb().get(ch, [])]
    res = {}
    for b in old + new:
        ch, l = b.split()
        if ch not in res or (l in lv(ch) and res[ch] in lv(ch) and lv(ch).index(l) > lv(ch).index(res[ch])):
            res[ch] = l
    return [f"{c} {l}" for c, l in res.items()]


def block_buildings(blds, ind="\t"):
    out = []
    for b in blds:
        out += [f"{ind}building", f"{ind}{{", f"{ind}\ttype {b}", f"{ind}}}"]
    return out


if __name__ == "__main__":
    plan = json.load(open(sys.argv[1], encoding="utf-8"))
    raw = open(STRAT, "rb").read().decode("latin-1"); nl = "\r\n" if "\r\n" in raw else "\n"
    facs = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^faction\s+(\w+)", raw)]
    pieces = []; last = 0
    for m in re.finditer(r"(?ms)^settlement( castle)?\s*\{(.*?)^\}", raw):
        b = m.group(2); reg = re.search(r"region\s+(\w+)", b).group(1)
        if reg not in plan:
            continue
        fac = [n for p, n in facs if p < m.start()][-1]
        castle = bool(m.group(1)); p = plan[reg]; lvl = p["level"]
        old_lvl = re.search(r"level\s+(\w+)", b).group(1)
        if RANK[lvl] < RANK[old_lvl]:
            print(f"  keep {reg}: already {old_lvl} (plan says {lvl}; never downgrade)"); continue
        old = re.findall(r"type\s+(\w+\s+[\w+]+)", b)
        has_port = any(o.split()[0] in ("port", "castle_port") for o in old)
        new = presets(castle, lvl, fac, has_port)
        for x in p.get("extra", []):   # e.g. a temple: validated like the presets
            got = best(x.split()[0], x.split()[1], fac, lvl, castle)
            if got:
                new.append(f"{x.split()[0]} {got}")
        core = "core_castle_building" if castle else "core_building"
        blds = [n for n in new if n.startswith(core)] + [x for x in merge([o for o in old if not o.startswith(core)], [n for n in new if not n.startswith(core)])]
        # old buildings are kept as they were (e.g. Harad's ports, which the EDB would not let Harad build)
        pop = max(int(re.search(r"population\s+(\d+)", b).group(1)), p.get("pop", POP[lvl]))
        hdr = b[:b.index("\tbuilding")] if "\tbuilding" in b else b.rstrip() + nl
        hdr = re.sub(r"level\s+\w+", f"level {lvl}", hdr, 1)
        hdr = re.sub(r"population\s+\d+", f"population {pop}", hdr, 1)
        body = hdr + nl.join(block_buildings(blds)) + nl
        print(f"{fac:7} {'C' if castle else 'T'} {reg:22} {old_lvl}->{lvl} pop {pop}: {', '.join(blds)}")
        pieces.append((m.start(2), m.end(2), body))
    out = raw
    for s, e, body in reversed(pieces):
        out = out[:s] + body + out[e:]
    missing = set(plan) - {re.search(r"region\s+(\w+)", raw[s:e]).group(1) for s, e, _ in pieces}
    if missing:
        print("!! not found:", missing)
    if "--apply" in sys.argv:
        open(STRAT, "wb").write(out.encode("latin-1")); print("written", STRAT)
