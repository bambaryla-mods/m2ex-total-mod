"""Remove the text side of provinces that region_data.py added (inverse of region_data.py) (2026-11-13).
usage: python remove_regions.py <spec.json> [--apply]
Removes for every spec entry: the descr_regions entry, the descr_strat settlement block and its resource lines
(res_tiles), the display names, the name lookup, the mercenary-pool and music tokens, the garrison override.
Characters standing in those provinces are not touched (spawn-free rebel provinces have none).
"""
import os, re, sys, json

MOD = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAPS = os.path.join(MOD, "data", "world", "maps"); CAMP = os.path.join(MAPS, "campaign", "imperial_campaign")
spec = json.load(open(sys.argv[1], encoding="utf-8")); APPLY = "--apply" in sys.argv
E = spec["new"]; provs = {e["prov"] for e in E}; setts = {e["sett"] for e in E}
rep = {}


def rd(p, enc="latin-1"):
    t = open(p, "rb").read().decode(enc); return t, ("\r\n" if "\r\n" in t else "\n")


def wr(p, t, enc="latin-1"):
    if APPLY:
        open(p, "wb").write(t.encode(enc))


# descr_regions: entry = province line + indented body
p = os.path.join(MAPS, "base", "descr_regions.txt"); t, nl = rd(p)
lines = t.split(nl); out = []; skip = False; n = 0
for l in lines:
    if l and not l[0].isspace() and not l.startswith(";"):
        skip = l.strip() in provs; n += skip
    if not skip:
        out.append(l)
wr(p, nl.join(out)); rep["descr_regions"] = n
# descr_strat: settlement blocks + resource lines
p = os.path.join(CAMP, "descr_strat.txt"); t, nl = rd(p)
L = t.split(nl); out = []; i = 0; n = 0
while i < len(L):
    if re.match(r"^settlement\b", L[i]):
        j, depth, seen = i + 1, 0, False
        while j < len(L):
            depth += L[j].count("{") - L[j].count("}"); seen |= "{" in L[j]; j += 1
            if seen and depth == 0:
                break
        blk = L[i:j]
        m = next((re.search(r"region\s+(\S+)", x) for x in blk if re.search(r"^\s*region\s", x)), None)
        if m and m.group(1) in provs:
            n += 1; i = j; continue
        out += blk; i = j; continue
    out.append(L[i]); i += 1
res = {(r_, x, y) for e in E for r_, x, y in e.get("res_tiles", [])}
out2 = []; nr = 0
for l in out:
    m = re.match(r"^resource\s+(\w+),\s*(\d+),\s*(\d+)", l)
    if m and (m.group(1), int(m.group(2)), int(m.group(3))) in res:
        nr += 1; continue
    out2.append(l)
wr(p, nl.join(out2)); rep["settlements"] = n; rep["resources"] = nr
# names (UTF-16)
p = os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"); t, nl = rd(p, "utf-16")
keys = provs | setts
out = [l for l in t.split(nl) if not (re.match(r"^\{([^}]+)\}", l) and re.match(r"^\{([^}]+)\}", l).group(1) in keys)]
rep["names"] = len(t.split(nl)) - len(out); wr(p, nl.join(out), "utf-16")
# lookup: pairs of lines (province, settlement)
p = os.path.join(CAMP, "descr_regions_and_settlement_name_lookup.txt"); t, nl = rd(p)
out = [l for l in t.split(nl) if l.strip() not in keys]
rep["lookup"] = len(t.split(nl)) - len(out); wr(p, nl.join(out))
# merc pools + music: drop tokens
for p in (os.path.join(CAMP, "descr_mercenaries.txt"), os.path.join(MAPS, "base", "descr_sounds_music_types.txt")):
    t, nl = rd(p); n0 = sum(len(re.findall(rf"(?<![\w-]){re.escape(x)}(?![\w-])", t)) for x in provs)
    for x in provs:
        t = re.sub(rf"[ \t]+{re.escape(x)}(?=[ \t\r\n])", "", t)
    wr(p, t); rep[os.path.basename(p)] = n0
# garrison overrides
p = os.path.join(MOD, "_session_tools", "start_garrison_overrides.json")
ov = json.load(open(p, encoding="utf-8")); n = sum(1 for s in setts if s in ov)
for s in setts:
    ov.pop(s, None)
if APPLY:
    json.dump(ov, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
rep["garrison overrides"] = n
print(rep, "" if APPLY else "(dry run)")
