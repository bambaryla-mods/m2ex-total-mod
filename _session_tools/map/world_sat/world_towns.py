"""Script tables of the town changes of 2026-12-18 (towns.py): realms, Polish names, genitives, adjectives, start pool,
the dead that rise in Europe, the hired units of the dropped provinces (then run europa_merc_spread.py --retag), crowns. After world_text.py, before regen.sh.
usage: python world_towns.py [--apply]     (idempotent: tagged lines are added once, the rest is set)"""
import os, re, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); MAP = os.path.dirname(HERE); ST = os.path.dirname(MAP); SS = os.path.dirname(ST); NUT = os.path.join(SS, "script", "ss63")
sys.path.insert(0, HERE); import towns as TW
TAG = "towns-2026-12-18"; APPLY = "--apply" in sys.argv; FREEZE = os.path.join(MAP, "realm_freeze_world_2026-12-17.nut")
out = {}; q = lambda s: f'"{s}"'
GENITIVE = {"Nidaros": "Nidarosu", "Tromsø": "Tromsø", "Umeå": "Umeå", "Frösön": "Frösön", "Torneå": "Torneå", "Kola": "Koli", "Kem": "Kemu", "Pustoziersk": "Pustozierska",
            "Mezeń": "Mezenia", "Ust-Cylma": "Ust-Cylmy", "Czerdyń": "Czerdynia", "Ust-Sysolsk": "Ust-Sysolska", "Bieriozów": "Bieriozowa", "Pełym": "Pełymu", "Surgut": "Surgutu",
            "Obdorsk": "Obdorska", "Nadym": "Nadymu", "Hy-Brasil": "Hy-Brasilu", "Święty Brendan": "Świętego Brendana", "Antyla": "Antyli", "Święty Jan": "Świętego Jana",
            "Uleåborg": "Uleåborga", "Wyborg": "Wyborga", "Leszno": "Leszna", "Calais": "Calais"}
assert set(GENITIVE) == {e["pl"] for e in TW.NEW}
EUROPE = ["Halogaland", "Norrland", "Lapland", "Bjarmia", "Komi", "Hy-Brasil", "Greater Poland"]; SIBERIA = ["Yugra", "Yamal"]        # Greater Poland: far enough from Olsztyn to be a start now
assert set(EUROPE + SIBERIA) - {"Greater Poland"} == {r[0] for r in TW.REALMS}


def rd(p):
    t = out.get(p) or open(p, "rb").read().decode("utf-8"); return t, ("\r\n" if "\r\n" in t else "\n")


def sub(t, pat, new, n=1):
    t, c = re.subn(pat, lambda m: new(m) if callable(new) else new, t); assert c == n, (pat, c); return t


def before_close(t, header, lines, nl):
    i = t.index(header); j = t.index(nl + "}", i); return t[:j] + "".join(nl + l for l in lines) + t[j:]


def after(t, anchor, lines, nl):
    assert t.count(anchor) == 1, anchor; i = t.index(anchor) + len(anchor); return t[:i] + "".join(nl + l for l in lines) + t[i:]


# ---------------------------------------------------------------- the realms
t, nl = rd(FREEZE); R = re.findall(r'\{ id = "([^"]+)", name = "([^"]+)", capital = "([^"]+)", provinces = \[([^\]]*)\] \}', t); mine = {r[0]: r for r in TW.REALMS}; rows = []
for i, n, c, ps in R:
    if n in mine:
        continue
    ps = [p for p in re.findall(r'"([^"]+)"', ps) if p[:-9] not in TW.REMOVED and TW.REALM_OF.get(p[:-9], n) == n]
    ps += [p + "_Province" for p, r in TW.REALM_OF.items() if r == n and p + "_Province" not in ps] + [p[0] + "_Province" for r, p in TW.JOIN if r == n and p[0] + "_Province" not in ps]
    assert c in ps, n; rows.append((i, n, c, ps))
rows += [(r[5][0][0], r[0], r[5][0][0] + "_Province", [p[0] + "_Province" for p in r[5]]) for r in TW.REALMS]
new = t[:t.index("return [")] + "return [" + nl + nl.join(f'    {{ id = "{i}", name = "{n}", capital = "{c}", provinces = [{", ".join(map(q, ps))}] }}' for i, n, c, ps in rows) + nl + "]" + nl
out[FREEZE] = new; allp = [p for r in rows for p in r[3]]; assert len(allp) == len(set(allp)), "a province in two realms"
# ---------------------------------------------------------------- gen_realms, gen_unit_name_data, region_religions, gen_start_pool
p = os.path.join(ST, "gen_realms.py"); t, nl = rd(p)
for n, (town, _g, _a) in TW.POLISH.items():
    t = sub(t, rf'(?m)^(POLISH = \{{(?:(?!^\}})[\s\S])*?"{n}": )"[^"]*"', lambda m: m.group(1) + q(town)) if re.search(rf'(?m)^POLISH = \{{(?:(?!^\}})[\s\S])*?"{n}": ', t) else before_close(t, "\nPOLISH = {", [f'    "{n}": "{town}",  # {TAG}'], nl)
for n, (prov, _a) in TW.POLISH_PROV.items():
    t = sub(t, rf'(?m)^(POLISH_PROVINCES = \{{(?:(?!^\}})[\s\S])*?"{n}": )"[^"]*"', lambda m: m.group(1) + q(prov))
if "POLISH_REGIONS = {" in t and f'"Halogaland": "Halogaland",  # {TAG}' not in t:
    t = before_close(t, "POLISH_REGIONS = {", [f'    "{r[0]}": "{r[1]}",  # {TAG}' for r in TW.REALMS], nl)
    t = before_close(t, "\nPOLISH = {", [f'    "{e["sett"]}": "{e["pl"]}",  # {TAG}' for e in TW.NEW], nl)
    t = before_close(t, "POLISH_PROVINCES = {", [f'    "Leszno": "Wschowa",  # {TAG}'], nl)
    t = before_close(t, "CAPITALS = {", [f'    "{r[0]}": "{r[5][0][0]}_Province",  # {TAG}' for r in TW.REALMS], nl)
    m = re.search(r'(?s)ADDED_SETTS = \((.*?)\)(\s*# added 2026-11-13[^\r\n]*)', t)
    t = t[:m.end(1)] + "," + nl + "                   " + ", ".join(q(e["sett"]) for e in TW.NEW) + t[m.end(1):m.end(2)] + f"; + {TAG}" + t[m.end(2):]
    t = t.replace('MOVES = [("Linz", "Vienna"), ', "MOVES = [")
out[p] = t
p = os.path.join(ST, "gen_unit_name_data.py"); t, nl = rd(p)
for head, d in (("PROVINCES", {k: v[1] for k, v in TW.POLISH_PROV.items()}), ("CITIES", {k: v[2] for k, v in TW.POLISH.items()})):
    for n, a in d.items():
        assert a.endswith("i"), a; i = t.index("\n" + head + " = {"); j = t.index(nl + "}", i); b = t[i:j]
        b = sub(b, rf'"{n}":"[^"]*"', f'"{n}":"{a}"') if f'"{n}":' in b else b + f'{nl}"{n}":"{a}",  # {TAG}'; t = t[:i] + b + t[j:]
if f'"Halogaland":' not in t:
    t = before_close(t, "REGIONS = {", [f'"{r[0]}":"{r[4]}",  # {TAG}' for r in TW.REALMS], nl); t = before_close(t, "\nPROVINCES = {", [f'"Leszno":"Wschowski",  # {TAG}'], nl)
    t = before_close(t, "\nCITIES = {", [f'"Leszno":"Leszczyński","Viborg":"Wyborski",  # {TAG}'], nl)
out[p] = t
p = os.path.join(ST, "region_religions.py"); t, nl = rd(p)
if TAG not in t:
    i = t.index('ZONES["rhun"] += ["Altai"'); j = t.index(nl, i); out[p] = t[:j] + f'{nl}ZONES["northmen"] += {json.dumps([r[0] for r in TW.REALMS])}  # {TAG}' + t[j:]
p = os.path.join(ST, "gen_start_pool.py"); t, nl = rd(p)
if TAG not in t:
    a, b = '               # left by the moved factions (2026-12-18)', '    "Siberia & Central Asia": {'; assert t.count(a) == t.count(b) == 1
    t = t.replace(a, "               " + ", ".join(map(q, EUROPE)) + f",  # {TAG}" + nl + a); out[p] = t.replace(b, b + ", ".join(map(q, SIBERIA)) + f",  # {TAG}" + nl + " " * 31)
# ---------------------------------------------------------------- script tables
for f, anchor, k in (("realm_words.nut", '    "Baraba" : "Taishi"', 3), ("region_genitive.nut", '    "Baraba" : "Baraby"', 2)):
    p = os.path.join(NUT, f); t, nl = rd(p)
    if TAG not in t:
        out[p] = after(t, anchor, [f'    "{r[0]}" : "{r[k]}"  // {TAG}' for r in TW.REALMS if f'"{r[0]}" : ' not in t], nl)
p = os.path.join(NUT, "city_genitive_data.nut"); t, nl = rd(p)
if TAG not in t:
    g = {**{v[0]: v[1] for v in TW.POLISH.values()}, **GENITIVE}; out[p] = after(t, '    "Grodno" : "Grodna"', [f'    "{k}" : "{v}"  // {TAG}' for k, v in g.items() if f'    "{k}" : ' not in t], nl)
p = os.path.join(NUT, "dead_homes.nut"); t, nl = rd(p)
for n in TW.REMOVED:
    t = t.replace(f'"{n}", ', "")
if '"Calais"' not in t:
    for a, b in (('"Bruges", ', ["Calais"]), ('"Bergen", ', ["Nidaros", "Tromso", "Umea", "Froson", "Tornea", "Uleaborg", "Viborg"]), ('"Gniezno", ', ["Leszno"]),
                 ('"Pskov", "Polotsk", ', ["Kola", "Kem", "Mezen", "Pustozersk", "Ust_Tsilma", "Cherdyn", "Ust_Sysolsk"]), ('"Inverness", ', ["Hy_Brasil", "Saint_Brendan"])):
        assert t.count(a) == 1, a; t = t.replace(a, a + "".join(q(x) + ", " for x in b))
out[p] = t
p = os.path.join(NUT, "merc_pool_data.nut"); t, nl = rd(p); n = 0
for a, b in TW.POOLS.items():
    t, c = re.subn(rf'(pool = "\w+__){a}(_Province")', rf"\g<1>{b}\g<2>", t); n += c
out[p] = t; print("hired-unit lines given to new provinces:", n)
p = os.path.join(SS, "data", "export_descr_ancillaries.txt"); raw = open(p, "rb").read(); r2 = re.sub((r"(?m)^[ \t]*and I_SettlementOwner (?:" + "|".join(TW.REMOVED) + r") = [^\r\n]*\r?\n").encode(), b"", raw); print("crown conditions out:", raw.count(b"\n") - r2.count(b"\n"))
out = {p: t for p, t in out.items() if t.encode("utf-8") != open(p, "rb").read()}; print("edits:", [os.path.basename(p) for p in out], "realms", len(rows), "provinces", len(allp))
if APPLY:
    for f, t in out.items():
        open(f, "wb").write(t.encode("utf-8"))
    if r2 != raw:
        open(p, "wb").write(r2)
