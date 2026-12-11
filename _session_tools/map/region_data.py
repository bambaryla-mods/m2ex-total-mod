"""Text side of regions made by carve_regions.py (reads the spec it wrote back). Idempotent.
usage: python region_data.py <spec.json>
- descr_regions: a copy of the main donor's entry (legion, creator, rebels, resources, farming, religions)
- descr_strat: a rebel (slave) settlement block, village level: "town" = no buildings, "castle" = motte_and_bailey
- display names (UTF-16), the name lookup, the donor's mercenary pool and music line
- move entries: the region keeps its entry; characters standing on its old settlement tile move to the new one,
  and the old spot's `replace` region is added like a new one (template: the moved region)
"""
import os, re, sys, json

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPS = os.path.join(MOD, "data", "world", "maps")
CAMP = os.path.join(MAPS, "campaign", "imperial_campaign")
spec = json.load(open(sys.argv[1], encoding="utf-8"))
from PIL import Image
H = Image.open(os.path.join(MAPS, "base", "map_regions.tga")).size[1]   # map height in tiles (game y = H-1-row)


def rd(p, enc="latin-1"):
    text = open(p, "rb").read().decode(enc)
    return text, ("\r\n" if "\r\n" in text else "\n")


def wr(p, text, enc="latin-1"):
    open(p, "wb").write(text.encode(enc))


# colour -> province, from descr_regions
def colour_index(t):
    idx = {}
    for m in re.finditer(r"(?ms)^(\S+)\s*\n(.*?)(?=^\S|\Z)", t):
        for l in m.group(2).splitlines():
            mm = re.fullmatch(r"\s*(\d+)\s+(\d+)\s+(\d+)\s*", l)
            if mm:
                idx[tuple(map(int, mm.groups()))] = m.group(1); break
    return idx


p_regions = os.path.join(MAPS, "base", "descr_regions.txt")
t, nl = rd(p_regions)
cidx = colour_index(t)
entries = list(spec.get("new", [])) + [m["replace"] for m in spec.get("move", [])]
for e in entries:
    e["tmpl"] = cidx[tuple(e["main_donor"])]
    e["creator"] = re.search(rf"(?ms)^{e['tmpl']}\s*\n(?:\s*legion:[^\n]*\n)?\s*\S+\s*\n\s*(\S+)", t).group(1)

# 1. descr_regions
for e in entries:
    if re.search(rf"(?m)^{e['prov']}\s*$", t):
        continue
    m = re.search(rf"(?ms)^{e['tmpl']}\s*$.*?(?=^\S)", t)
    lines = m.group(0).rstrip("\r\n").split(nl)
    li = 2 if lines[1].strip().startswith("legion") else 1
    lines[0] = e["prov"]; lines[li] = "\t" + e["sett"]; lines[li + 3] = "\t" + " ".join(map(str, e["colour"]))
    # unique resources must not be copied (a wonder, an order's chapter house)
    res = [r_.strip() for r_ in lines[li + 4].split(",")]
    lines[li + 4] = "\t" + ", ".join(r_ for r_ in res if not re.fullmatch(r"wonder\d+|\w*chapter_house", r_))
    t = t.rstrip("\r\n") + nl + nl.join(lines) + nl
    print("descr_regions +", e["prov"], "from", e["tmpl"], "|", " / ".join(l.strip() for l in lines[1:li + 5]))
wr(p_regions, t)

# 2. descr_strat
# starting buildings per (castle?, level), as used by the existing settlements of those levels
BUILDINGS = {
    (False, "village"): [],
    (False, "town"): ["core_building wooden_pallisade", "barracks town_watch", "hinterland_roads roads"],
    (False, "large_town"): ["core_building wooden_wall", "barracks town_watch", "market corn_exchange", "hinterland_roads roads"],
    (False, "city"): ["core_building stone_wall", "barracks town_guard", "market corn_exchange", "hinterland_roads roads"],
    (True, "village"): ["core_castle_building motte_and_bailey"],
    (True, "town"): ["core_castle_building wooden_castle", "castle_barracks mustering_hall", "hinterland_castle_roads c_roads"],
    (True, "large_town"): ["core_castle_building castle", "castle_barracks mustering_hall", "equestrian stables", "hinterland_castle_roads c_roads"],
}
sys.path.insert(0, os.path.join(MOD, "_session_tools"))
import settlement_presets as SP
p = os.path.join(CAMP, "descr_strat.txt")
t, nl = rd(p)
# resources (res_tiles from east_regions.py): after the last resource line
for e in entries:
    for r_, rx, ry in e.get("res_tiles", []):
        line = f"resource\t{r_},\t{rx},\t{ry}"
        if line in t:
            continue
        last = list(re.finditer(r"(?m)^resource\s[^\n]*\n", t))[-1]
        t = t[:last.end()] + line + nl + t[last.end():]
        print("descr_strat + resource", r_, rx, ry, "for", e["sett"])
for e in entries:
    if f"region {e['prov']}" in t:
        continue
    kind = "settlement castle" if e["kind"] == "castle" else "settlement"
    pop = e.get("pop", 800 if e["kind"] == "castle" else 900)
    level = e.get("level", "village")
    blk = [kind, "{", f"\tlevel {level}", f"\tregion {e['prov']}", "", "\tyear_founded 0",
           f"\tpopulation {pop}", "\tplan_set default_set", f"\tfaction_creator {e['creator']}"]
    # EDB-validated presets (_session_tools/settlement_presets.py, 2026-11-15); a port building only where
    # carve_regions really placed a port tile (else "not allowed a port")
    for b in SP.presets(e["kind"] == "castle", level, e.get("owner", "slave"), bool(e.get("port_tile")) and level != "village"):
        blk += ["\tbuilding", "\t{", f"\t\ttype {b}", "\t}"]
    blk += ["}"]
    owner = e.get("owner", "slave")
    # Any owner, rebels included: before the faction's first character, i.e. after its own settlements.
    # (Rebels used to go "after Mayo's block", but Mayo went to the beastmen in the 2026-11-13 rehome; fixed 2026-11-15.)
    if True:
        fs = re.search(rf"(?m)^faction\s+{owner}\b", t).end()
        at = fs + re.search(r"(?m)^character\b", t[fs:]).start()
    t = t[:at] + nl.join(blk) + nl + t[at:]
    print("descr_strat +", owner, kind, e["sett"], "pop", pop, "creator", e["creator"])
for mv in spec.get("move", []):
    ox, oy = mv["old_seed"]; nx, ny = mv["seed"]
    old = f"x {ox}, y {H - 1 - oy}"; new = f"x {nx}, y {H - 1 - ny}"
    n = t.count(old)
    t = t.replace(old, new)
    print(f"descr_strat: {n} character(s) moved with {mv['sett']} from ({old}) to ({new})")
wr(p, t)
for f in ("campaign_script.txt", "descr_events.txt"):
    for mv in spec.get("move", []):
        ox, oy = mv["old_seed"]
        tt = open(os.path.join(CAMP, f), encoding="latin-1").read()
        hits = len(re.findall(rf"\bx\s+{ox}\s*,\s*y\s+{H - 1 - oy}\b|\b{ox}\s*,\s*{H - 1 - oy}\b", tt))
        if hits:
            print(f"  NOTE {f}: {hits} reference(s) to the old {mv['sett']} tile - left unchanged")

# 3. display names (UTF-16)
p = os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt")
t, nl = rd(p, "utf-16")
for e in entries:
    if "{" + e["prov"] + "}" in t:
        continue
    anchor = "{Kastelholm}Kastelholm" + nl
    i = t.index(anchor) + len(anchor)
    t = t[:i] + "{" + e["prov"] + "}" + e["disp"] + nl + "{" + e["sett"] + "}" + e.get("sett_disp", e["sett"]) + nl + t[i:]
    print("names +", e["prov"], "=", e["disp"])
wr(p, t, "utf-16")

# 4. lookup
p = os.path.join(CAMP, "descr_regions_and_settlement_name_lookup.txt")
t, nl = rd(p)
for e in entries:
    if re.search(rf"(?m)^{e['prov']}\s*$", t):
        continue
    t = t.rstrip("\r\n") + nl + e["prov"] + nl + e["sett"] + nl
wr(p, t)

# 5/6. mercenary pool + music line of the template province
for path, pat in ((os.path.join(CAMP, "descr_mercenaries.txt"), r"\tregions"), (os.path.join(MAPS, "base", "descr_sounds_music_types.txt"), r"regions")):
    t, nl = rd(path)
    for e in entries:
        if re.search(rf"\b{e['prov']}\b", t):
            continue
        t, k = re.subn(rf"(?m)^({pat}[^\r\n]*\b{e['tmpl']}\b[^\r\n]*?)(\s*)$", lambda m: m.group(1) + " " + e["prov"] + m.group(2), t, count=1)
        print(os.path.basename(path), "+", e["prov"], "with", e["tmpl"], "" if k else "!! NOT FOUND")
    wr(path, t)
