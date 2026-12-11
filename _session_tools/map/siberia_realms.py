"""Far-east Siberia batch (2026-12-04), realm side: 10 new realms for the 31 provinces of regions_siberia.json.
usage: python siberia_realms.py [--apply]       (dry run by default; idempotent: tagged lines are added once)

Edits (tag TAG) the generator tables: gen_realms.py POLISH_REGIONS / POLISH / CAPITALS / ADDED_SETTS,
gen_unit_name_data.py REGIONS, region_religions.py ZONES, realm_words.nut, region_genitive.nut; writes the freeze file
realm_freeze_siberia_2026-12-04.nut = every realm line of the current realm_data.nut + the new realms. Then run
gen_realms.py --freeze <it> --apply and the dependent generators (see MAP_TOOLS_PROMPT.md).
"""
import os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
ST = os.path.dirname(HERE)
SS = os.path.dirname(ST)
NUT = os.path.join(SS, "script", "ss63")
TAG = "sib-2026-12-04"
FREEZE = os.path.join(HERE, "realm_freeze_siberia_2026-12-04.nut")
SPEC = json.load(open(os.path.join(HERE, "regions_siberia.json"), encoding="utf-8"))
_folly = os.path.join(HERE, "regions_siberia_folly.json")   # + the Ondontian Folly (user 2026-12-04, Mangazeya realm)
if os.path.exists(_folly):
    SPEC["new"] += json.load(open(_folly, encoding="utf-8"))["new"]
APPLY = "--apply" in sys.argv

# realm -> (capital settlement, Polish name, Polish genitive, ruler word, unit-name adjective, native faith)
REALMS = {
    "Mangazeya": ("Mangazeya", "Mangazeja", "Mangazei", "Prince", "Mangazejski", "northmen"),
    "Narym": ("Narym", "Narym", "Narymu", "Prince", "Narymski", "northmen"),
    "Yenisei": ("Yeniseysk", "Jenisej", "Jeniseju", "Prince", "Jenisejski", "northmen"),
    "Chulym": ("Tomsk", "Czułym", "Czułymu", "Prince", "Czułymski", "northmen"),
    "Kuznetsk": ("Kuznetsk", "Kuźnieck", "Kuźniecka", "Khan", "Kuźniecki", "northmen"),
    "Altai": ("Biysk", "Ałtaj", "Ałtaju", "Khan", "Ałtajski", "rhun"),
    "Upper Irtysh": ("Ust_Kamenogorsk", "Górny Irtysz", "Górnego Irtyszu", "Khan", "Górnoirtyski", "rhun"),
    "Dzungaria": ("Chuguchak", "Dżungaria", "Dżungarii", "Khan", "Dżungarski", "rhun"),
    "Uyghuria": ("Beshbalik", "Ujguria", "Ujgurii", "Idiqut", "Ujgurski", "rhun"),
    "Tarim Basin": ("Kucha", "Kotlina Tarymu", "Kotliny Tarymu", "Khoja", "Tarymski", "rhun"),
}
CITY_PL = {"Mangazeya": "Mangazeja", "Turukhansk": "Turuchańsk", "Verkhneimbatsk": "Imbatsk", "Vakh": "Wach",
           "Narym": "Narym", "Ketsk": "Kieck", "Yartsevo": "Jarcewo", "Makovsky": "Makowsk", "Yeniseysk": "Jenisejsk",
           "Tomsk": "Tomsk", "Mariinsk": "Maryjsk", "Achinsk": "Aczyńsk", "Kolyvan": "Koływań", "Barnaul": "Barnauł",
           "Kuznetsk": "Kuźnieck", "Biysk": "Bijsk", "Ulala": "Ułała", "Katon_Karagay": "Katon-Karagaj",
           "Kosh_Agach": "Kosz-Agacz", "Zmeinogorsk": "Żmijogórsk", "Ust_Kamenogorsk": "Ust-Kamienogorsk",
           "Zaysan": "Zajsan", "Altay": "Aletaj", "Chuguchak": "Czuguczak", "Karamay": "Karamaj", "Manas": "Manas",
           "Beshbalik": "Beszbałyk", "Turpan": "Turfan", "Kucha": "Kucza", "Karashahr": "Karaszahr", "Cherchen": "Czerczen",
           "Ondontian_Folly": "Ondontyjskie Szaleństwo"}

by_realm = {}
for e in SPEC["new"]:
    by_realm.setdefault(e["realm"], []).append(e["prov"])
assert set(by_realm) == set(REALMS), set(by_realm) ^ set(REALMS)
assert set(CITY_PL) == {e["sett"] for e in SPEC["new"]}


def rd(p):
    t = open(p, "rb").read().decode("utf-8")
    return t, ("\r\n" if "\r\n" in t else "\n")


def wr(p, t):
    open(p, "wb").write(t.encode("utf-8"))


def before_close(t, header, lines, nl):
    i = t.index(header)
    j = t.index(nl + "}", i)
    return t[:j] + "".join(nl + l for l in lines) + t[j:]


def after(t, anchor, lines, nl):
    i = t.index(anchor) + len(anchor)
    return t[:i] + "".join(nl + l for l in lines) + t[i:]


out = []
# gen_realms.py
p = os.path.join(ST, "gen_realms.py"); t, nl = rd(p)
if TAG not in t:
    t = before_close(t, "POLISH_REGIONS = {", [f'    "{k}": "{v[1]}",  # {TAG}' for k, v in REALMS.items()], nl)
    t = before_close(t, "POLISH = {", [f'    "{k}": "{v}",  # {TAG}' for k, v in CITY_PL.items()], nl)
    t = before_close(t, "CAPITALS = {", [f'    "{k}": "{v[0]}_Province",  # {TAG}' for k, v in REALMS.items()], nl)
    m = re.search(r'ADDED_SETTS = \((.*?)\)(\s*# added 2026-11-13[^\r\n]*)', t, re.S)
    assert m, "ADDED_SETTS"
    add = ", ".join(f'"{e["sett"]}"' for e in SPEC["new"])
    t = t[:m.end(1)] + f", {nl}                   {add}" + t[m.end(1):m.end(2)] + f"; + Siberia {TAG}" + t[m.end(2):]
    out.append((p, t))
# gen_unit_name_data.py
p = os.path.join(ST, "gen_unit_name_data.py"); t, nl = rd(p)
if TAG not in t:
    out.append((p, before_close(t, "REGIONS = {", [f'"{k}":"{v[4]}",  # {TAG}' for k, v in REALMS.items()], nl)))
# region_religions.py
p = os.path.join(ST, "region_religions.py"); t, nl = rd(p)
if TAG not in t:
    faiths = {}
    for k, v in REALMS.items():
        faiths.setdefault(v[5], []).append(k)
    anchor = 'ZONES["orcish"] += ["Sikkim"'
    i = t.index(anchor); j = t.index(nl, i)
    lines = [f'ZONES["{f}"] += {json.dumps(ks)}  # far-east Siberia, {TAG}' for f, ks in faiths.items()]
    out.append((p, t[:j] + "".join(nl + l for l in lines) + t[j:]))
# realm_words.nut / region_genitive.nut
p = os.path.join(NUT, "realm_words.nut"); t, nl = rd(p)
if TAG not in t:
    out.append((p, after(t, '    "Baraba" : "Taishi"', [f'    "{k}" : "{v[3]}"  // {TAG}' for k, v in REALMS.items()], nl)))
p = os.path.join(NUT, "region_genitive.nut"); t, nl = rd(p)
if TAG not in t:
    out.append((p, after(t, '    "Baraba" : "Baraby"', [f'    "{k}" : "{v[2]}"  // {TAG}' for k, v in REALMS.items()], nl)))

# freeze: every current realm line + the new realms
t, _ = rd(os.path.join(NUT, "realm_data.nut"))
rows = re.findall(r'\{ id = "[^"]+", name = "([^"]+)", capital = "[^"]+", provinces = \[[^\]]*\] \}', t)
lines = re.findall(r'(\{ id = "[^"]+", name = "[^"]+", capital = "[^"]+", provinces = \[[^\]]*\] \})', t)
# a re-run replaces this batch's own realm lines (they are in realm_data once gen_realms has run)
newp = {e["prov"] for e in SPEC["new"]}
lines = [l for l, n in zip(lines, rows) if n not in REALMS]
taken = {p for l in lines for p in re.findall(r'"(\w+_Province)"', l.split("provinces")[1])}
assert not taken & newp, f"new provinces inside an older realm: {sorted(taken & newp)}"
for name, (cap, *_r) in REALMS.items():
    provs = sorted(by_realm[name], key=lambda p: p != cap + "_Province")
    lines.append(f'{{ id = "{cap}", name = "{name}", capital = "{cap}_Province", provinces = [{", ".join(chr(34) + p + chr(34) for p in provs)}] }}')
freeze = f"// far-east Siberia 2026-12-04: realm lines for gen_realms.py --freeze\nreturn [\n    " + "\n    ".join(lines) + "\n]\n"

print(f"tables: {[os.path.basename(p) for p, _ in out]}; freeze {len(lines)} realms ({len(REALMS)} new)")
for k, v in REALMS.items():
    print(f"  {k:13s} {v[1]:16s} capital {v[0]:16s} {by_realm[k]}")
if APPLY:
    for p, t in out:
        wr(p, t)
    open(FREEZE, "w", encoding="utf-8").write(freeze)
    print("written", FREEZE)
