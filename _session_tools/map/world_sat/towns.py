"""Town changes of 2026-12-18 (user list: "move some provinces ... using the maps you've used previously"), data only.
new_provinces.py merges NEW/REALMS/REMOVED, geo.py takes MOVED as the real coordinates, world_regions.py redraws the
borders around the towns in MOVED and NEW, world_text.py writes RENAMED, world_towns.py the script tables and realms.
The cause of most misplaced towns: the map was built from the INTERNAL names (Mayo, Wicklow, Braga ...) although their
display names had been changed to other cities (Cork, Waterford, Santiago ...). Internal ids never change."""
V, T = "village", "town"
MOVED = {  # internal id: (lon, lat) of the city it is called in the game
    # the user's list
    "Thorn": (20.48, 53.78), "Vilnius2": (23.90, 54.90), "Curland": (21.01, 56.51),           # Olsztyn, Kaunas, Liepaja
    "Wicklow": (-7.11, 52.26), "Mayo": (-8.47, 51.90), "Argyll": (-4.25, 55.86),               # Waterford, Cork, Glasgow
    "Chester": (-2.98, 53.41), "Nottingham": (-1.90, 52.48), "York": (-1.55, 53.80),           # Liverpool, Birmingham, Leeds
    "Skye": (-4.62, 54.25),                                                                    # Douglas, on the land bridge
    "Bratislava": (16.61, 49.20), "Sopron": (18.25, 47.10), "Braga": (-8.54, 42.88),           # Brno, Szekesfehervar, Santiago
    # the same fault elsewhere (user: "yes, move them all")
    "Hannover": (11.03, 50.98), "Staufen": (7.75, 48.58), "Munkacs": (18.09, 48.31), "Augsburg": (9.99, 48.40),   # Erfurt, Strasbourg, Nitra, Ulm
    "Carlisle": (-2.80, 54.05), "Rodosto": (27.91, 43.21), "Rimini": (13.40, 42.35), "Corinth": (22.37, 37.07),   # Lancaster, Varna, L'Aquila, Mistra
    "Malatya": (37.02, 39.75), "Korela": (37.80, 60.03), "Murom": (44.00, 56.33), "Bulgar": (45.96, 51.53),       # Sivas, Beloozero, Nizhny Novgorod, Ukek
    "Poltava": (37.25, 49.21), "Izium": (36.70, 49.84), "Lodz": (18.73, 51.60)}                                  # Izium, Sharukan, Sieradz
RENAMED = {  # internal id: (town, province)
    "Thorn": ("Olsztyn", "Warmia"), "Vilnius2": ("Kaunas", "Samogitia"), "Curland": ("Liepaja", "Courland"),
    "Chester": ("Liverpool", "Cheshire"), "Nottingham": ("Birmingham", "Mercia"), "York": ("Leeds", "Northumbria"),
    "Argyll": ("Glasgow", "Strathclyde"), "Skye": ("Douglas", "Mann")}
REMOVED = {"Linz": "Salzburg", "Mainz": "Frankfurt"}      # Graz (it stood on Linz) and Mainz -> who takes their armies
POOLS = {"Mainz": "Calais", "Linz": "Leszno"}             # whose hired units go to which new province (every unit keeps its number of pools)
WANT_PORT = ["Mayo", "Wicklow", "Argyll", "Chester", "Braga"]; NO_PORT = ["Nottingham"]
# (key, town, province, lon, lat or None + tile, level (c = castle), resources, Polish town name, template, native faith)
_N, _P = "northmen", "polish"
REALMS = [  # name, Polish, Polish genitive, ruler word, Polish adjective, provinces
    ("Halogaland", "Halogaland", "Halogalandu", "Jarl", "Halogalandzki", [
        ("Nidaros", "Nidaros", "Trondelag", 10.40, 63.43, "cV", "fish timber", "Nidaros", "Elverum", _N),
        ("Tromso", "Tromsø", "Halogaland", 18.96, 69.65, V, "fish", "Tromsø", "Elverum", _N)]),
    ("Norrland", "Norrland", "Norrlandu", "Jarl", "Norrlandzki", [
        ("Umea", "Umeå", "Västerbotten", 20.26, 63.83, V, "timber fish", "Umeå", "Turku", _N),
        ("Froson", "Frösön", "Jämtland", 14.64, 63.18, V, "iron", "Frösön", "Turku", _N)]),
    ("Lapland", "Laponia", "Laponii", "Jarl", "Lapoński", [
        ("Tornea", "Torneå", "Lapland", 24.15, 65.85, V, "furs", "Torneå", "Turku", _N),
        ("Kola", "Kola", "Kola", 33.00, 68.88, "cV", "fish furs", "Kola", "Korela", _N),
        ("Kem", "Kem", "White Karelia", 34.60, 64.95, V, "fish timber", "Kem", "Korela", _N)]),
    ("Bjarmia", "Biarmia", "Biarmii", "Knyaz", "Biarmijski", [
        ("Pustozersk", "Pustozersk", "Pechora", 52.50, 67.60, "cV", "furs fish", "Pustoziersk", "Kholmogory", _N),
        ("Mezen", "Mezen", "Mezen", 44.25, 65.84, V, "fish", "Mezeń", "Kholmogory", _N),
        ("Ust_Tsilma", "Ust-Tsilma", "Izhma", 52.15, 65.44, V, "furs", "Ust-Cylma", "Kholmogory", _N)]),
    # Cherdyn a few tiles south of its place: there it stood in a forest pocket shut off by the Ural wall
    ("Komi", "Komi", "Komi", "Knyaz", "Komiacki", [
        ("Cherdyn", "Cherdyn", "Great Perm", None, (1961, 210), "cV", "furs iron", "Czerdyń", "Khlynov", _N),
        ("Ust_Sysolsk", "Ust-Sysolsk", "Vychegda", 50.80, 61.67, V, "timber", "Ust-Sysolsk", "Ustyug", _N)]),
    ("Yugra", "Jugra", "Jugry", "Knyaz", "Jugryjski", [
        ("Berezov", "Berezov", "Yugra", 65.05, 63.93, V, "furs", "Bieriozów", "Palisor", _N),
        ("Pelym", "Pelym", "Pelym", 63.00, 59.90, "cV", "furs timber", "Pełym", "Palisor", _N)]),
    ("Yamal", "Jamał", "Jamału", "Khan", "Jamalski", [
        ("Obdorsk", "Obdorsk", "Obdoria", 66.60, 66.53, "cV", "furs", "Obdorsk", "Palisor", _N),
        ("Nadym", "Nadym", "Yamal", 72.50, 65.50, V, "furs", "Nadym", "Mangazeya", _N),
        ("Surgut", "Surgut", "Surgut", 73.40, 61.25, "cV", "furs", "Surgut", "Mangazeya", _N)]),
    ("Hy-Brasil", "Hy-Brasil", "Hy-Brasilu", "High King", "Hybrazylijski", [
        ("Hy_Brasil", "Hy-Brasil", "Hy-Brasil", None, (1219, 361), T, "fish gold", "Hy-Brasil", "Galway", _N),
        ("Saint_Brendan", "Saint Brendan", "Saint Brendan's Isle", None, (1203, 373), "cV", "fish wool", "Święty Brendan", "Galway", _N),
        ("Antillia", "Antillia", "Antillia", None, (1186, 383), V, "fish", "Antyla", "Leifsbudir", _N),
        ("Saint_Johns", "Saint John's", "Avalon", -54.0, 47.9, V, "fish timber", "Święty Jan", "Leifsbudir", _N)]),
]
JOIN = [  # new provinces of realms that exist: (realm name, province)
    ("Finland", ("Uleaborg", "Uleåborg", "Ostrobothnia", 25.47, 65.01, V, "timber fish", "Uleåborg", "Turku", _N)),
    ("Finland", ("Viborg", "Vyborg", "Karelia", 28.75, 60.71, "cV", "timber iron", "Wyborg", "Turku", _N)),
    ("Greater Poland", ("Leszno", "Leszno", "Wschowa", 16.57, 51.84, V, "grain", "Leszno", "Gniezno", _P)),
    ("Low Countries", ("Calais", "Calais", "Artois", 1.85, 50.95, T, "fish wool", "Calais", "Bruges", "european")),
]
REALM_OF = {"Chester": "Northumbria", "Caernarvon": "Dumnonia"}     # Liverpool lies by Lancaster and Leeds, Wales by Exeter
POLISH = {"Thorn": ("Olsztyn", "Olsztyna", "Olsztyński"), "Vilnius2": ("Kowno", "Kowna", "Kowieński"),  # town, genitive, adjective
          "Curland": ("Lipawa", "Lipawy", "Lipawski")}
POLISH_PROV = {"Thorn": ("Warmia", "Warmiński"), "Vilnius2": ("Zmudz", "Żmudzki")}          # ASCII like its neighbours in gen_realms
NEW = []
for _r, _p in [(r[0], p) for r in REALMS for p in r[5]] + JOIN:
    _tile = _p[4] if _p[3] is None else None; _l = _p[5]
    NEW.append(dict(sett=_p[0], prov=_p[0] + "_Province", sett_disp=_p[1], disp=_p[2], lon=_p[3], lat=None if _tile else _p[4], tile=_tile,
                    level={"cV": V}.get(_l, _l), kind="castle" if _l == "cV" else "town", res=_p[6].split(), pl=_p[7], tmpl=_p[8], nat=_p[9],
                    owner="slave", realm=_r))
assert len({e["sett"] for e in NEW}) == len(NEW)
GROW = ["Esztergom", "Palanga", "Turku"]      # unchanged towns that take their nearest land too, or the new ones would squeeze them
CROSSING = {"Skye": (1271, 288, 1296, 324)}    # Douglas owns the whole land bridge between Ireland and Britain (tile box)
CHANGED = list(MOVED) + [e["sett"] for e in NEW]
