"""ME plan 4, Task 4: start the factions on the Middle-earth map (design Part B start column, 2026-11-24).
- PLACEMENT: the 7 landed new factions + the Adunaim (moved to the Dol Amroth area) take their provinces: each settlement
  block moves from its holder's descr_strat section to the faction's (capital first), faction_creator = the faction,
  buildings rebuilt for the new owner (settlement_presets.presets);
- leftover(): Middle-earth land by the map-wide rule (desert realms -> undead, forest realms -> forest/beastmen);
- characters: a leader and an heir at the capital and one general in each of the next two provinces, inside their
  settlements; armies of the faction's own recruitable units (general unit + militia + professional, tiers by stats
  within the faction); a wife record and a relative line for the leader;
- dead_until_resurrected off for the landed factions, on for the landless Rhudaur and Hell Host (plan 3 arrivals);
- the Adunaim turn-280 surge (campaign_script) spawns on land around its new capital.
usage: python place_factions.py [--dry]      backup: data/_backup_me_map_2026-11-24/placement/"""
import os, re, sys, json, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "me_build")]
import worldlib as wl
from worldlib import is_, SETTLE

MOD = os.path.abspath(os.path.join(HERE, "..", ".."))
SD = os.path.join(MOD, "data")
BASE = os.path.join(SD, "world", "maps", "base")
CAMP = os.path.join(SD, "world", "maps", "campaign", "imperial_campaign")
STRAT, SCRIPT = os.path.join(CAMP, "descr_strat.txt"), os.path.join(CAMP, "campaign_script.txt")
BACKUP = os.path.join(SD, "_backup_me_map_2026-11-24", "placement")
DRAFT = os.path.join(MOD, "docs", "features", "2026-11-24-middle-earth-realms-draft.md")
STAGE_PROVS = os.path.join(HERE, "me_stage", "me_provinces.json")
rd = lambda p: open(p, "rb").read().decode("latin-1")
P = lambda *n: [x + "_Province" for x in n]
PLACEMENT = {
    "lindon": P("Udun", "Morgai", "Morgul_Vale", "Gorgoroth", "Gorgoroth_South", "East_Gorgoroth"),
    "noldor": P("Bree", "Evendim", "Lake_Evendim", "Arthedain", "Arthedain_Rammas", "Far_Arthedain"),
    "scros": P("Ered_Luin", "Nan_i_Naugrim", "Lune_North", "Lune_land", "South_Ered_Luin"),
    "duergar": P("Logathavuld", "Near_Rhun", "Forochel"),            # capital: the Logathavuld mountains
    "dunland": P("Dunland", "Dunland_Hills", "Duneard"),
    "variags": None,                                                 # the staged 'variags_steppe' group (17)
    "anduin": P("Anduin_Vale", "Lower_Anduin_Vale", "Gladden_Fields", "Lowest_Anduin_Vale", "West_Anduin",
                "Central_Vale", "West_Mirkwood", "Woodsmen"),
    "adunaim": P("Belfalas", "Methrast", "Tarnost", "Lamedon", "Ethring"),
}
LEFTOVER_REALMS = {"undead": ["Near Harad", "Far Harad", "Khand", "Brown Lands"],      # desert (design Part F)
                   "forest": ["Northern Mirkwood", "Southern Mirkwood"]}               # forest; no Old Forest / Fangorn province
LANDLESS = ("rhudaur", "hell")
_c = {}


def _init():
    if "variags" not in _c:
        provs = json.load(open(STAGE_PROVS, encoding="utf-8"))
        steppe = sorted((e for e in provs if e["group"] == "variags_steppe"), key=lambda e: (-e["game_xy"][1], e["game_xy"][0]))
        PLACEMENT["variags"] = [e["prov"] for e in steppe]
        _c["variags"] = True
        _c["stage"] = {e["prov"]: e for e in provs}


_init()


def sections(t):
    """{faction: its section text} (from its 'faction<TAB>name' line to the next)."""
    out = {}
    parts = re.split(r"(?m)^(?=faction\t)", t)
    for p in parts:
        m = re.match(r"faction\t(\w+)", p)
        if m:
            out[m.group(1)] = p
    return out


def _norm(s):
    return re.sub(r"[^a-z]", "", s.lower())


def leftover():
    t = open(DRAFT, encoding="utf-8").read()
    rows = {r[0]: [x.strip() for x in r[1].split(",")] for r in re.findall(r"(?m)^\| ([^|]+?) \| ([^|]+?) \| \d+ \|$", t)}
    idx = {}
    for e in _c["stage"].values():
        for k in (e["prov"].replace("_Province", ""), e["disp"], e["sett"]):
            idx.setdefault(_norm(k), e["prov"])
    placed = {p for v in PLACEMENT.values() for p in v}
    out = {}
    for fac, realms in LEFTOVER_REALMS.items():
        out[fac] = [idx[_norm(n)] for r in realms for n in rows[r] if _norm(n) in idx and idx[_norm(n)] not in placed]
    return out


def _world():
    if "W" not in _c:
        import shift_scripts as sh
        W = wl.World(BASE)
        col2prov = sh._region_colours(BASE)
        _c["W"], _c["col2prov"] = W, col2prov
    return _c["W"], _c["col2prov"]


def settlement_tiles():
    """{province: (x, game_y)} of every settlement."""
    W, col2prov = _world()
    return {col2prov[c]: (x, W.TH - 1 - y) for c, (y, x) in W.sett_of().items() if c in col2prov}


def passable_tiles(provs):
    """{(x, game_y)} passable land tiles of the given provinces (settlement pixels excluded)."""
    W, col2prov = _world()
    want = {c for c, p in col2prov.items() if p in set(provs)}
    land, imp = W.tile_land(), W.imp_tiles()
    out = set()
    for c in want:
        ys, xs = np.where(is_(W.reg, c) & land & ~imp)
        out |= {(int(x), int(W.TH - 1 - y)) for y, x in zip(ys, xs)}
    return out


def roster(fac):
    """{'general': type, 'militia': [...], 'prof': [...]} of the faction's own recruitable land units."""
    import look_battles as lb, me_stats as ms, engine_rules as er
    from ep_common import edu_stats
    own, B = lb.ownership(), lb._blocks()
    edb = rd(os.path.join(SD, "export_descr_buildings.txt"))
    recruit = {m.group(1) for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\r\n]*factions\s*\{[^}]*\b' + fac + r'\b', edb)}
    st, el = edu_stats(), er.elephant_mounts()
    hp1 = lambda b: (re.search(r"(?m)^stat_health[ \t]+(\d+)", b) or [0, "1"])[1] == "1"       # no trolls / beasts
    land = [t for t, o in own.items() if fac in o and t in recruit and t in st and hp1(B[t])
            and re.search(r"(?m)^category[ \t]+(infantry|cavalry)", B[t])
            and (re.search(r"(?m)^mount[ \t]+([^;\r\n]+)", B[t]) or [0, ""])[1].strip().lower() not in el]
    gen = [t for t, o in own.items() if o[:1] == [fac] and "general_unit" in (re.search(r"(?m)^attributes[ \t]+([^;\r\n]*)", B[t]) or [0, ""])[1]]
    peers = [st[t] for t in land]
    tiers = {t: ms.tier_of(st[t], peers) for t in land}
    missile = lambda t: bool(re.search(r"(?m)^stat_pri[ \t]+\d+\s*,\s*\d+\s*,\s*(?!no\b)\w", B[t]))

    def by(k):                                         # melee and missile alternate, weakest first within each
        ts = sorted((t for t in land if tiers[t] == k and t not in gen), key=lambda t: ms.score(st[t]))
        a, b = [t for t in ts if not missile(t)], [t for t in ts if missile(t)]
        return [x for pair in zip(a, b) for x in pair] + a[len(b):] + b[len(a):]
    mil, prof = by("militia"), by("prof")
    return {"general": (gen or sorted(land, key=lambda t: -ms.score(st[t])))[0], "militia": mil or prof, "prof": prof or mil}


def names(fac):
    t = rd(os.path.join(SD, "descr_names.txt"))
    blk = next(p for p in re.split(r"(?m)^(?=faction:\s*\S+)", t) if re.match(rf"faction:\s*{fac}\s*$", p.split("\n")[0].strip()))
    out, cur = {"characters": [], "women": []}, None
    for l in blk.split("\n")[1:]:
        s = l.strip()
        if not s or s.startswith(";"):
            continue
        if s in ("characters", "surnames", "women"):
            cur = s
            continue
        if cur in out:
            out[cur].append(s)
    return out


def _army(r, n_mil, n_prof):
    pick = lambda lst, n: [lst[i % len(lst)] for i in range(n)] if lst else []
    units = [(r["general"], 1)] + [(u, 0) for u in pick(r["militia"], n_mil)] + [(u, 0) for u in pick(r["prof"], n_prof)]
    return ["army"] + [f"unit\t\t{u}\t\t\t\texp {e} armour 0 weapon_lvl 0" for u, e in units]


def characters(fac, provs, tiles, nm):
    r = roster(fac)
    men = nm["characters"]
    leader, heir, g1, g2 = men[0], men[1], men[2], men[3]
    wife = (nm["women"] or ["Wife"])[0]
    # one army per settlement: the engine cannot place a second army in a settlement ('trying to place an army')
    cap, hx = tiles[provs[0]], tiles[provs[1]]
    L = [f"character\t{leader}, named character, male, leader, age 45, x {cap[0]}, y {cap[1]} ",
         "traits LoyaltyStarter 1 , Factionleader 1 , GoodCommander 2", *_army(r, 5, 4), "",
         f"character\t{heir}, named character, male, heir, age 22, x {hx[0]}, y {hx[1]} ",
         "traits LoyaltyStarter 1 , Factionheir 1 , GoodCommander 1", *_army(r, 3, 3), ""]
    for name, p in zip((g1, g2), provs[2:4]):
        x, y = tiles[p]
        L += [f"character\t{name}, named character, male, age 34, x {x}, y {y} ",
              "traits LoyaltyStarter 1 , GoodCommander 1", *_army(r, 3, 3), ""]
    L += [f"character_record\t\t{wife}, \tfemale, age 42, alive, never_a_leader", "",
          f"relative \t{leader},\t{wife},\t{heir},\tend", ""]
    return L


def _blocks_by_region(t):
    """{region: (start, end)} of every settlement block (from 'settlement' to its closing '}' at column 0)."""
    out = {}
    for m in re.finditer(r"(?m)^settlement[^\n]*\n\{\n", t):
        end = t.index("\n}\n", m.end()) + 3
        r = re.search(r"(?m)^\s*region\s+(\S+)", t[m.start():end])
        out[r.group(1)] = (m.start(), end)
    return out


def _rebuild(block, fac, prov):
    import settlement_presets as spz
    castle = block.startswith("settlement castle")
    level = re.search(r"(?m)^\s*level\s+(\S+)", block).group(1)
    port = bool(_c["stage"].get(prov, {}).get("port"))
    head = block[:block.index("\tbuilding")] if "\tbuilding" in block else block[:-2]
    head = re.sub(r"(?m)^(\s*faction_creator\s+)\S+", lambda m: m.group(1) + fac, head)
    blds = "".join(f"\tbuilding\n\t{{\n\t\ttype {b}\n\t}}\n" for b in spz.presets(castle, level, fac, port))
    return head + blds + "}\n"


def adunaim_surge_coords(text=None):
    t = text or rd(SCRIPT)
    m = re.search(r"(?ms)^monitor_event[^\n]*\n(?:(?!^end_monitor).)*?I_TurnNumber = 280(?:(?!^end_monitor).)*?faction adunaim.*?^end_monitor", t)
    return [(int(a), int(b)) for a, b in re.findall(r"x (\d+), y (\d+)", m.group(0))] if m else []


def apply(dry):
    t = rd(STRAT)
    tiles = settlement_tiles()
    target = dict(PLACEMENT)
    for fac, provs in leftover().items():
        target[fac] = target.get(fac, []) + provs
    blocks = _blocks_by_region(t)
    missing = [p for v in target.values() for p in v if p not in blocks]
    if missing:
        raise SystemExit(f"no settlement block for {missing[:5]}")
    moved = {}
    for fac, provs in target.items():
        for p in provs:
            s, e = blocks[p]
            moved[p] = (fac, _rebuild(t[s:e], fac, p))
    for s, e in sorted((blocks[p] for p in moved), reverse=True):          # cut them out, bottom-up
        t = t[:s] + t[e:]
    secs = sections(t)
    for fac in list(PLACEMENT) + list(LANDLESS) + list(LEFTOVER_REALMS):
        sec = secs[fac]
        new = sec
        if fac in PLACEMENT:
            new = re.sub(r"(?m)^dead_until_resurrected[ \t]*\n", "", new)
        if fac in LANDLESS and not re.search(r"(?m)^dead_until_resurrected", new):
            new = re.sub(r"(?m)^(ai_label[^\n]*\n)", lambda m: m.group(1) + "dead_until_resurrected\n", new, count=1)
        sett = "".join(blk for p, (f, blk) in moved.items() if f == fac and p == (PLACEMENT.get(fac) or [None])[0]) + \
               "".join(blk for p, (f, blk) in moved.items() if f == fac and p != (PLACEMENT.get(fac) or [None])[0])
        if sett:
            new = re.sub(r"(?m)^(denari_kings_purse[^\n]*\n)", lambda m: m.group(1) + sett, new, count=1)
        if fac in PLACEMENT:
            new = new.rstrip("\n") + "\n\n" + "\n".join(characters(fac, PLACEMENT[fac], tiles, names(fac))) + "\n\n"
        t = t.replace(sec, new, 1)
    # the Adunaim turn-280 surge: around its new capital
    sc = rd(SCRIPT)
    m = re.search(r"(?ms)^monitor_event[^\n]*\n(?:(?!^end_monitor).)*?I_TurnNumber = 280(?:(?!^end_monitor).)*?faction adunaim.*?^end_monitor", sc)
    cap = tiles[PLACEMENT["adunaim"][0]]
    land = sorted(passable_tiles(PLACEMENT["adunaim"][:1]), key=lambda p: (abs(p[0] - cap[0]) + abs(p[1] - cap[1]), p))
    it = iter(land[1::3])                                                  # spread out, never the settlement pixel
    blk = re.sub(r"x \d+, y \d+", lambda _m: "x {}, y {}".format(*next(it)), m.group(0))
    sc = sc.replace(m.group(0), blk, 1)
    for fac, provs in target.items():
        print(f"{fac:9} {len(provs):3} provinces, capital {provs[0]} {tiles.get(provs[0])}")
    if dry:
        return
    os.makedirs(BACKUP, exist_ok=True)
    for p in (STRAT, SCRIPT):
        bk = os.path.join(BACKUP, os.path.basename(p))
        if not os.path.exists(bk):
            shutil.copy2(p, bk)
    open(STRAT, "wb").write(t.encode("latin-1"))
    open(SCRIPT, "wb").write(sc.encode("latin-1"))
    print("written")


if __name__ == "__main__":
    apply("--dry" in sys.argv)
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
