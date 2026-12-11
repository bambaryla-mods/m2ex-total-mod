"""Starting garrisons for settlements that changed hands in the rehome pass (2026-11-13).
Rewrites start_garrison_overrides.json entries, then run gen_start_garrisons.py.

  undead  : near a coast -> pirate skeletons (Wreck*), else near desert -> tomb kings (Tomb*), else normal skeletons;
            size by settlement level (undead_garrison() is also used for the surge stacks)
  forest  : beastmen herds (an ownable existing list is kept)
  slave   : the old list if rebels can field it (or the beastmen garrison of a removed warband), else the default
  others  : the 3 cheapest regular units of the faction's own starting stacks
usage: python rehome_garrisons.py [--apply]
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
T = json.load(open(os.path.join(HERE, "province_terrain.json")))
BYS = {v["settlement"]: v for v in T.values()}
SIZE = {"village": 3, "town": 4, "large_town": 5, "city": 6, "large_city": 7, "huge_city": 8}
COAST_MAX = 4.0
DESERT_REALMS = {"Morocco", "Maghreb", "Ifriqiya", "Tripolitania", "Egypt", "Hejaz", "Al-Hasa", "Syria", "Judea", "Nabataea",
                 "Mesopotamia", "Jazira", "Fars", "Sistan", "Sindh", "Rajputana", "Oasisamerica", "Khorasan", "Media"}
UNDEAD = {
    "pirate": ["Wreck Men o Bones", "Wreck Zombie Pistoleers", "Wreck Men o Bones", "Wreck Zombie Gunners", "Wreck Zombie Firewater Mob",
               "Wreck Deck Gunners", "Wreck Men o Bones", "Wreck Zombie Gunners"],
    "tomb": ["Tomb Skeleton Spearmen", "Tomb Skeleton Warriors", "Tomb Skeleton Archers", "Tomb Skeleton Horsemen", "Tomb Skeleton Spearmen",
             "Tomb Guard", "Tomb Skeleton Archers", "Tomb Scorpion Legion"],
    "normal": ["Undead Skeleton Spearmen", "Undead Skeleton Warriors", "Undead Zombies", "Undead Skeleton Spearmen", "Undead Crypt Ghouls",
               "Undead Grave Guard Greatswords", "Undead Black Knights", "Undead Skeleton Warriors"],
}
BEAST = ["Gor Herd", "Ungor Spearmen", "Ungor Raiders", "Gor Shieldbearers", "Ungor Herd", "Bestigor Herd", "Gor Herd", "Centigors"]


def undead_kind(sett):
    v = BYS[sett]
    if v["coast"] <= COAST_MAX:
        return "pirate"
    if v["realm"] in DESERT_REALMS or v["desert"] >= 0.15 or v["ring_desert"] >= 0.2:
        return "tomb"
    return "normal"


def undead_garrison(sett, n):
    return UNDEAD[undead_kind(sett)][:n]


def main():
    strat = open(os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt"), encoding="latin-1").read()
    level, owner, fac = {}, {}, None
    blk_level = None
    for l in strat.split("\n"):
        m = re.match(r"faction\s+(\w+),", l)
        if m:
            fac = m.group(1)
        m = re.match(r"\s*level\s+(\w+)", l)
        if m:
            blk_level = m.group(1)
        m = re.match(r"\s+region\s+(\S+)_Province", l)
        if m:
            level[m.group(1)] = blk_level; owner[m.group(1)] = fac
    edu = open(os.path.join(MOD, "data", "export_descr_unit.txt"), encoding="cp1252", errors="replace").read()
    own, cost, ok = {}, {}, {}
    for m in re.finditer(r"(?ms)^type\s+(.+?)\s*\n(.*?)(?=^type\s|\Z)", edu):
        n, b = m.group(1).strip(), m.group(2)
        o = re.search(r"(?m)^ownership\s+(.*)", b)
        own[n] = {x.strip() for x in o.group(1).split(",")} if o else set()
        c = re.search(r"(?m)^stat_cost\s+\d+\s*,\s*(\d+)", b)
        cost[n] = int(c.group(1)) if c else 9999
        cat = (re.search(r"(?m)^category\s+(\S+)", b) or [None, ""])[1]
        attrs = (re.search(r"(?m)^attributes\s+(.*)$", b) or [None, ""])[1]
        ok[n] = cat in ("infantry", "cavalry") and "general_unit" not in attrs and not re.search(r"(?i)bodyguard|guard bg|general", n)
    spec = json.load(open(os.path.join(HERE, next((a for a in sys.argv[1:] if a.endswith(".json")), "faction_moves_rehome.json"))))
    removed = json.load(open(os.path.join(HERE, "removed_garrisons.json"))) if os.path.exists(os.path.join(HERE, "removed_garrisons.json")) else {}
    stacks = {}
    for sp in spec.get("spawn", []):
        stacks.setdefault(sp["faction"], []).extend(sp["units"])
    for f in set(spec["owners"].values()) | {"goblins", "harad", "alpenluin"}:   # moved factions: their existing armies
        stacks.setdefault(f, [])
    for m in re.finditer(r"(?ms)^faction\s+(\w+),.*?(?=^faction\s|\Z)", strat):
        f = m.group(1)
        if f in stacks and not stacks[f]:
            stacks[f] = [x.strip() for x in re.findall(r"(?m)^unit\s+(.+?)\s+exp\b", m.group(0))]
    path = os.path.join(HERE, "start_garrison_overrides.json")
    ovr = json.load(open(path, encoding="utf-8"))
    log = []
    for sett, nf in spec["owners"].items():
        n = SIZE.get(level.get(sett), 3)
        old = ovr.get(sett)
        if nf == "undead":
            new = undead_garrison(sett, n + 1)
        elif nf == "forest":
            new = old if isinstance(old, list) and all("forest" in own.get(u, ()) for u in old) else BEAST[:n]
        elif nf == "slave":
            if sett in removed:
                new = removed[sett][:max(n, 4)]
            elif isinstance(old, list) and all("slave" in own.get(u, ()) for u in old):
                new = old
            else:
                new = None
        else:
            cands = sorted({u for u in stacks.get(nf, []) if ok.get(u) and nf in own.get(u, ())}, key=lambda u: (cost[u], u))
            new = cands[:3] or None
        if new is None:
            ovr.pop(sett, None)
        else:
            bad = [u for u in new if nf not in own.get(u, ())]
            assert not bad, (sett, nf, bad)
            ovr[sett] = new
        log.append((nf, sett, new))
    # undead garrisons that were already undead (Hormuz) follow the same rule
    for sett, f in owner.items():
        if f == "undead" and sett not in spec["owners"]:
            ovr[sett] = undead_garrison(sett, SIZE.get(level.get(sett), 3) + 1)
    from collections import Counter
    print(Counter((f, undead_kind(s) if f == "undead" else "") for f, s, _ in log))
    for f, s, u in sorted(log):
        if f not in ("forest", "undead"):
            print(f"  {f:10} {s:14} {u}")
    if "--apply" in sys.argv:
        json.dump(ovr, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print("written", path)


if __name__ == "__main__":
    main()
