"""Faction moves on the satellite map (user list 2026-12-18; plan docs/superpowers/plans/2026-12-18-faction-moves.md).
Every moved faction gets ONE realm region (realm_freeze_world_2026-12-17.nut); the land it leaves goes to the nearest
horde/undead family faction (grown town by town from their settlements); hordes on a target region just lose it.

  python faction_moves.py --build   writes ws_stage/faction_moves.json from ws_stage/pre_moves_descr_strat.txt
                                     (a copy of the installed descr_strat taken on the first build: re-runnable)
                                     KEEP that file: it is the only pre-move start. Deleted after the moves are
                                     installed, the next build copies the moved file, finds nothing to move and
                                     the next run_all.sh silently drops every move
new_provinces.py applies `owner` to NEW and OWNER; world_text.py reads `capital`, `moved` and `home`."""
import os, re, sys, json, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); MOD = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ST = os.path.join(HERE, "ws_stage"); OUT = os.path.join(ST, "faction_moves.json")
SNAP = os.path.join(ST, "pre_moves_descr_strat.txt")
LIVE = os.path.join(MOD, "data", "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
FREEZE = os.path.join(MOD, "_session_tools", "map", "realm_freeze_world_2026-12-17.nut")

HOMES = {  # faction -> realm region id (its capital settlement), or several: the first one has the capital
    "gondor": "Constantinople", "amroth": "Guanabara", "arnor": "Miami", "adunaim": "Anfalas", "noldor": "Ettenmoors",
    "eldar": "Tenochtitlan", "silvan": "Rheims", "galadhrim": "Jerusalem", "rohan": "Cordoba", "dale": "Yerevan",
    "eriador": "Caracas", "thorns": ("Perm", "Jaiksk"), "dominion": "Mapocho", "rhudaur": "Kitchi", "rhun": "Shiraz",
    "variags": "Mistrand", "uruks": "Querandi", "yrch": "Lovelock", "ondonti": "Kurgan", "scros": "Mt_Gundabad",
    "numeriil": "Louisville", "sudmerigo": "Olinda"}          # the two new realms (new_realms, 2026-12-18)
# thorns (user 2026-12-18: "Thorns are supposed to hold the western side of urals as counter to the orcs"): the two regions
# under the wall, with the Ufa Gate and the Embi Gate (lore.md); the Ondonti sit right behind it in Sibir
rids = lambda f: HOMES[f] if isinstance(HOMES[f], tuple) else (HOMES[f],)
ARRIVE = {"europa": "Groningen", "imperium": "Baghdad", "tanarukk": "Riga"}   # arrival homes (land not given at start)
FAMILIES = ["ratswarm", "ratclans", "marshkin", "lizards", "saurians", "forest",
            "undead", "ironbound", "marshknights", "drowned", "cairndead", "deadelves"]
LV = {"village": 0, "town": 1, "large_town": 2, "city": 3, "large_city": 4, "huge_city": 5}


def zone_of(t):
    """landmass of a town: Middle-earth, the Americas or Eurasia (the land bridges must not carry the backfill)"""
    if t["me"]:
        return "me"
    return "americas" if t["x"] < 1190 or (t["y"] > 740 and t["x"] < 1400) else "eurasia"


def regions():
    t = open(FREEZE, encoding="utf-8").read()
    return {m.group(1): [p[:-len("_Province")] for p in re.findall(r'"([^"]+)"', m.group(2))]
            for m in re.finditer(r'\{ id = "([^"]+)", name = "[^"]*", capital = "[^"]*", provinces = \[([^\]]*)\]', t)}


def owners(text):
    own, lev, fac = {}, {}, None
    for blk in re.split(r"(?m)^(?=faction\t|settlement)", text):
        m = re.match(r"faction\t(\w+),", blk)
        if m:
            fac = m.group(1); continue
        m = re.match(r"settlement[^{]*\{\s*level\s+(\w+)\s*region\s+(\S+)_Province", blk)
        if m and fac:
            own[m.group(2)], lev[m.group(2)] = fac, m.group(1)
    return own, lev


def build():
    if not os.path.exists(SNAP):
        shutil.copyfile(LIVE, SNAP); print("snapshot", SNAP)
    own, lev = owners(open(SNAP, encoding="latin-1").read())
    import towns
    own = {p: f for p, f in own.items() if p not in towns.REMOVED}                     # dropped on 2026-12-18, still in the snapshot
    R = regions(); PJ = json.load(open(os.path.join(ST, "places.json")))
    sett = {p[:-len("_Province")]: n for n, p in PJ["prov_of"].items() if n in PJ["towns"]}
    sett.update({n: n for n in PJ["names"] if n not in PJ["prov_of"]})                 # new provinces: X_Province -> X         # province stem -> settlement
    pos = {p: (PJ["towns"][n]["x"], PJ["towns"][n]["y"]) for p, n in sett.items()}
    zone = {p: zone_of(PJ["towns"][n]) for p, n in sett.items()}
    final = dict(own); home = {}
    for f in HOMES:
        want = [s for rid in rids(f) for s in R[rid]]; home[f] = [s for s in want if s in own]
        assert len(home[f]) == len(want), (f, rids(f), set(want) - set(own))
    taken = {s for h in home.values() for s in h}
    assert len(taken) == sum(len(h) for h in home.values()), "two homes share a settlement"
    for f, h in home.items():
        for s in h:
            final[s] = f
    vac = [s for s, f in own.items() if f in HOMES and s not in taken]
    for s in vac:
        final[s] = None
    src = [s for s, f in final.items() if f in FAMILIES]
    d2 = lambda a, b: (pos[a][0] - pos[b][0]) ** 2 + (pos[a][1] - pos[b][1]) ** 2
    best = {s: min((q for q in src if zone[q] == zone[s]), key=lambda q: d2(s, q)) for s in vac}
    while best:                                  # the vacated town nearest to horde land goes first, then grows
        s = min(best, key=lambda v: d2(v, best[v])); final[s] = final[best.pop(s)]
        for v in best:
            if zone[v] == zone[s] and d2(v, s) < d2(v, best[v]):
                best[v] = s
    cap = {}
    for f, h in home.items():                    # largest settlement, the region id on a tie
        cap[f] = max([s for s in h if s in R[rids(f)[0]]], key=lambda s: (LV[lev[s]], s == rids(f)[0]))
    # factions that lost their capital (the first settlement of their section) to a home: largest one left
    first = {}
    for blk in re.split(r"(?m)^(?=faction\t)", open(SNAP, encoding="latin-1").read()):
        m = re.match(r"faction\t(\w+),", blk); r = re.search(r"(?m)^\s*region\s+(\S+)_Province", blk)
        if m and r:
            first[m.group(1)] = r.group(1)
    for f, c in first.items():
        if f not in HOMES and final[c] != f:
            left = [s for s, o in final.items() if o == f]
            cap[f] = max(left, key=lambda s: (LV[lev[s]], -d2(s, c)))
    change = {s: o for s, o in final.items() if o != own[s]}
    S = lambda l: [sett[p] for p in l]
    J = {"owner": {sett[p]: o for p, o in change.items()}, "capital": {f: sett[p] for f, p in cap.items()}, "moved": sorted(HOMES),
         "home": {f: S(h) for f, h in home.items()}, "arrive": {f: S(R[r]) for f, r in ARRIVE.items()}}
    json.dump(J, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    import collections
    gain = collections.Counter(o for s, o in change.items() if s in vac); lose = collections.Counter(own[s] for s in change if own[s] in FAMILIES)
    print(len(change), "settlements change hands;", len(vac), "vacated ->", dict(gain))
    print("hordes losing land to homes:", dict(lose)); print("capitals:", cap)


def load():
    return json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else None


if __name__ == "__main__":
    if "--build" in sys.argv:
        build()
    else:
        print(__doc__)
