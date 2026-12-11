"""Renaissance nation flags (2026-11-18, user: big knight flags on the European Renaissance units, existing flags
preferred): fetch the missing ones from Wikimedia Commons as 1280 px PNG renders (thumb server; the originals host
throttles) -> flag_sources/ren_src/<key>.png + sources.tsv. Exact titles first, then a search; rerun skips done keys.
usage: python fetch_ren_flags.py [--only k1,k2]"""
import os, sys, time, csv, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import commons

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "flag_sources", "ren_src")
# key -> (kind flag|arms, [exact Commons titles], search query)
WANT = {
    # 2026-11-18: "silesians should use a silesian banner instead of polish"
    "silesia": ("arms", ["Coat of arms of Silesia.svg", "Silesia coat of arms.svg", "Wappen Schlesien.svg"], "Silesian eagle coat of arms Piast svg"),
    "hussite": ("flag", ["Hussite flag.svg", "Flag of the Hussites.svg"], "Hussite chalice flag svg"),
    "moldavia": ("flag", ["Flag of Moldavia.svg"], "Moldavia aurochs banner svg"),
    "wallachia": ("flag", ["Flag of Wallachia.svg"], "Wallachia flag eagle svg"),
    "muscovy": ("arms", ["Coat of arms of Moscow.svg", "Coat of Arms of Moscow.svg"], "coat of arms of Moscow Saint George svg"),
    # 2026-11-18 (user: "get the muscovites away" -> "replace with pskov"): the Russian units' flag
    "pskov": ("flag", ["Flag of Pskov (Pskov oblast).svg"], "Flag of Pskov city svg"),
    "novgorod": ("flag", ["Banner of the Novgorod Republic (c. 1385).svg"], "Banner of the Novgorod Republic svg"),
    "teutonic": ("flag", ["Flag of the Teutonic Order.svg"], "Teutonic Order flag svg"),
    "sword_brethren": ("arms", ["Coat of arms of the Livonian Brothers of the Sword.svg", "Schwertbrüderorden.svg"], "Livonian Brothers of the Sword coat of arms svg"),
    "finland": ("arms", ["Coat of arms of Finland.svg"], "coat of arms of Finland svg"),
    "denmark": ("flag", ["Flag of Denmark.svg"], "Flag of Denmark svg"),
    "sweden": ("arms", ["Lesser coat of arms of Sweden.svg", "Coat of arms of Sweden (small).svg"], "lesser coat of arms of Sweden svg"),
    "gotland": ("arms", ["Gotland vapen.svg"], "Gotland coat of arms svg"),
    "norway": ("flag", ["Royal Standard of Norway.svg"], "Royal Standard of Norway svg"),
    "hre": ("flag", ["Banner of the Holy Roman Emperor (after 1400).svg"], "Banner of the Holy Roman Emperor svg"),
    "switzerland": ("flag", ["Flag of Switzerland.svg"], "Flag of Switzerland svg"),
    "flanders": ("flag", ["Flag of Flanders.svg"], "Flag of Flanders svg"),
    "brabant": ("arms", ["Arms of Brabant.svg", "Coat of arms of the Duchy of Brabant.svg", "Blason duche fr Brabant.svg"], "Duchy of Brabant coat of arms lion svg"),
    "burgundy_cross": ("flag", ["Flag of Cross of Burgundy.svg", "Cross of Burgundy flag.svg"], "Cross of Burgundy flag svg"),
    "wales": ("flag", ["Flag of Wales.svg", "Flag of Wales (1959–present).svg"], "Flag of Wales svg"),
    "ireland_harp": ("arms", ["Coat of arms of Ireland.svg"], "Coat of arms of Ireland harp svg"),
    "france_royal": ("flag", ["Flag of France (XIV-XVI).svg", "Royal Standard of the King of France.svg"], "flag of France fleurs-de-lis medieval svg"),
    "toulouse": ("flag", ["Flag of Occitania.svg"], "Flag of Occitania cross of Toulouse svg"),
    "castile_leon": ("flag", ["Royal Banner of the Crown of Castile (Early Style).svg", "Banner of arms of the Crown of Castile.svg"], "Royal banner of the Crown of Castile svg"),
    "santiago": ("arms", ["Cross Santiago.svg"], "Cross of Santiago svg"),
    "senyera": ("flag", ["Flag of Catalonia.svg"], "Senyera flag svg"),
    "milan": ("flag", ["Flag of the Duchy of Milan (1450).svg", "Flag of the Duchy of Milan.svg"], "Duchy of Milan Visconti flag svg"),
    "venice": ("flag", ["Flag of the Republic of Venice.svg"], "Flag of the Republic of Venice svg"),
    "genoa": ("flag", ["Flag of Genoa.svg"], "Flag of Genoa svg"),
    "florence": ("flag", ["Flag of Florence.svg"], "Flag of Florence lily svg"),
    "pisa": ("flag", ["Flag of the Republic of Pisa.svg"], "Flag of the Republic of Pisa svg"),
    "siena": ("flag", ["Flag of Siena.svg"], "Siena balzana flag svg"),
    "papal_keys": ("flag", ["Flag of the Papal States (pre 1808).svg"], "Flag of the Papal States svg"),
    "swiss_guard": ("flag", ["Flag of the Pontifical Swiss Guard.svg"], "Pontifical Swiss Guard flag svg"),
    "sicily": ("flag", ["Flag of the Kingdom of Sicily.svg", "Royal banner of the Kingdom of Sicily.svg"], "Kingdom of Sicily royal banner svg"),
    "croatia": ("arms", ["Croatian chequy.svg", "Coat of arms of Croatia.svg"], "Croatian chequy coat of arms svg"),
    "bosnia": ("arms", ["Coat of arms of the Kingdom of Bosnia.svg"], "Kotromanic coat of arms svg"),
    "serbia": ("flag", ["Flag of the Serbian Empire.svg", "Flag of Serbian Empire.svg"], "Serbian Empire Nemanjic flag svg"),
    "bulgaria": ("flag", ["Flag of the Second Bulgarian Empire.svg"], "Second Bulgarian Empire flag svg"),
    "albania": ("flag", ["Flag of Skanderbeg.svg", "Flag of Albania.svg"], "Skanderbeg Kastrioti flag svg"),
    "byzantium": ("flag", ["Byzantine imperial flag, 14th century.svg", "Palaiologos-Dynasty-Eagle.svg"], "Palaiologan flag Byzantine svg"),
    "georgia": ("flag", ["Flag of Georgia.svg"], "Flag of Georgia five cross svg"),
    "cilicia": ("flag", ["Flag of the Rubenid Dynasty.svg", "Rubenid Flag.svg"], "Rubenid dynasty flag svg"),
    "hospitallers": ("flag", ["Flag of the Order of St. John (various).svg", "Flag of the Sovereign Military Order of Malta.svg"], "Order of Saint John flag white cross red svg"),
    "jerusalem": ("arms", ["Armoiries de Jérusalem.svg", "Arms of the Kingdom of Jerusalem.svg", "Coat of Arms of the Kingdom of Jerusalem.svg"], "Kingdom of Jerusalem coat of arms svg"),
    "templar": ("flag", ["Beauceant.svg", "Beauséant.svg", "Beauseant.svg", "Templar Beauceant.svg"], "Knights Templar banner svg"),
    # 2026-11-23: native protectorate nations missing a flag (docs/features/2026-11-23-europa-protectorates-design.md)
    "almohads": ("flag", ["Flag of the Almohad Caliphate.svg", "Almohad flag.svg", "Flag of Almohad Caliphate.svg"], "Almohad Caliphate flag svg"),
    "portugal_1185": ("flag", ["Flag of Portugal (1185).svg", "Flag of Portugal (1143).svg"], "Flag of Portugal 1185 svg"),
    "vladimir": ("arms", ["Coat of Arms of Vladimir.svg", "Coat of arms of Vladimir.svg", "Coat of Arms of Vladimir (Vladimir oblast).svg"], "Vladimir coat of arms lion svg"),
    "arpad_stripes": ("flag", ["Flag of Hungary (1000-1301).svg", "Árpád stripes.svg", "Arpad stripes.svg"], "Arpad stripes flag svg"),
}
ONLY = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
os.makedirs(OUT, exist_ok=True)
tsv = os.path.join(OUT, "sources.tsv")
rows = {r[0]: r for r in csv.reader(open(tsv, encoding="utf-8"), delimiter="\t")} if os.path.exists(tsv) else {}
for key, (kind, titles, query) in WANT.items():
    if ONLY and key not in ONLY or (not ONLY and key in rows and os.path.exists(os.path.join(OUT, key + ".png"))):
        continue
    cand = ["File:" + t for t in titles]
    info = commons.render(cand, width=1280)
    hit = next((t for t in cand if t in info), None)
    if not hit:
        d = commons.api(action="query", list="search", srsearch=query, srnamespace="6", srlimit="6")
        found = [s["title"] for s in d["query"]["search"] if s["title"].lower().endswith(".svg")]
        if found:
            info = commons.render(found[:1], width=1280)
            hit = found[0] if found[0] in info else None
        print(f"  {key}: search -> {found[:3]}")
    if not hit:
        print("NOT FOUND", key); continue
    thumb, lic, desc = info[hit]
    data = urllib.request.urlopen(urllib.request.Request(thumb, headers=commons.UA), timeout=60).read()
    open(os.path.join(OUT, key + ".png"), "wb").write(data)
    rows[key] = [key, kind, hit[5:], lic, desc]
    print(f"{key:16} {kind:5} {hit[5:]:60} {lic}")
    with open(tsv, "w", encoding="utf-8") as f:
        for r in rows.values():
            f.write("\t".join(r) + "\n")
    time.sleep(2)
