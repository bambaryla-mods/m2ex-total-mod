"""Realm side of the satellite world map (2026-12-17): the 51 new American realms of new_provinces.py go into the tables
of gen_realms / gen_unit_name_data / region_religions / gen_start_pool, realm_words.nut, region_genitive.nut and a new
freeze file; the three Caribbean realms go out; faction cores follow the Uruks, Angmar, the dwarves and the Yrch.
usage: python world_realms.py [--apply]     (idempotent: tagged lines are added once)"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.dirname(HERE); ST = os.path.dirname(MAP); SS = os.path.dirname(ST); NUT = os.path.join(SS, "script", "ss63")
sys.path.insert(0, HERE); import new_provinces as N
TAG = "world-2026-12-17"; FREEZE = os.path.join(MAP, "realm_freeze_world_2026-12-17.nut"); APPLY = "--apply" in sys.argv
GONE_R = ["Bahamas", "Cuba", "Borinquen"]; gone_p = {n + "_Province" for n in N.REMOVED}
out = []


def rd(p):
    t = open(p, "rb").read().decode("utf-8"); return t, ("\r\n" if "\r\n" in t else "\n")


def before_close(t, header, lines, nl):
    i = t.index(header); j = t.index(nl + "}", i); return t[:j] + "".join(nl + l for l in lines) + t[j:]


def after(t, anchor, lines, nl):
    i = t.index(anchor) + len(anchor); return t[:i] + "".join(nl + l for l in lines) + t[i:]


R = {r[0]: r for r in N.REALMS}
p = os.path.join(ST, "gen_realms.py"); t, nl = rd(p)
if TAG not in t:
    for g in GONE_R:
        t = re.sub(rf'(?m)^    "{g}": "[^"]*",[^\r\n]*\r?\n', "", t)
    t = t.replace('"Veracruz": "Veracruz", "San_Juan": "Puerto Rico",', '"Veracruz": "Veracruz",').replace('"Veracruz_Province", "San_Juan_Province"}', '"Veracruz_Province"}')
    t = before_close(t, "POLISH_REGIONS = {", [f'    "{k}": "{v[1]}",  # {TAG}' for k, v in R.items()], nl)
    t = before_close(t, "POLISH = {", [f'    "{e["sett"]}": "{e["pl"]}",  # {TAG}' for e in N.NEW], nl)
    t = re.sub(r'(?m)^    "Pernambuco": "Olinda_Province", ', "    ", t)
    t = before_close(t, "CAPITALS = {", [f'    "{k}": "{v[7][0][0]}_Province",  # {TAG}' for k, v in R.items()], nl)
    m = re.search(r'(?s)ADDED_SETTS = \((.*?)\)(\s*# added 2026-11-13[^\r\n]*)', t); assert m
    t = t[:m.end(1)] + "," + nl + "                   " + ", ".join(f'"{e["sett"]}"' for e in N.NEW) + t[m.end(1):m.end(2)] + f"; + the Americas {TAG}" + t[m.end(2):]
    U = [e["sett"] for e in N.NEW if e["owner"] == "uruks"]; D = ["Aonikenk", "Chonk", "Kaweskar", "Chubut", "Aysen", "Selknam"]; q = lambda L: ", ".join(f'"{x}"' for x in L)
    for old, new in (('"uruks": sett("Onondaga", "Ossossane", "Hochelaga", "Stadacona", "Patuxet", "Kjipuktuk", "Werowocomoco", "Manahatta")', f'"uruks": sett({q(U)})'),
                     ('"yrch": sett("Cahokia", "Spiro", "Moundville", "Emerald_Mound")', '"yrch": sett("Cahokia", "Spiro", "Moundville", "Emerald_Mound", "Onondaga", "Ossossane", "Hochelaga", "Stadacona", "Patuxet", "Kjipuktuk", "Werowocomoco", "Manahatta")'),
                     ('"dominion": sett("Athabasca", "Tinde", "Moose_Factory", "Kitchi")', f'"dominion": sett({q(D)})'),
                     ('"svart": sett("Paquime", "Culiacan", "Ures", "Loreto", "Wind_River",', '"svart": sett("Calgary", "Napi", "Edmonton", "Vancouver", "Medford", "Wind_River",')):
        assert t.count(old) == 1, old; t = t.replace(old, new)
    out.append((p, t))
p = os.path.join(ST, "gen_unit_name_data.py"); t, nl = rd(p)
if TAG not in t:
    out.append((p, before_close(t, "REGIONS = {", [f'"{k}":"{v[4]}",  # {TAG}' for k, v in R.items()], nl)))
p = os.path.join(ST, "region_religions.py"); t, nl = rd(p)
if TAG not in t:
    fa = {}; [fa.setdefault(v[5], []).append(k) for k, v in R.items()]
    i = t.index('ZONES["rhun"] += ["Altai"'); j = t.index(nl, i)
    t = t[:j] + "".join(f'{nl}ZONES.setdefault("{f}", []).extend({json.dumps(ks)})  # the Americas, {TAG}' for f, ks in fa.items()) + t[j:]; out.append((p, t))
p = os.path.join(ST, "gen_start_pool.py"); t, nl = rd(p)
if TAG not in t:
    t = t.replace('"Cuba", "Bahamas", "Bahia Sertao"}', '"Bahia Sertao"}')
    old = '    "Africa & the Middle East": {'; assert t.count(old) == 1
    part = [f'    "Central & South America": {{  # {TAG}']; ks = list(R); part += ["        " + ", ".join(f'"{k}"' for k in ks[i:i + 7]) + "," for i in range(0, len(ks), 7)] + ["    },"]
    t = t.replace(old, nl.join(part) + nl + old); out.append((p, t))
p = os.path.join(NUT, "realm_words.nut"); t, nl = rd(p)
if TAG not in t:
    out.append((p, after(t, '    "Baraba" : "Taishi"', [f'    "{k}" : "{v[3]}"  // {TAG}' for k, v in R.items() if f'"{k}" : ' not in t], nl)))
p = os.path.join(NUT, "region_genitive.nut"); t, nl = rd(p)
if TAG not in t:
    out.append((p, after(t, '    "Baraba" : "Baraby"', [f'    "{k}" : "{v[2]}"  // {TAG}' for k, v in R.items() if f'"{k}" : ' not in t], nl)))
t, _ = rd(os.path.join(HERE, "ws_stage", "old_tools", "realm_data.nut"))
lines = []
for l, n in re.findall(r'(\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[[^\]]*\] \})', t):
    if n in R:
        raise SystemExit("realm exists " + n)
    if n in GONE_R:
        continue
    assert not gone_p & set(re.findall(r'"([^"]+_Province)"', l)), l
    lines.append(l)
for n, v in R.items():
    ps = [e["prov"] for e in N.NEW if e["realm"] == n]
    lines.append(f'{{ id = "{v[7][0][0]}", name = "{n}", capital = "{ps[0]}", provinces = [{", ".join(chr(34) + x + chr(34) for x in ps)}] }}')
print("edits:", [os.path.basename(p) for p, _ in out], "realms", len(lines))
if APPLY:
    for p, t in out:
        open(p, "wb").write(t.encode("utf-8"))
    open(FREEZE, "w", encoding="utf-8").write("// satellite world map 2026-12-17: realm lines for gen_realms.py --freeze\nreturn [\n    " + "\n    ".join(lines) + "\n]\n")
