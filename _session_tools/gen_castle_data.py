"""Static facts for the secondary castles (2026-11-26; docs/features/2026-11-26-secondary-castles-design.md).
usage: python gen_castle_data.py [--check | --apply]
    (run `python province_terrain.py castle_terrain.json` and
     `python castle_sites.py ../docs/castle_sites_preview --nations` first when the map changed)

Writes script/ss63/castle_data.nut:
  prov     = { "<Province>": { main, name (English), zone ("undead" | "forest" | null), start (descr_strat owner),
                               capital (realm-region capital), home ([garrison units of the main town at the start]),
                               nation (realm region has a regional nation: the only provinces that grow a castle by
                               themselves, 2026-11-27), site ([x, y] castle tile from castle_sites.py, or null) } }
  garrison = { "<faction>": [units] }   regular foot/horse units the faction fields at the start (descr_strat armies,
                                         start garrisons, arrival stacks), most common first; never a general, ship,
                                         siege or animal unit; at least 8 entries (repeated when the faction has fewer)
The zone rule is rehome_plan.py's: undead realms or desert (outside the old-world north), else forest, else none.
"""
import collections, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rehome_plan import UNDEAD_REALMS, FOREST_MIN, DESERT_MIN, RING_MIN

MOD = os.path.dirname(HERE)
SS = os.path.join(MOD, "script", "ss63")
SITES = os.path.join(MOD, "docs", "castle_sites_preview", "sites.json")
OUT = os.path.join(SS, "castle_data.nut")
STRAT = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
EDU = os.path.join(MOD, "data", "export_descr_unit.txt")
rd = lambda p: open(p, encoding="utf-8", errors="replace").read()


def zone_of(v):
    # one rule with refill_plan.py (2026-12-03): the rehome rule, and east of the Anduin any fitting land is undead
    from me_sides import zone_for
    return zone_for(v)


def edu_units():
    """lower-case type -> (Type as written, ok as a garrison unit, owners)"""
    out = {}
    for blk in re.split(r"\r?\n(?=type\s)", rd(EDU)):
        m = re.match(r"type\s+(.*?)\s*$", blk.split("\n")[0])
        if not m:
            continue
        name = m.group(1).strip()
        cat = (re.search(r"(?m)^category\s+(\S+)", blk) or [None, ""])[1]
        attrs = (re.search(r"(?m)^attributes\s+([^\r\n]*)", blk) or [None, ""])[1]
        own = [x.strip() for x in (re.search(r"(?m)^ownership\s+([^\r\n;]*)", blk) or [None, ""])[1].split(",") if x.strip()]
        ok = cat in ("infantry", "cavalry", "monster") and "general_unit" not in attrs and not re.search(r"(?i)bodyguard|general|\bbg\b", name)
        out[name.lower()] = (name, ok, own)
    return out


STATS = {}


def stat_score(unit):
    """attack + charge + armour + defence + morale (cw_tiers' combined score)"""
    if not STATS:
        for blk in re.split(r"\r?\n(?=type\s)", rd(EDU)):
            m = re.match(r"type\s+(.*?)\s*$", blk.split("\n")[0])
            if not m:
                continue
            num = lambda key, n: [int(x) for x in re.findall(r"-?\d+", (re.search(r"(?m)^%s\s+([^\r\n;]*)" % key, blk) or [0, ""])[1])[:n]]
            p, a, mo = num("stat_pri", 2), num("stat_pri_armour", 2), num("stat_mental", 1)
            STATS[m.group(1).lower()] = sum(p) + sum(a) + sum(mo)
    return STATS.get(unit.lower(), 0)


def nut_table(path, pat):
    return re.findall(pat, rd(path))


def main(mode):
    T = json.load(open(os.path.join(HERE, "castle_terrain.json")))
    if not os.path.exists(SITES):
        print("run castle_sites.py docs/castle_sites_preview --nations first")
        return 1
    sites = json.load(open(SITES))
    eng = dict(nut_table(os.path.join(SS, "settlement_text_data.nut"), r'"([^"]+)" : "([^"]*)"'))
    capitals = set(nut_table(os.path.join(SS, "realm_data.nut"), r'capital = "([^"]+)"'))
    sg_text = rd(os.path.join(SS, "start_garrison_data.nut"))
    start_g = {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in re.finditer(r'(?m)^\s*"([^"]+)" : \[([^\]]*)\]', sg_text)}
    U = edu_units()

    # faction -> Counter of units fielded at the start
    fielded = collections.defaultdict(collections.Counter)
    fac = None
    for l in rd(STRAT).splitlines():
        m = re.match(r"^faction\s+([A-Za-z_]+)", l)
        if m:
            fac = m.group(1)
            continue
        m = re.match(r"^\s*unit\s+(.+?)\s+exp\s", l)
        if m and fac:
            fielded[fac][re.sub(r"\s+", " ", m.group(1)).strip()] += 1
    for p, v in T.items():
        for u in start_g.get(v["settlement"], []):
            fielded[v["owner"]][u] += 1
    arr = rd(os.path.join(SS, "arrivals_data.nut"))
    for m in re.finditer(r"(?ms)^    ([a-z_]+) = \{(.*?)^    \}", arr):
        st = re.search(r"(?s)stacks = \[(.*?)\n        \]", m.group(2))
        if st:
            for u in re.findall(r'"([^"]+)"', st.group(1)):
                fielded[m.group(1)][u] += 1

    # a faction that fields nothing at the start (dormant arrivers such as rhudaur): its own EDB recruit lines, the
    # ungated ones (no ESC_* escalation counter) first, then by how many buildings offer them (2026-11-26)
    edb = open(os.path.join(MOD, "data", "export_descr_buildings.txt"), encoding="latin-1").read()
    facs = re.findall(r"(?m)^faction\s+([a-z_]+)", rd(os.path.join(MOD, "data", "descr_sm_factions.txt")))
    in_campaign = set(re.findall(r"(?m)^faction	(\w+),", rd(STRAT)))   # a dormant slot (papal_states since 2026-12-04) gets no list
    for f in facs:
        if f in fielded or f == "commonwealth" or f not in in_campaign:
            continue
        score = collections.Counter()
        for m in re.finditer(r'recruit_pool\s+"([^"]+)"([^\r\n]*)', edb):
            if re.search(r"factions\s*\{[^}]*\b" + f + r"\b", m.group(2)):
                score[m.group(1)] += 1000 if "event_counter ESC_" not in m.group(2) else 1
        for u, n in score.items():   # weakest first by combined stats (cw_tiers' measure, never price)
            fielded[f][u] = (100000 if n >= 1000 else 0) + (500 - stat_score(u))
        print(f"  {f}: no starting army; {len(score)} units from its own recruit lines")

    garrison, problems = {}, []
    for f, cnt in sorted(fielded.items()):
        if f == "commonwealth":
            continue
        units = []
        for u, _n in cnt.most_common():
            e = U.get(u.lower())
            if e is None:
                problems.append(f"{f}: unknown unit {u}")
                continue
            if e[1] and (f in e[2] or f == "slave"):
                units.append(e[0])
        if not units:
            problems.append(f"{f}: no garrison unit")
            continue
        while len(units) < 8:
            units = units + units
        garrison[f] = units[:12]

    prov = {}
    for p, v in sorted(T.items()):
        s = v["settlement"]
        loc = [U[u.lower()][0] for u in start_g.get(s, []) if u.lower() in U and U[u.lower()][1]]
        prov[p] = dict(main=s, name=eng.get(s, s.replace("_", " ")), zone=zone_of(v), start=v["owner"],
                       capital=p in capitals, home=loc, nation=p in sites, site=sites.get(p, {}).get("site"))

    z = collections.Counter(x["zone"] for x in prov.values())
    missing_sites = [p for p in sites if p not in prov]
    if missing_sites:
        print("  ! sites.json provinces unknown here:", missing_sites[:10])
    print(f"{sum(x['nation'] for x in prov.values())} nation provinces with sites")
    print(f"{len(prov)} provinces; zones {dict(z)}; capitals {sum(x['capital'] for x in prov.values())}; "
          f"garrison lists {len(garrison)}: {sorted(garrison)}")
    for x in problems[:40]:
        print("  !", x)
    missing_eng = [p for p, x in prov.items() if x["main"] not in eng]
    print(f"  no English text: {len(missing_eng)} {missing_eng[:10]}")
    bad = []
    if len(prov) < 700:
        bad.append("too few provinces")
    for f in ("hell", "undead", "forest", "slave"):
        if f not in garrison:
            bad.append(f"no garrison list for {f}")
    if mode == "--check":
        print("CHECK", "FAIL " + "; ".join(bad) if bad else "OK")
        return 1 if bad else 0
    if bad:
        print("refusing to write:", bad)
        return 1

    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    lst = lambda xs: "[" + ", ".join(q(x) for x in xs) + "]"
    lines = ["// GENERATED by _session_tools/gen_castle_data.py (2026-11-26) - do not edit by hand.",
             "// Static facts for ss63/castles.nut: per province the main town, its English name, the dark zone",
             "// (rehome rule), the descr_strat owner, realm-capital flag and the main town's start garrison; per faction",
             "// a garrison unit list (most fielded first). nation/site (2026-11-27): castles rise only in nation provinces, at",
             "// the site castle_sites.py found (docs/castle_sites_preview).", "return {", "  prov = {"]
    for p, x in prov.items():
        zz = "null" if x["zone"] is None else q(x["zone"])
        lines.append(f"    {q(p)} : {{ main = {q(x['main'])}, name = {q(x['name'])}, zone = {zz}, start = {q(x['start'])}, "
                     f"capital = {'true' if x['capital'] else 'false'}, home = {lst(x['home'])}, "
                     f"nation = {'true' if x['nation'] else 'false'}, "
                     f"site = {'null' if x['site'] is None else '[%d, %d]' % tuple(x['site'])} }}")
    lines.append("  }")
    lines.append("  garrison = {")
    for f, us in garrison.items():
        lines.append(f"    {f} = {lst(us)}")
    lines += ["  }", "}", ""]
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "--check"))
