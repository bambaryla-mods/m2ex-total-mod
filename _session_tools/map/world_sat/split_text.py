"""Text side of split_regions.py: installs its map_regions.tga and adds the new provinces to every hand-kept table
(regions, strat, names, hired units, music, realms, Polish names, start pool, start garrisons). Then run regen.sh.
After a full rebuild (run_all.sh) run both split tools again: the tables keep the provinces, the map files lose them.
usage: python split_text.py <out dir of split_regions.py> [--data split_towns_na] [--apply]"""
import json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.dirname(HERE); ST = os.path.dirname(MAP); MOD = os.path.dirname(ST); NUT = os.path.join(MOD, "script", "ss63")
sys.path[:0] = [HERE, ST]
import split_towns, settlement_presets as SP
S = split_towns.load(sys.argv)
OUT = sys.argv[1]; APPLY = "--apply" in sys.argv; TAG = S.TAG; q = lambda s: f'"{s}"'
J = json.load(open(os.path.join(OUT, "split.json"))); assert set(J) == {e["sett"] for e in S.NEW}, "run split_regions.py again"
BASE = os.path.join(MOD, "data/world/maps/base/"); CAMP = os.path.join(MOD, "data/world/maps/campaign/imperial_campaign/"); out = {}


def rd(p, enc="utf-8"):
    t = out[p][0] if p in out else open(p, "rb").read().decode(enc); return t, ("\r\n" if "\r\n" in t else "\n")


def put(p, t, enc="utf-8"): out[p] = (t, enc)


def before_close(t, header, lines, nl):
    assert t.count(header) == 1, header; i = t.index(header); j = t.index(nl + "}", i); return t[:j] + "".join(nl + l for l in lines) + t[j:]


def after(t, anchor, lines, nl):
    assert t.count(anchor) == 1, (anchor, t.count(anchor)); i = t.index(anchor) + len(anchor); i = t.index(nl, i); return t[:i] + "".join(nl + l for l in lines) + t[i:]


# ---------------------------------------------------------------- the province files
strat, nl = rd(CAMP + "descr_strat.txt", "latin-1"); assert not strat.startswith(";;; SHUFFLED"), "shuffled descr_strat"
regs, rnl = rd(BASE + "descr_regions.txt", "latin-1"); assert f"{S.NEW[0]['prov']}" not in regs, "already applied"
DONE = TAG in rd(os.path.join(ST, "gen_realms.py"))[0]        # after a full rebuild (run_all.sh) only the province files need it again
ent = lambda p: re.search(rf"(?ms)^{re.escape(p)}[ \t]*\r?$.*?(?=^\S|\Z)", regs)
s2p = {m[2]: m[1] for m in re.finditer(r"(?m)^(\S+_Province)[ \t]*\r?\n(?:\s*legion[^\n]*\n)?\s*(\S+)[ \t]*\r?$", regs)}; p2s = {v: k for k, v in s2p.items()}
own, fac = {}, None
for blk in re.split(r"(?m)^(?=faction\t|settlement)", strat):
    m = re.match(r"faction\t(\w+),", blk); fac = m[1] if m else fac
    m = re.match(r"settlement[^{]*\{\s*level\s+\w+\s*region\s+(\S+)", blk)
    if m: own[p2s[m[1]]] = fac
places = json.load(open(os.path.join(HERE, "ws_stage", "places.json"))); PT = places["towns"]; live = [n for n, f in own.items() if f != "slave" and n in PT]
near = lambda n: own[min(live, key=lambda k: (PT[k]["x"] - J[n]["x"]) ** 2 + (PT[k]["y"] - J[n]["y"]) ** 2)]
# tags that belong to one town, a road or a river valley, not to the land around
LOCAL = re.compile(r"wonder\d+|\w*chapter_house\w*|crusade|jihad|Khassaki|silk_road|river|horde_target|bm_\w+|lore_\w+|Constant\w+")
blocks, res, add = {}, [], ""; OWNER = getattr(S, "OWNER", {})        # new town -> faction; the rest are rebels
for e in S.NEW:
    n = e["sett"]; j = J[n]; ow = OWNER.get(n, "slave"); cr = near(n) if ow == "slave" else ow; ls = ent(s2p[j["donor"]])[0].rstrip("\r\n").split(rnl); li = 2 if ls[1].strip().startswith("legion") else 1
    ls[0], ls[li], ls[li + 1], ls[li + 3] = e["prov"], "\t" + n, "\t" + cr, "\t" + " ".join(map(str, j["col"]))
    tags = [v.strip() for v in ls[li + 4].split(",")]; ls[li + 4] = "\t" + ", ".join([v for v in tags if not LOCAL.fullmatch(v)] or ["no_pirates"])
    k = next(i for i, l in enumerate(ls) if "religions" in l); f = re.findall(r"(\w+)\s+\d+", ls[k][ls[k].index("{"):]); nat = S.NATIVE[e["realm"]]; assert nat in f
    sh = {nat: 90, "heretic": 10} if ow == "slave" else {S.HOLDER[ow]: 55, nat: 40, "heretic": 5}
    ls[k] = "\treligions { " + " ".join(f"{a} {sh.get(a, 0)}" for a in f) + " }"; add += rnl.join(ls) + rnl
    castle = e["kind"] == "castle"; b = ["settlement castle" if castle else "settlement", "{", "\tlevel village", f"\tregion {e['prov']}", "", "\tyear_founded 0",
                                         f"\tpopulation {SP.POP['village'] + (sum(map(ord, n)) * 7) % 250}", "\tplan_set default_set", f"\tfaction_creator {cr}"]
    for x in SP.presets(castle, "village", ow, False): b += ["\tbuilding", "\t{", f"\t\ttype {x}", "\t}"]
    blocks.setdefault(ow, []).extend(b + ["}"]); res += ["", f";{e['prov']}"] + [f"resource\t{r},\t{x},\t{y}" for r, x, y in j["res"]]
put(BASE + "descr_regions.txt", regs.rstrip("\r\n") + rnl + add, "latin-1")
last = list(re.finditer(r"(?m)^resource\s[^\n]*", strat))[-1].end(); strat = strat[:last] + "".join(nl + l for l in res) + strat[last:]
for ow, b in blocks.items():         # behind the towns the faction has: before its first character
    i = strat.index(f"faction\t{ow},"); k = re.search(r"(?m)^(character|faction)\b", strat[i + 8:]); assert k[1] == "character", ow
    i += 8 + k.start(); strat = strat[:i] + nl.join(b) + nl + strat[i:]
put(CAMP + "descr_strat.txt", strat, "latin-1")
p = os.path.join(MOD, "data/text/imperial_campaign_regions_and_settlement_names.txt"); t, n_ = rd(p, "utf-16")
put(p, after(t, "{Kastelholm}Kastelholm", [f"{{{a}}}{b}" for e in S.NEW for a, b in ((e["prov"], e["disp"]), (e["sett"], e["sett_disp"]))], n_), "utf-16")
p = CAMP + "descr_regions_and_settlement_name_lookup.txt"; t, n_ = rd(p, "latin-1"); put(p, t.rstrip("\r\n") + n_ + "".join(e["prov"] + n_ + e["sett"] + n_ for e in S.NEW), "latin-1")
by = {}; [by.setdefault(s2p[J[e["sett"]]["donor"]], []).append(e["prov"]) for e in S.NEW]
for p in (CAMP + "descr_mercenaries.txt", BASE + "descr_sounds_music_types.txt"):
    t, n_ = rd(p, "latin-1")
    rows = {}
    for d, ps in by.items(): rows.setdefault(s2p[S.MUSIC[p2s[d]]] if "music" in p and p2s[d] in getattr(S, "MUSIC", {}) else d, []).extend(ps)
    for d, ps in rows.items():     # only on "regions" lines: the pool names carry a province too
        t, c = re.subn(rf"(?m)^(\s*regions\b[^\r\n]*?(?<![\w-]){re.escape(d)})(?![\w-])", lambda m: m[1] + " " + " ".join(ps), t); assert c, (d, p); print(os.path.basename(p), d, c, "lines")
    put(p, t, "latin-1")
# ---------------------------------------------------------------- realms and names
if not DONE:
    p = os.path.join(MAP, "realm_freeze_world_2026-12-17.nut"); t, n_ = rd(p); Q = lambda ps: ", ".join(q(x[0] + "_Province") for x in ps)
    names_ = {r[0] for r in S.REALMS}; cap = {r[0]: S.CAPITAL.get(r[0], r[6][0][0]) for r in S.REALMS}
    for n in S.MOVED:              # out of the old realm
        t, c = re.subn(rf'(provinces = \[[^\]]*?)(?:, "{n}_Province"|"{n}_Province", )', lambda m: m[1], t); assert c == 1, n
    for r, n in [(r, pr[0]) for r, pr in S.JOIN] + [(r, n) for n, r in S.MOVED.items() if r not in names_]:
        t, c = re.subn(rf'(name = "{r}", capital = "[^"]*", provinces = \[[^\]]*)\]', lambda m: m[1] + f', "{n}_Province"]', t); assert c == 1, (r, n)
    for r, c_ in S.HEAD.items():
        t, c = re.subn(rf'id = "[^"]*", name = "{r}", capital = "[^"]*"', f'id = "{c_}", name = "{r}", capital = "{c_}_Province"', t); assert c == 1, r
    i = t.rindex(n_ + "]"); full = {r[0]: sorted([*(x[0] for x in r[6]), *(n for n, k in S.MOVED.items() if k == r[0])], key=lambda n: n != cap[r[0]]) for r in S.REALMS}
    put(p, t[:i] + "".join(f'{n_}    {{ id = "{cap[r]}", name = "{r}", capital = "{cap[r]}_Province", provinces = [{", ".join(q(x + "_Province") for x in ps)}] }}' for r, ps in full.items()) + t[i:])
    p = os.path.join(ST, "gen_realms.py"); t, n_ = rd(p)
    t = before_close(t, "\nPOLISH_REGIONS = {", [f'    "{r[0]}": "{r[1]}",  # {TAG}' for r in S.REALMS], n_)
    t = before_close(t, "\nPOLISH = {", [f'    "{e["sett"]}": "{e["pl"]}",  # {TAG}' for e in S.NEW], n_)
    t = before_close(t, "\nCAPITALS = {", [f'    "{r[0]}": "{cap[r[0]]}_Province",  # {TAG}' for r in S.REALMS], n_)
    m = re.search(r"(?s)ADDED_SETTS = \((.*?)\)(\s*# added 2026-11-13[^\r\n]*)", t)
    put(p, t[:m.end(1)] + "," + n_ + "                   " + ", ".join(q(e["sett"]) for e in S.NEW) + t[m.end(1):m.end(2)] + f"; + {TAG}" + t[m.end(2):])
    p = os.path.join(ST, "gen_unit_name_data.py"); t, n_ = rd(p); put(p, before_close(t, "REGIONS = {", [f'"{r[0]}":"{r[4]}",  # {TAG}' for r in S.REALMS], n_))
    p = os.path.join(ST, "region_religions.py"); t, n_ = rd(p); z = {}
    for r in S.REALMS: z.setdefault(S.NATIVE[r[0]], []).append(r[0])
    put(p, after(t, 'ZONES["northmen"] += ["Halogaland"', [f'ZONES["{k}"] += {json.dumps(v)}  # {TAG}' for k, v in z.items()], n_))
    p = os.path.join(ST, "gen_start_pool.py"); t, n_ = rd(p)
    for part, anchor in (("Europe", '"Greater Poland",  # towns-2026-12-18'), ("Africa & the Middle East", '"Africa & the Middle East": {'), ("Siberia & Central Asia", '"Siberia & Central Asia": {'), ("Numerica", '"Numerica": {')):
        assert t.count(anchor) == 1, anchor; rs = ", ".join(q(r[0]) for r in S.REALMS if r[5] == part); t = t if not rs else t.replace(anchor, anchor + n_ + " " * 15 + rs + f",  # {TAG}" + n_ + " " * 14)
    put(p, t)
    for f, k in (("realm_words.nut", 3), ("region_genitive.nut", 2)):
        p = os.path.join(NUT, f); t, n_ = rd(p); have = re.findall(r'(?m)^\s*"([^"]+)" : ', t); assert not {r[0] for r in S.REALMS} & set(have)
        put(p, after(t, '"Hy-Brasil" : ', [f'    "{r[0]}" : "{r[k]}"  // {TAG}' for r in S.REALMS], n_))
    p = os.path.join(NUT, "city_genitive_data.nut"); t, n_ = rd(p); put(p, after(t, '    "Grodno" : ', [f'    "{e["pl"]}" : "{e["gen"]}"  // {TAG}' for e in S.NEW if f'    "{e["pl"]}" : ' not in t], n_))
    p = os.path.join(NUT, "village_names.nut"); t, n_ = rd(p)
    for r, d in S.VILLAGE_FIX.items():
        for a, b in d.items():
            t, c = re.subn(rf'(?m)^(  "{r}" : "(?:[^"]*, )?){a}(?=[,"])', lambda m: m[1] + b, t); assert c == 1, (r, a)
    put(p, after(t, '  "Baraba" : ', [f'  "{r[0]}" : "{r[7]}"' for r in S.REALMS], n_))
# ---------------------------------------------------------------- start garrisons (world_garrisons.py: two units to a rebel village), places
p = os.path.join(ST, "start_garrison_overrides.json"); g = json.load(open(p, encoding="utf-8")); g.update({e["sett"]: S.GARRISON[OWNER[e["sett"]]] if e["sett"] in OWNER else ["Clansmen Spearmen", "Tribal Axemen"] for e in S.NEW}); put(p, json.dumps(g, indent=1, ensure_ascii=False))
for e in S.NEW: PT[e["sett"]] = dict(x=J[e["sett"]]["x"], y=J[e["sett"]]["y"], me=0, col=J[e["sett"]]["col"], new=1)
put(os.path.join(HERE, "ws_stage", "places.json"), json.dumps(places))
for p, (t, enc) in out.items():
    b = t.encode(enc); print(("write " if APPLY else "would write "), os.path.relpath(p, MOD), len(b) - os.path.getsize(p), "bytes")
    if APPLY: open(p, "wb").write(b)
if APPLY:
    shutil.copyfile(os.path.join(OUT, "map_regions.tga"), BASE + "map_regions.tga"); print("map_regions.tga installed: now regen.sh")
