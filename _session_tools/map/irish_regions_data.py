"""Text side of the two new Irish regions (2026-11-13): Sligo (Breifne) and Carrickfergus (Ulster).
Run AFTER add_regions.py painted the map. Idempotent (skips anything already present).
usage: python irish_regions_data.py
"""
import os, re

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPS = os.path.join(MOD, "data", "world", "maps")
CAMP = os.path.join(MAPS, "campaign", "imperial_campaign")

NEW = [
    # province, settlement, display province, colour, template province, settlement kind, level, population, core building
    dict(prov="Sligo_Province", sett="Sligo", disp="Breifne", col="150 60 110", tmpl="Galway_Province",
         kind="settlement", level="village", pop=900, core=None),
    dict(prov="Carrickfergus_Province", sett="Carrickfergus", disp="Ulster", col="40 200 90", tmpl="Dublin_Province",
         kind="settlement castle", level="village", pop=800, core="core_castle_building motte_and_bailey"),
]


def rd(p, enc="latin-1"):
    text = open(p, "rb").read().decode(enc)
    return text, ("\r\n" if "\r\n" in text else "\n")


def wr(p, text, enc="latin-1"):
    open(p, "wb").write(text.encode(enc))


# 1. descr_regions: copy the template entry, change name / settlement / colour
p = os.path.join(MAPS, "base", "descr_regions.txt")
t, nl = rd(p)
for n in NEW:
    if re.search(rf"(?m)^{n['prov']}\s*$", t):
        continue
    m = re.search(rf"(?ms)^{n['tmpl']}\s*$.*?(?=^\S)", t)
    lines = m.group(0).rstrip("\r\n").split(nl)
    lines[0] = n["prov"]
    lines[2] = "\t" + n["sett"]
    lines[5] = "\t" + n["col"]
    t = t.rstrip("\r\n") + nl + nl.join(lines) + nl
    print("descr_regions +", n["prov"], "|", " / ".join(l.strip() for l in lines[1:7]))
wr(p, t)

# 2. descr_strat: rebel (slave) settlement block right after Mayo's
p = os.path.join(CAMP, "descr_strat.txt")
t, nl = rd(p)
for n in NEW:
    if f"region {n['prov']}" in t:
        continue
    blk = [n["kind"], "{", f"\tlevel {n['level']}", f"\tregion {n['prov']}", "", "\tyear_founded 0",
           f"\tpopulation {n['pop']}", "\tplan_set default_set", "\tfaction_creator uruks"]
    if n["core"]:
        blk += ["\tbuilding", "\t{", f"\t\ttype {n['core']}", "\t}"]
    blk += ["}"]
    m = re.search(r"(?ms)^settlement[^\n]*\n\{\n\tlevel \w+\n\tregion Mayo_Province\n.*?\n\}\n", t)
    t = t[:m.end()] + nl.join(blk) + nl + t[m.end():]
    print("descr_strat + rebel", n["kind"], n["sett"])
wr(p, t)

# 3. display names (UTF-16 LE with BOM, CRLF): right after Kastelholm
p = os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt")
t, nl = rd(p, "utf-16")
for n in NEW:
    if "{" + n["prov"] + "}" in t:
        continue
    anchor = "{Kastelholm}Kastelholm" + nl
    i = t.index(anchor) + len(anchor)
    t = t[:i] + "{" + n["prov"] + "}" + n["disp"] + nl + "{" + n["sett"] + "}" + n["sett"] + nl + t[i:]
    print("names +", n["prov"], "=", n["disp"])
wr(p, t, "utf-16")

# 4. lookup
p = os.path.join(CAMP, "descr_regions_and_settlement_name_lookup.txt")
t, nl = rd(p)
for n in NEW:
    if re.search(rf"(?m)^{n['prov']}\s*$", t):
        continue
    t = t.rstrip("\r\n") + nl + n["prov"] + nl + n["sett"] + nl
    print("lookup +", n["prov"])
wr(p, t)

# 5. mercenaries: join the template province's pool
p = os.path.join(CAMP, "descr_mercenaries.txt")
t, nl = rd(p)
for n in NEW:
    if re.search(rf"\b{n['prov']}\b", t):
        continue
    t, k = re.subn(rf"(?m)^(\tregions[^\r\n]*\b{n['tmpl']}\b[^\r\n]*?)(\s*)$", lambda m: m.group(1) + " " + n["prov"] + m.group(2), t, count=1)
    print("mercenaries +", n["prov"], "in", n["tmpl"], "pool" if k else "!! NOT FOUND")
wr(p, t)

# 6. music: same line as the template province
p = os.path.join(MAPS, "base", "descr_sounds_music_types.txt")
t, nl = rd(p)
for n in NEW:
    if re.search(rf"\b{n['prov']}\b", t):
        continue
    t, k = re.subn(rf"(?m)^(regions[^\r\n]*\b{n['tmpl']}\b[^\r\n]*?)(\s*)$", lambda m: m.group(1) + " " + n["prov"] + m.group(2), t, count=1)
    print("music +", n["prov"], "ok" if k else "!! NOT FOUND")
wr(p, t)
