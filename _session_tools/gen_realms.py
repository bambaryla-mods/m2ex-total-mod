"""Build script/ss63/realm_data.nut (+ _session_tools/realms_review.md) for the Realms feature.

Sources (under the mod's data folder):
  - world/maps/base/descr_regions.txt   region ids, legion tags, settlements, hidden-resource tags
  - world/maps/base/map_regions.tga     region colours -> province adjacency (4-neighbour pixel contact)
  - world/maps/campaign/imperial_campaign/descr_strat.txt   starting settlement levels (capital choice)
  - text/imperial_campaign_regions_and_settlement_names.txt (UTF-16)   display names

Output: provinces, cores (+ coreSets), regions (2-4 adjacent provinces each, whole map),
polishNames, rulesets, purseTiers.

usage: python gen_realms.py [--apply]     (dry run by default)
"""
import os, re, sys, json, collections
import numpy as np
from PIL import Image

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(MOD, "data")
BASE = os.path.join(DATA, "world", "maps", "base")
STRAT = os.path.join(DATA, "world", "maps", "campaign", "imperial_campaign", "descr_strat.txt")
OUT = os.path.join(MOD, "script", "ss63", "realm_data.nut")
REVIEW = os.path.join(MOD, "_session_tools", "realms_review.md")

LEVELS = ["village", "town", "large_town", "city", "large_city", "huge_city"]

# ---- pinned clusters, by settlement name (in the order they are listed in the plan) ----
PINNED = [
    ("Prussia", ["Gdansk", "Thorn", "Palanga"]),
    ("Lesser Poland", ["Krakow", "Plock", "Lodz"]),
    ("Ruthenia", ["Lviv", "Halych", "Zhytomyr"]),
    ("Lithuania", ["Vilnius", "Vilnius2", "Hrodna"]),
    ("Hungary", ["Munkacs", "Esztergom", "Kassa"]),
    ("Moldova", ["Baia", "Targoviste"]),
]

# ---- region names: any member settlement -> name. Filled after reviewing the first draft. ----
NAMES = {
    # Middle-earth plan 4 strips (2026-11-24): the Hell tip, the Brazil / Variags' steppe strip, Bengal-Tibet
    "Veracruz": "Veracruz",
    "Deep_Far_Harad": "The Abyss", "Garanhuns": "Bahia Sertao", "Belo_Horizonte": "Minas Gerais",
    "Ouro_Preto": "Espirito Santo", "Codo": "Ceara", "Oeiras": "Piaui", "Remanso": "Sao Francisco",
    "Juazeiro": "Cariri", "Jequie": "Chapada", "Governador_Valadares": "Rio Doce", "Aracuai": "Jequitinhonha",
    "Ilam": "Sikkim", "Khulna": "Bengal", "Balasore": "Kalinga", "Gorkha": "Gorkha", "Midnapore": "Jharkhand",
    "Rajgir": "Videha",
    "Al-Mu'miniya": "Al-Hasa", "Cairo": "Egypt", "Al-Mahdiya": "Ifriqiya", "Oran": "Maghreb",
    "Nicaea": "Bithynia", "Smyrna": "Ionia", "Mecca": "Hejaz", "Yerevan": "Armenia",
    "Zabid": "Yemen", "Sanaa": "Yemen", "Aden": "Yemen", "Shibam": "Hadramaut", "Shihr": "Hadramaut",
    "Qishn": "Hadramaut", "Zafar": "Dhofar", "Sur": "Dhofar",
    "Rennes": "Brittany", "Cordoba": "Andalusia", "Groningen": "Low Countries", "Prague": "Bohemia",
    "Exeter": "Dumnonia", "York": "Northumbria", "London": "Wessex", "Argyll": "Argyll",
    "Edinburgh": "Scotland", "Naples": "Southern Italy", "Malatya": "Cappadocia", "Kutaisi": "Georgia",
    "Genoa": "Liguria", "Milan": "Lombardy", "Tripoli": "Tripolitania", "Brasov": "Transylvania",
    "Zara": "Dalmatia", "Turku": "Finland", "Dijon": "Burgundy", "Rheims": "Champagne",
    "Frankfurt": "Franconia", "Hannover": "Lower Saxony", "Munster": "Westphalia", "Munich": "Swabia",
    "Iraklion": "Peloponnese", "Thessalonica": "Macedonia", "Dublin": "Ireland", "Galway": "Munster", "Bratslav": "Wild Fields", "Izium": "Ciscaucasia", "Hamar": "Uplands", "Leon": "Leon",
    "Madrid": "New Castile", "Rome": "Lazio", "Mensk": "Belarus", "Riga": "Livonia",
    "Lisbon": "Portugal", "Marrakesh": "Morocco", "Baghdad": "Mesopotamia", "Edessa": "Jazira",
    "Nis": "Morava", "Belgrade": "Serbia", "Novgorod": "Novgorod", "Moscow": "Muscovy",
    "Khlynov": "Vyatka", "Yaroslavl": "Pomorie", "Marseille": "Occitania", "Vienna": "Austria",
    "Jerusalem": "Judea", "Al_Aqaba": "Nabataea", "Shiraz": "Fars", "Kermanshah": "Azarbaijan",
    "Mashhad": "Khorasan", "Ray": "Media", "Sinop": "Paphlagonia", "Kiev": "Ukraine",
    "Bastia": "Corsica", "Sassari": "Sardinia", "Caffa": "Crimea", "Jaiksk": "Kazakh Steppe",
    "Perm": "Perm", "Kazan": "Tatarstan", "Astrakhan": "Astrakhan", "Arhus": "Denmark",
    "Eikundarsund": "Norway", "Lund": "Skane", "Nykoeping": "Sweden", "Syracuse": "Sicily",
    "Antioch": "Syria", "Zaragoza": "Aragon", "Palma": "Valencia", "Constantinople": "Thrace",
    "Urgench": "Khorezm", "Khiva": "Transoxiana", "Wroclaw": "Greater Poland",
}

POLISH = {
    "Thorn": "Olsztyn", "Hrodna": "Grodno", "Mensk": "Brześć", "Krakow": "Kraków", "Lodz": "Sieradz",
    "Plock": "Warszawa", "Wroclaw": "Wrocław", "Lviv": "Sandomierz", "Halych": "Lwów", "Zhytomyr": "Żytomierz",
    "Kiev": "Kijów", "Vilnius2": "Kowno", "Vilnius": "Wilno", "Palanga": "Królewiec", "Polotsk": "Połock",
    "Riga": "Ryga", "Smolensk": "Smoleńsk", "Kassa": "Koszyce", "Munkacs": "Nitra",
    "Esztergom": "Ostrzyhom", "Prague": "Praga", "Gdansk": "Gdańsk",
    "Vitebsk": "Mińsk", "Bratslav": "Bracław", "Akkerman": "Białogród",
    "Chernigov": "Czernihów",
    "Pereyaslav": "Połtawa",
    "Poltava": "Izium", "Bratislava": "Brno",
    "Ragusa": "Dubrownik",  # rb-2026-11-28
    "Mangazeya": "Mangazeja",  # sib-2026-12-04
    "Turukhansk": "Turuchańsk",  # sib-2026-12-04
    "Verkhneimbatsk": "Imbatsk",  # sib-2026-12-04
    "Vakh": "Wach",  # sib-2026-12-04
    "Narym": "Narym",  # sib-2026-12-04
    "Ketsk": "Kieck",  # sib-2026-12-04
    "Yartsevo": "Jarcewo",  # sib-2026-12-04
    "Makovsky": "Makowsk",  # sib-2026-12-04
    "Yeniseysk": "Jenisejsk",  # sib-2026-12-04
    "Tomsk": "Tomsk",  # sib-2026-12-04
    "Mariinsk": "Maryjsk",  # sib-2026-12-04
    "Achinsk": "Aczyńsk",  # sib-2026-12-04
    "Kolyvan": "Koływań",  # sib-2026-12-04
    "Barnaul": "Barnauł",  # sib-2026-12-04
    "Kuznetsk": "Kuźnieck",  # sib-2026-12-04
    "Biysk": "Bijsk",  # sib-2026-12-04
    "Ulala": "Ułała",  # sib-2026-12-04
    "Katon_Karagay": "Katon-Karagaj",  # sib-2026-12-04
    "Kosh_Agach": "Kosz-Agacz",  # sib-2026-12-04
    "Zmeinogorsk": "Żmijogórsk",  # sib-2026-12-04
    "Ust_Kamenogorsk": "Ust-Kamienogorsk",  # sib-2026-12-04
    "Zaysan": "Zajsan",  # sib-2026-12-04
    "Altay": "Aletaj",  # sib-2026-12-04
    "Chuguchak": "Czuguczak",  # sib-2026-12-04
    "Karamay": "Karamaj",  # sib-2026-12-04
    "Manas": "Manas",  # sib-2026-12-04
    "Beshbalik": "Beszbałyk",  # sib-2026-12-04
    "Turpan": "Turfan",  # sib-2026-12-04
    "Kucha": "Kucza",  # sib-2026-12-04
    "Karashahr": "Karaszahr",  # sib-2026-12-04
    "Cherchen": "Czerczen",  # sib-2026-12-04
    "Ondontian_Folly": "Ondontyjskie Szaleństwo",  # sib-2026-12-04
    "Tenochtitlan": "Tenochtitlan",  # world-2026-12-17
    "Tzintzuntzan": "Tzintzuntzan",  # world-2026-12-17
    "Zaachila": "Zaachila",  # world-2026-12-17
    "Tonallan": "Tonallan",  # world-2026-12-17
    "Chicomoztoc": "Chicomoztoc",  # world-2026-12-17
    "Guadiana": "Guadiana",  # world-2026-12-17
    "Monterrey": "Monterrey",  # world-2026-12-17
    "Coahuila": "Coahuila",  # world-2026-12-17
    "Tamuin": "Tamuin",  # world-2026-12-17
    "Tho": "T'ho",  # world-2026-12-17
    "Chetumal": "Chetumal",  # world-2026-12-17
    "Champoton": "Champoton",  # world-2026-12-17
    "Tikal": "Tikal",  # world-2026-12-17
    "Iximche": "Iximche",  # world-2026-12-17
    "Chiapan": "Chiapan",  # world-2026-12-17
    "Copan": "Copan",  # world-2026-12-17
    "Comayagua": "Comayagua",  # world-2026-12-17
    "Mosquitia": "Moskitia",  # world-2026-12-17
    "Nagarando": "Nagarando",  # world-2026-12-17
    "Guarco": "Guarco",  # world-2026-12-17
    "Veragua": "Veragua",  # world-2026-12-17
    "Panama": "Panama",  # world-2026-12-17
    "Tairona": "Tairona",  # world-2026-12-17
    "Zenu": "Zenu",  # world-2026-12-17
    "Antioquia": "Antioquia",  # world-2026-12-17
    "Bacata": "Bacata",  # world-2026-12-17
    "Hunza": "Hunza",  # world-2026-12-17
    "Popayan": "Popayan",  # world-2026-12-17
    "Maracaibo": "Maracaibo",  # world-2026-12-17
    "Coro": "Coro",  # world-2026-12-17
    "Timotes": "Timotes",  # world-2026-12-17
    "Caracas": "Caracas",  # world-2026-12-17
    "Cumana": "Cumana",  # world-2026-12-17
    "Apure": "Apure",  # world-2026-12-17
    "Quito": "Quito",  # world-2026-12-17
    "Tomebamba": "Tomebamba",  # world-2026-12-17
    "Tumbes": "Tumbes",  # world-2026-12-17
    "Angostura": "Angostura",  # world-2026-12-17
    "Atures": "Atures",  # world-2026-12-17
    "Guaviare": "Guaviare",  # world-2026-12-17
    "Essequibo": "Essequibo",  # world-2026-12-17
    "Surinen": "Surinen",  # world-2026-12-17
    "Cayenne": "Cayenne",  # world-2026-12-17
    "Pacaraima": "Pacaraima",  # world-2026-12-17
    "Manaos": "Manaos",  # world-2026-12-17
    "Mariua": "Mariua",  # world-2026-12-17
    "Rio_Branco": "Uraricoera",  # world-2026-12-17
    "Marabitanas": "Marabitanas",  # world-2026-12-17
    "Florencia": "Andaqui",  # world-2026-12-17
    "Vaupes": "Vaupes",  # world-2026-12-17
    "Putumayo": "Putumayo",  # world-2026-12-17
    "Maynas": "Maynas",  # world-2026-12-17
    "Canelos": "Canelos",  # world-2026-12-17
    "Moyobamba": "Moyobamba",  # world-2026-12-17
    "Ucayali": "Ucayali",  # world-2026-12-17
    "Jurua": "Jurua",  # world-2026-12-17
    "Manu": "Manu",  # world-2026-12-17
    "Tefe": "Tefe",  # world-2026-12-17
    "Yurimaguas": "Yurimaguas",  # world-2026-12-17
    "Tapaua": "Tapaua",  # world-2026-12-17
    "Aripuana": "Aripuana",  # world-2026-12-17
    "Jamari": "Jamari",  # world-2026-12-17
    "Aquiri": "Aquiri",  # world-2026-12-17
    "Tapajos": "Tapajos",  # world-2026-12-17
    "Munduruku": "Munduruku",  # world-2026-12-17
    "Trombetas": "Trombetas",  # world-2026-12-17
    "Altamira": "Altamira",  # world-2026-12-17
    "Kayapo": "Kayapo",  # world-2026-12-17
    "Cachimbo": "Cachimbo",  # world-2026-12-17
    "Mairi": "Mairi",  # world-2026-12-17
    "Macapa": "Macapa",  # world-2026-12-17
    "Maraba": "Maraba",  # world-2026-12-17
    "Upaon": "Upaon",  # world-2026-12-17
    "Pastos_Bons": "Pastos Bons",  # world-2026-12-17
    "Piaui": "Piaui",  # world-2026-12-17
    "Cuiaba": "Cuiaba",  # world-2026-12-17
    "Kuhikugu": "Kuhikugu",  # world-2026-12-17
    "Juruena": "Juruena",  # world-2026-12-17
    "Pareci": "Pareci",  # world-2026-12-17
    "Moxos": "Moxos",  # world-2026-12-17
    "Mamore": "Mamore",  # world-2026-12-17
    "Chan_Chan": "Chan Chan",  # world-2026-12-17
    "Cajamarca": "Cajamarca",  # world-2026-12-17
    "Huanuco": "Huanuco",  # world-2026-12-17
    "Pachacamac": "Pachacamac",  # world-2026-12-17
    "Huamanga": "Huamanga",  # world-2026-12-17
    "Nazca": "Nazca",  # world-2026-12-17
    "Cuzco": "Cuzco",  # world-2026-12-17
    "Arequipa": "Arequipa",  # world-2026-12-17
    "Tiwanaku": "Tiwanaku",  # world-2026-12-17
    "Oruro": "Oruro",  # world-2026-12-17
    "Chuquisaca": "Chuquisaca",  # world-2026-12-17
    "Potosi": "Potosi",  # world-2026-12-17
    "Samaipata": "Samaipata",  # world-2026-12-17
    "Chiquitos": "Chiquitos",  # world-2026-12-17
    "Xarayes": "Xarayes",  # world-2026-12-17
    "Arica": "Arica",  # world-2026-12-17
    "Atacama": "Atakama",  # world-2026-12-17
    "Copiapo": "Copiapo",  # world-2026-12-17
    "Tucuman": "Tucuman",  # world-2026-12-17
    "Salta": "Salta",  # world-2026-12-17
    "Famatina": "Famatina",  # world-2026-12-17
    "Kirimure": "Kirimure",  # world-2026-12-17
    "Ilheus": "Ilheus",  # world-2026-12-17
    "Pindorama": "Pindorama",  # world-2026-12-17
    "Vila_Rica": "Vila Rica",  # world-2026-12-17
    "Tejuco": "Tejuco",  # world-2026-12-17
    "Goitaca": "Goitaca",  # world-2026-12-17
    "Guanabara": "Guanabara",  # world-2026-12-17
    "Piratininga": "Piratininga",  # world-2026-12-17
    "Olinda": "Olinda",  # world-2026-12-17
    "Potengi": "Potengi",  # world-2026-12-17
    "Mucuripe": "Mucuripe",  # world-2026-12-17
    "Opara": "Opara",  # world-2026-12-17
    "Goias": "Goias",  # world-2026-12-17
    "Natividade": "Natividade",  # world-2026-12-17
    "Araguaia": "Araguaia",  # world-2026-12-17
    "Paracatu": "Paracatu",  # world-2026-12-17
    "Guayra": "Guayra",  # world-2026-12-17
    "Tiete": "Tiete",  # world-2026-12-17
    "Curitiba": "Kurytyba",  # world-2026-12-17
    "Desterro": "Desterro",  # world-2026-12-17
    "Viamao": "Viamao",  # world-2026-12-17
    "Tape": "Tape",  # world-2026-12-17
    "Asuncion": "Asuncion",  # world-2026-12-17
    "Itatin": "Itatin",  # world-2026-12-17
    "Itapua": "Itapua",  # world-2026-12-17
    "Pilcomayo": "Pilcomayo",  # world-2026-12-17
    "Toba": "Toba",  # world-2026-12-17
    "Abipon": "Abipon",  # world-2026-12-17
    "Querandi": "Querandi",  # world-2026-12-17
    "Santa_Fe": "Santa Fe",  # world-2026-12-17
    "Comechingon": "Comechingon",  # world-2026-12-17
    "Charrua": "Charrua",  # world-2026-12-17
    "Yapeyu": "Yapeyu",  # world-2026-12-17
    "Huentota": "Huentota",  # world-2026-12-17
    "Payun": "Payun",  # world-2026-12-17
    "Rankul": "Rankul",  # world-2026-12-17
    "Mapocho": "Mapocho",  # world-2026-12-17
    "Coquimbo": "Coquimbo",  # world-2026-12-17
    "Penco": "Penco",  # world-2026-12-17
    "Ainil": "Ainil",  # world-2026-12-17
    "Melipulli": "Melipulli",  # world-2026-12-17
    "Huecufu": "Huecufu",  # world-2026-12-17
    "Tandil": "Tandil",  # world-2026-12-17
    "Neuquen": "Neuquen",  # world-2026-12-17
    "Aonikenk": "Aonikenk",  # world-2026-12-17
    "Chonk": "Chonk",  # world-2026-12-17
    "Chubut": "Teushen",  # world-2026-12-17
    "Aysen": "Aysen",  # world-2026-12-17
    "Kaweskar": "Kaweskar",  # world-2026-12-17
    "Selknam": "Selk'nam",  # world-2026-12-17
    "Curland": "Lipawa",  # towns-2026-12-18
    "Nidaros": "Nidaros",  # towns-2026-12-18
    "Tromso": "Tromsø",  # towns-2026-12-18
    "Umea": "Umeå",  # towns-2026-12-18
    "Froson": "Frösön",  # towns-2026-12-18
    "Tornea": "Torneå",  # towns-2026-12-18
    "Kola": "Kola",  # towns-2026-12-18
    "Kem": "Kem",  # towns-2026-12-18
    "Pustozersk": "Pustoziersk",  # towns-2026-12-18
    "Mezen": "Mezeń",  # towns-2026-12-18
    "Ust_Tsilma": "Ust-Cylma",  # towns-2026-12-18
    "Cherdyn": "Czerdyń",  # towns-2026-12-18
    "Ust_Sysolsk": "Ust-Sysolsk",  # towns-2026-12-18
    "Berezov": "Bieriozów",  # towns-2026-12-18
    "Pelym": "Pełym",  # towns-2026-12-18
    "Surgut": "Surgut",  # towns-2026-12-18
    "Obdorsk": "Obdorsk",  # towns-2026-12-18
    "Nadym": "Nadym",  # towns-2026-12-18
    "Hy_Brasil": "Hy-Brasil",  # towns-2026-12-18
    "Saint_Brendan": "Święty Brendan",  # towns-2026-12-18
    "Antillia": "Antyla",  # towns-2026-12-18
    "Saint_Johns": "Święty Jan",  # towns-2026-12-18
    "Uleaborg": "Uleåborg",  # towns-2026-12-18
    "Viborg": "Wyborg",  # towns-2026-12-18
    "Leszno": "Leszno",  # towns-2026-12-18
    "Calais": "Calais",  # towns-2026-12-18
    "Yar_Sale": "Jar-Sale",  # split-2026-12-24
    "Seyakha": "Sejacha",  # split-2026-12-24
    "Kara": "Kara",  # split-2026-12-24
    "Khabarovo": "Chabarowo",  # split-2026-12-24
    "Khalmer_Sede": "Chalmer-Sede",  # split-2026-12-24
    "Sidorovsk": "Sidorowsk",  # split-2026-12-24
    "Tolka": "Tolka",  # split-2026-12-24
    "Gyda": "Gyda",  # split-2026-12-24
    "Nyda": "Nyda",  # split-2026-12-24
    "Tarko_Sale": "Tarko-Sale",  # split-2026-12-24
    "Dudinka": "Dudinka",  # split-2026-12-24
    "Karaul": "Karauł",  # split-2026-12-24
    "Khantayka": "Chantajka",  # split-2026-12-24
    "Igarka": "Igarka",  # split-2026-12-24
    "Kureyka": "Kurejka",  # split-2026-12-24
    "Tembenchi": "Tembenczi",  # split-2026-12-24
    "Chelyaba": "Czelaba",  # split-2026-12-24
    "Troitsk": "Troick",  # split-2026-12-24
    "Irbit": "Irbit",  # split-2026-12-24
    "Kostanay": "Kustanaj",  # split-2026-12-24
    "Atbasar": "Atbasar",  # split-2026-12-24
    "Kokshetau": "Kokczetaw",  # split-2026-12-24
    "Ereymentau": "Jerejmentau",  # split-2026-12-24
    "Petropavl": "Kyzyłżar",  # split-2026-12-24
    "Dzhezkazgan": "Dżezkazgan",  # split-2026-12-24
    "Omsk": "Omsk",  # split-2026-12-24
    "Karasuk": "Karasuk",  # split-2026-12-24
    "Mangyshlak": "Mangyszłak",  # split-2026-12-24
    "Beyneu": "Bejneu",  # split-2026-12-24
    "Barsuki": "Barsuki",  # split-2026-12-24
    "Karabau": "Karabau",  # split-2026-12-24
    "Tamdy": "Tamdy",  # split-2026-12-24
    "Jend": "Dżend",  # split-2026-12-24
    "Sijilmasa": "Sidżilmasa",  # split-2026-12-24
    "Figuig": "Figig",  # split-2026-12-24
    "Timimoun": "Timimun",  # split-2026-12-24
    "Laghouat": "Laghuat",  # split-2026-12-24
    "El_Golea": "Al-Kulaja",  # split-2026-12-24
    "Ouargla": "Wargla",  # split-2026-12-24
    "In_Salah": "In Salah",  # split-2026-12-24
    "Tozeur": "Tauzar",  # split-2026-12-24
    "Ghadames": "Ghadamis",  # split-2026-12-24
    "Sabha": "Sabha",  # split-2026-12-24
    "Waddan": "Waddan",  # split-2026-12-24
    "Zawila": "Zawila",  # split-2026-12-24
    "Zella": "Zella",  # split-2026-12-24
    "Awjila": "Audżila",  # split-2026-12-24
    "Kufra": "Kufra",  # split-2026-12-24
    "Siwa": "Siwa",  # split-2026-12-24
    "Asyut": "Siut",  # split-2026-12-24
    "Bahariya": "Baharija",  # split-2026-12-24
    "Dakhla": "Dachla",  # split-2026-12-24
    "Kharga": "Charga",  # split-2026-12-24
    "Faras": "Faras",  # split-2026-12-24
    "Selima": "Selima",  # split-2026-12-24
    "Saranpaul": "Saranpaul",  # split-2026-12-24
    "Karsakpay": "Karsakpaj",  # split-2026-12-24
    "Koryakov": "Koriakow",  # split-2026-12-24
    "Vazir": "Wazir",  # split-2026-12-24
    "Kungrad": "Kungrad",  # split-2026-12-24
    "Uzen": "Uzeń",  # split-2026-12-24
    "Utqiagvik": "Utkiagwik",  # split-na-2026-12-24
    "Kotzebue": "Kotzebue",  # split-na-2026-12-24
    "Umiat": "Umiat",  # split-na-2026-12-24
    "Nome": "Nome",  # split-na-2026-12-24
    "Bethel": "Bethel",  # split-na-2026-12-24
    "Dillingham": "Dillingham",  # split-na-2026-12-24
    "McGrath": "McGrath",  # split-na-2026-12-24
    "Nuklukayet": "Nuklukajet",  # split-na-2026-12-24
    "Chena": "Czena",  # split-na-2026-12-24
    "Bettles": "Bettles",  # split-na-2026-12-24
    "Arctic_Village": "Wioska Arktyczna",  # split-na-2026-12-24
    "Dawson": "Dawson",  # split-na-2026-12-24
    "Old_Crow": "Old Crow",  # split-na-2026-12-24
    "Good_Hope": "Fort Dobrej Nadziei",  # split-na-2026-12-24
    "Aklavik": "Aklawik",  # split-na-2026-12-24
    "Paulatuk": "Paulatuk",  # split-na-2026-12-24
    "Tulita": "Tulita",  # split-na-2026-12-24
    "Kugluktuk": "Kugluktuk",  # split-na-2026-12-24
    "Bathurst_Inlet": "Kingaok",  # split-na-2026-12-24
    "Contwoyto": "Contwoyto",  # split-na-2026-12-24
    "Perry_River": "Perry River",  # split-na-2026-12-24
    "Naujaat": "Naujaat",  # split-na-2026-12-24
    "Back_River": "Back River",  # split-na-2026-12-24
    "Taloyoak": "Talojoak",  # split-na-2026-12-24
    "Iglulik": "Iglulik",  # split-na-2026-12-24
    "Baker_Lake": "Qamanittuaq",  # split-na-2026-12-24
    "Arviat": "Arwiat",  # split-na-2026-12-24
    "Rankin_Inlet": "Kangiqliniq",  # split-na-2026-12-24
    "Dubawnt": "Dubawnt",  # split-na-2026-12-24
    "Brochet": "Brochet",  # split-na-2026-12-24
    "Nueltin": "Nueltin",  # split-na-2026-12-24
    "La_Ronge": "La Ronge",  # split-na-2026-12-24
    "Kuujjuaq": "Kuujjuaq",  # split-na-2026-12-24
    "Salluit": "Salluit",  # split-na-2026-12-24
    "Inukjuak": "Inukjuak",  # split-na-2026-12-24
    "Kangirsuk": "Kangirsuk",  # split-na-2026-12-24
    "Ross_River": "Ross River",  # split-na-2026-12-24
    "Fort_Simpson": "Fort Simpson",  # split-na-2026-12-24
    "Hay_River": "Hay River",  # split-na-2026-12-24
    "Lutselke": "Lutselke",  # split-na-2026-12-24
    "Fond_du_Lac": "Fond du Lac",  # split-na-2026-12-24
    "York_Factory": "York Factory",  # split-na-2026-12-24
    "Severn": "Severn",  # split-na-2026-12-24
    "Whapmagoostui": "Whapmagoostui",  # split-na-2026-12-24
    "Caniapiscau": "Caniapiscau",  # split-na-2026-12-24
    "Michikamau": "Michikamau",  # split-na-2026-12-24
    "Nichicun": "Nichicun",  # split-na-2026-12-24
    "Hail": "Hail",  # split-3-2026-12-24
    "Dumat_al-Jandal": "Dumat al-Dżandal",  # split-3-2026-12-24
    "Hajr": "Al-Jamama",  # split-3-2026-12-24
    "Dariya": "Darija",  # split-3-2026-12-24
    "Kandalaksha": "Kandałaksza",  # split-3-2026-12-24
    "Povenets": "Powieniec",  # split-3-2026-12-24
    "Kufa": "Kufa",  # split-3-2026-12-24
    "Rutba": "Rutba",  # split-3-2026-12-24
    "Yabrin": "Jabrin",  # split-3-2026-12-24
    "Bisha": "Bisza",  # split-3-2026-12-24
    "Karasjok": "Karasjok",  # split-3-2026-12-24
    "Rovaniemi": "Rovaniemi",  # split-3-2026-12-24
    "Ponoy": "Ponoj",  # split-3-2026-12-24
    "Izhma": "Iżma",  # split-3-2026-12-24
    "Choele_Choel": "Choele Choel",  # split-3-2026-12-24
}

POLISH_REGIONS = {
    "Al-Hasa": "Al-Hasa", "Maghreb": "Maghreb", "Armenia": "Armenia", "Dumnonia": "Dumnonia", "Northumbria": "Northumbria",
    "Wessex": "Wessex", "Argyll": "Argyll", "Liguria": "Liguria", "Macedonia": "Macedonia", "Munster": "Munster",
    "Leon": "Leon", "Serbia": "Serbia", "Pomorie": "Pomorie", "Austria": "Austria", "Judea": "Judea", "Nabataea": "Nabatea",
    "Fars": "Fars", "Media": "Media", "Ciscaucasia": "Przedkaukazie", "Perm": "Perm", "Tatarstan": "Tatarstan",
    "Uplands": "Wyzyny", "Syria": "Syria",
    "Yemen": "Jemen", "Hadramaut": "Hadramaut", "Dhofar": "Zufar",
    "Chimor": "Chimor",
    "Ucayali": "Ukajali",
    "Madeira": "Madeira",
    "Para": "Pará",
    "Maranhao": "Maranhão",
    "Pernambuco": "Pernambuco",
    "Anahuac": "Anahuak",
    "Sonora": "Sonora",
    "Oasisamerica": "Oazoameryka",
    "Tejas": "Tejas",
    "Great Plains": "Wielkie Równiny",
    "Mississippi": "Missisipi",
    "Coosa": "Coosa",
    "Chesapeake": "Chesapeake",
    "Iroquoia": "Irokezja",
    "Wabanaki": "Wabanaki",
    "Vinland": "Winlandia",
    "Great Lakes": "Wielkie Jeziora",
    "Hudson Bay": "Zatoka Hudsona",
    "Northern Plains": "Równiny Północne",
    "Athabasca": "Athabaska",
    "Rockies": "Góry Skaliste",
    "California": "Kalifornia",
    "Cascadia": "Kaskadia",
    "Alaska": "Alaska",
    "Hispaniola": "Hispaniola",
    "Antilles": "Antyle",
    "New Granada": "Nowa Granada",
    "Venezuela": "Wenezuela",
    "Llanos": "Llanos",
    "Muisca": "Muisca",
    "Quito": "Quito",
    "Amazonas": "Amazonia",
    "Guiana": "Gujana",
    "Saurashtra": "Saurasztra",
    "Konkan": "Konkan",
    "Deccan": "Dekan",
    "Telingana": "Telangana",
    "Karnata": "Karnata",
    "Kerala": "Kerala",
    "Tamilakam": "Tamilakam",
    "Tokharistan": "Tocharystan",
    "Kashmir": "Kaszmir",
    "Rajputana": "Radżputana",
    "Malwa": "Malwa",
    "Irtysh": "Irtysz",
    "Baraba": "Baraba",
    "Sogdiana": "Sogdiana",
    "Ferghana": "Fergana",
    "Turkestan": "Turkiestan",
    "Semirechye": "Siedmiorzecze",
    "Altishahr": "Altyszahr",
    "Zabulistan": "Zabulistan",
    "Sistan": "Sistan",
    "Punjab": "Pendżab",
    "Sindh": "Sindh",
    "Hindustan": "Hindustan",
    "Sibir": "Syberia",
    "Kipchak Steppe": "Step Kipczacki",
    "Pomerania": "Pomorze Zachodnie",
    "Lycaonia": "Likaonia",
    "Wild Fields": "Dzikie Pola",
    "Egypt": "Egipt",
    "Ifriqiya": "Ifrikija",
    "Bithynia": "Bitynia",
    "Ionia": "Jonia",
    "Hejaz": "Hidzaz",
    "Brittany": "Bretania",
    "Andalusia": "Andaluzja",
    "Low Countries": "Niderlandy",
    "Bohemia": "Czechy",
    "Scotland": "Szkocja",
    "Southern Italy": "Poludniowe Wlochy",
    "Cappadocia": "Kapadocja",
    "Georgia": "Gruzja",
    "Lombardy": "Lombardia",
    "Tripolitania": "Trypolitania",
    "Moldova": "Moldawia",
    "Transylvania": "Siedmiogrod",
    "Finland": "Finlandia",
    "Burgundy": "Burgundia",
    "Champagne": "Szampania",
    "Franconia": "Frankonia",
    "Lower Saxony": "Dolna Saksonia",
    "Swabia": "Szwabia",
    "Westphalia": "Westfalia",
    "Peloponnese": "Peloponez",
    "Ireland": "Irlandia",
    "New Castile": "Nowa Kastylia",
    "Lazio": "Lacjum",
    "Belarus": "Bialorus",
    "Lithuania": "Litwa",
    "Livonia": "Inflanty",
    "Portugal": "Portugalia",
    "Morocco": "Maroko",
    "Jazira": "Dzazira",
    "Mesopotamia": "Mezopotamia",
    "Morava": "Morawy",
    "Bulgaria": "Bulgaria", "Bosnia": "Bosnia", "Albania": "Albania", "Switzerland": "Szwajcaria",
    "Muscovy": "Moskwa",
    "Novgorod": "Nowogrod",
    "Vyatka": "Wiatka",
    "Occitania": "Oksytania",
    "Dalmatia": "Dalmacja",
    "Hungary": "Wegry",
    "Azarbaijan": "Azerbejdzan",
    "Khorasan": "Chorasan",
    "Greater Poland": "Wielkopolska",
    "Lesser Poland": "Malopolska",
    "Prussia": "Prusy",
    "Paphlagonia": "Paflagonia",
    "Ukraine": "Ukraina",
    "Ruthenia": "Rus",
    "Corsica": "Korsyka",
    "Sardinia": "Sardynia",
    "Astrakhan": "Astrachan",
    "Crimea": "Krym",
    "Kazakh Steppe": "Step Kazachski",
    "Denmark": "Dania",
    "Norway": "Norwegia",
    "Skane": "Skania",
    "Sweden": "Szwecja",
    "Sicily": "Sycylia",
    "Aragon": "Aragonia",
    "Valencia": "Walencja",
    "Thrace": "Tracja",
    "Khorezm": "Chorezm",
    "Transoxiana": "Transoksania",
    # Americas realms (2026-11-15, americas_realms.py)
    "Florida": "Floryda",
    "Acadia": "Akadia",
    "Labrador": "Labrador",
    "Yukon": "Jukon",
    "Great Slave": "Wielkie Niewolnicze",
    "Alberta": "Alberta",
    "Huasteca": "Huasteka",
    "Nuevo Leon": "Nowy León",
    "Carolinas": "Karoliny",
    "Appalachia": "Appalachy",
    "New England": "Nowa Anglia",
    "Laurentia": "Laurentia",
    "James Bay": "Zatoka Jamesa",
    "Upper Canada": "Górna Kanada",
    "Oregon": "Oregon",
    "Deseret": "Deseret",
    "Colorado": "Kolorado",
    "Assiniboia": "Asyniboja",
    "Dakota": "Dakota",
    "Llano Estacado": "Llano Estacado",
    "Chihuahua": "Chihuahua",
    "Gulf Coast": "Wybrzeże Zatoki",
    "Missouri": "Missouri",
    "Ozarks": "Ozarki",
    "Upper Mississippi": "Górna Missisipi",
    "Illinois Country": "Kraj Illinois",
    "Deep South": "Głębokie Południe",
    "Kentucky": "Kentucky",
    "Ohio Country": "Kraj Ohio",
    "Rondonia": "Rondônia",
    "Tallan": "Tallán",
    "Maranon": "Marañón",
    "Loreto": "Loreto",
    "Ceara": "Ceará",
    "Cauca": "Cauca",
    "Lower Amazon": "Dolna Amazonka",
    "Suriname": "Surinam",
    "Cibao": "Cibao",
    "Potiguara": "Potiguara",
    "Sertao": "Sertão",
    "Piaui": "Piauí",
    "Tocantins": "Tocantins",
    "Tapajos": "Tapajós",
    "Rio Negro": "Rio Negro",
    "Vaupes": "Vaupés",
    "Antioquia": "Antiokia",
    "Roraima": "Roraima",
    "Paria": "Paria",
    "Tierra Firme": "Tierra Firme",
    "Maracaibo": "Maracaibo",
    "Baixo Amazonas": "Baixo Amazonas",
    "Milano": "Mediolan",  # rb-2026-11-28
    "Emilia-Romagna": "Emilia-Romania",  # rb-2026-11-28
    "Tuscany": "Toskania",  # rb-2026-11-28
    "Bavaria": "Bawaria",  # rb-2026-11-28
    "Mangazeya": "Mangazeja",  # sib-2026-12-04
    "Narym": "Narym",  # sib-2026-12-04
    "Yenisei": "Jenisej",  # sib-2026-12-04
    "Chulym": "Czułym",  # sib-2026-12-04
    "Kuznetsk": "Kuźnieck",  # sib-2026-12-04
    "Altai": "Ałtaj",  # sib-2026-12-04
    "Upper Irtysh": "Górny Irtysz",  # sib-2026-12-04
    "Dzungaria": "Dżungaria",  # sib-2026-12-04
    "Uyghuria": "Ujguria",  # sib-2026-12-04
    "Tarim Basin": "Kotlina Tarymu",  # sib-2026-12-04
    "Anahuac": "Anahuac",  # world-2026-12-17
    "Jalisco": "Jalisco",  # world-2026-12-17
    "Nuevo Leon": "Nowe Leon",  # world-2026-12-17
    "Yucatan": "Jukatan",  # world-2026-12-17
    "Peten": "Peten",  # world-2026-12-17
    "Honduras": "Honduras",  # world-2026-12-17
    "Nicaragua": "Nikaragua",  # world-2026-12-17
    "Darien": "Darien",  # world-2026-12-17
    "Tairona": "Tairona",  # world-2026-12-17
    "Muisca": "Muiska",  # world-2026-12-17
    "Coquivacoa": "Coquivacoa",  # world-2026-12-17
    "Paria": "Paria",  # world-2026-12-17
    "Quitu": "Quitu",  # world-2026-12-17
    "Orinoco": "Orinoko",  # world-2026-12-17
    "Guiana": "Gujana",  # world-2026-12-17
    "Rio Negro": "Rio Negro",  # world-2026-12-17
    "Caqueta": "Caqueta",  # world-2026-12-17
    "Maynas": "Maynas",  # world-2026-12-17
    "Ucayali": "Ucayali",  # world-2026-12-17
    "Solimoes": "Solimoes",  # world-2026-12-17
    "Madeira": "Madeira",  # world-2026-12-17
    "Tapajos": "Tapajos",  # world-2026-12-17
    "Xingu": "Xingu",  # world-2026-12-17
    "Grao-Para": "Grao-Para",  # world-2026-12-17
    "Maranhao": "Maranhao",  # world-2026-12-17
    "Mato Grosso": "Mato Grosso",  # world-2026-12-17
    "Moxos": "Moxos",  # world-2026-12-17
    "Chimor": "Chimor",  # world-2026-12-17
    "Chinchaysuyu": "Chinchaysuyu",  # world-2026-12-17
    "Cuzco": "Cuzco",  # world-2026-12-17
    "Collasuyu": "Collasuyu",  # world-2026-12-17
    "Chiquitania": "Chiquitania",  # world-2026-12-17
    "Atacama": "Atakama",  # world-2026-12-17
    "Tucuman": "Tucuman",  # world-2026-12-17
    "Bahia": "Bahia",  # world-2026-12-17
    "Minas": "Minas",  # world-2026-12-17
    "Guanabara": "Guanabara",  # world-2026-12-17
    "Pernambuco": "Pernambuco",  # world-2026-12-17
    "Goias": "Goias",  # world-2026-12-17
    "Guayra": "Guayra",  # world-2026-12-17
    "Rio Grande": "Rio Grande",  # world-2026-12-17
    "Paraguay": "Paragwaj",  # world-2026-12-17
    "Gran Chaco": "Gran Chaco",  # world-2026-12-17
    "Rio de la Plata": "La Plata",  # world-2026-12-17
    "Banda Oriental": "Banda Oriental",  # world-2026-12-17
    "Cuyo": "Cuyo",  # world-2026-12-17
    "Chile": "Chile",  # world-2026-12-17
    "Araucania": "Araukania",  # world-2026-12-17
    "Pampas": "Pampa",  # world-2026-12-17
    "Patagonia": "Patagonia",  # world-2026-12-17
    "Tierra del Fuego": "Ziemia Ognista",  # world-2026-12-17
    "Halogaland": "Halogaland",  # towns-2026-12-18
    "Norrland": "Norrland",  # towns-2026-12-18
    "Lapland": "Laponia",  # towns-2026-12-18
    "Bjarmia": "Biarmia",  # towns-2026-12-18
    "Komi": "Komi",  # towns-2026-12-18
    "Yugra": "Jugra",  # towns-2026-12-18
    "Yamal": "Jamał",  # towns-2026-12-18
    "Hy-Brasil": "Hy-Brasil",  # towns-2026-12-18
    "Nenets Land": "Ziemia Nieńców",  # split-2026-12-24
    "Yugorsky": "Półwysep Jugorski",  # split-2026-12-24
    "Taz": "Taz",  # split-2026-12-24
    "Pur": "Pur",  # split-2026-12-24
    "Taymyr": "Tajmyr",  # split-2026-12-24
    "Putorana": "Putorana",  # split-2026-12-24
    "Iset": "Iset",  # split-2026-12-24
    "Torgai": "Torgaj",  # split-2026-12-24
    "Sary-Arka": "Sary-Arka",  # split-2026-12-24
    "Betpak-Dala": "Betpak-Dala",  # split-2026-12-24
    "Kulunda": "Kulunda",  # split-2026-12-24
    "Ustyurt": "Ustiurt",  # split-2026-12-24
    "Kyzylkum": "Kyzył-Kum",  # split-2026-12-24
    "Tafilalt": "Tafilalt",  # split-2026-12-24
    "Mzab": "Mzab",  # split-2026-12-24
    "Djerid": "Dżerid",  # split-2026-12-24
    "Fezzan": "Fezzan",  # split-2026-12-24
    "Libyan Desert": "Pustynia Libijska",  # split-2026-12-24
    "Thebaid": "Tebaida",  # split-2026-12-24
    "Nubia": "Nubia",  # split-2026-12-24
    "Inupiat Land": "Ziemia Inupiatów",  # split-na-2026-12-24
    "Yupik Land": "Ziemia Jupików",  # split-na-2026-12-24
    "Tanana": "Tanana",  # split-na-2026-12-24
    "Klondike": "Klondike",  # split-na-2026-12-24
    "Mackenzie": "Mackenzie",  # split-na-2026-12-24
    "Kitikmeot": "Kitikmeot",  # split-na-2026-12-24
    "Netsilik": "Netsilik",  # split-na-2026-12-24
    "Keewatin": "Keewatin",  # split-na-2026-12-24
    "Missinipi": "Missinipi",  # split-na-2026-12-24
    "Nunavik": "Nunavik",  # split-na-2026-12-24
    "Najd": "Nadżd",  # split-3-2026-12-24
    "Belomorie": "Białomorze",  # split-3-2026-12-24
}

# province id (without _Province) -> Polish name of the province itself (Region.displayName), Commonwealth-held only
POLISH_PROVINCES = {
    "Gniezno": "Wielkopolska",
    "Wroclaw": "Slask",
    "Krakow": "Malopolska",
    "Plock": "Mazowsze",
    "Lodz": "Ziemia Sieradzka",
    "Gdansk": "Pomorze Gdanskie",
    "Thorn": "Warmia",
    "Palanga": "Prusy",
    "Hrodna": "Ziemia Grodzienska",
    "Vilnius2": "Zmudz",
    "Vilnius": "Litwa",
    "Mensk": "Polesie Brzeskie",
    "Polotsk": "Polocczyzna",
    "Riga": "Lotwa",
    "Reval": "Estonia",
    "Curland": "Kurlandia",
    "Kiev": "Polesie",
    "Pereyaslav": "Ukraina",
    "Chernigov": "Czernihowszczyzna",
    "Oleshe": "Nizina Naddnieprzanska",
    "Zhytomyr": "Wolyn",
    "Lviv": "Ziemia Sandomierska",
    "Halych": "Rus Czerwona",
    "Prague": "Czechy",
    "Bratislava": "Morawy",
    "Sopron": "Komitat Fejer",
    "Brasov": "Siedmiogrod",
    "Szeged": "Segedyn",
    "Varad": "Nizina Wegierska",
    "Esztergom": "Zadunajsko",
    "Munkacs": "Ziemia Nitrzanska",
    "Kassa": "Kotlina Karpacka",
    "Baia": "Besarabia",
    "Targoviste": "Multany",
    "Smolensk": "Smolenszczyzna",
    "Stettin": "Pomorze Zachodnie",
    "Pskov": "Pskow",
    "Novgorod": "Nowogrod",
    "Vitebsk": "Ziemia Minska",
    "Poltava": "Slobodzka Ukraina",
    "Leszno": "Wschowa",  # towns-2026-12-18
}

RULESETS = {
    "gondor": ("dunedain", "Gondor"), "arnor": ("dunedain", "Arnor"), "amroth": ("dunedain", "Dol Amroth"),
    "adunaim": ("dunedain", "Adunaim"),
    "rohan": ("northmen", "Rohan"), "dale": ("northmen", "Dale"), "eriador": ("northmen", "Eriador"),
    "thorns": ("northmen", "Thorns"), "dominion": ("angmari", "Angmar"), "rhun": ("northmen", "Rhun"),
    "yrch": ("orcs", "Yrch"), "uruks": ("orcs", "Uruks"), "goblins": ("orcs", "Goblins"), "ondonti": ("orcs", "Ondonti"),
    "tanarukk": ("orcs", "Tanarukk"),
    "eldar": ("elves", "Eldar"), "silvan": ("elves", "Sindar"), "galadhrim": ("elves", "Galadhrim"),
    "norgebor": ("dwarves", "Norgebor"), "alpenluin": ("dwarves", "Altishar-Luin"), "svart": ("dwarves", "Svartalfar"),
    "harad": ("southmen", "Harad"),
    "laconum": ("dwarves", "Lacun-um"),
    "europa": ("europa", "Europa"), "imperium": ("imperium", "Imperium of Man"),
    "commonwealth": ("commonwealth", "Poland"),
    # Middle-earth factions (plan 4, 2026-11-24): their title style by people; own ladders for the Noldor (fascist
    # state), Dunland (tribal confederation) and Khand (horde) - user 2026-11-25
    "lindon": ("elves", "Lindon"), "noldor": ("noldor", "Noldor"), "scros": ("orcs", "Scros"),
    "duergar": ("dwarves", "Duergar"), "dunland": ("tribes", "Dunland"), "variags": ("horde", "Khand"),
    "anduin": ("northmen", "Anduin Vale"), "rhudaur": ("norse", "Rhudaur"),
    "numeriil": ("republic", "Numeriil"), "sudmerigo": ("crown", "Sudmerigo"),          # new_realms, 2026-12-18
}
# region name -> capital region id (overrides the "largest starting settlement" rule)
CAPITALS = {
    "Lithuania": "Vilnius2_Province", "Greater Poland": "Gniezno_Province", "Moldova": "Baia_Province",
    "Peloponnese": "Corinth_Province", "Valencia": "Valencia_Province", "Yemen": "Sanaa_Province",
    "Pomerania": "Stettin_Province",
    "Ceara": "Crateus_Province",   # ME plan 5: keep the realm id (Codo became a large town after the last regeneration)
    "Milano": "Milan_Province",  # rb-2026-11-28
    "Emilia-Romagna": "Venice_Province",  # rb-2026-11-28
    "Tuscany": "Florence_Province",  # rb-2026-11-28
    "Liguria": "Genoa_Province",  # rb-2026-11-28
    "Lazio": "Rome_Province",  # rb-2026-11-28
    "Dalmatia": "Zagreb_Province",  # rb-2026-11-28
    "Bosnia": "Bobovac_Province",  # rb-2026-11-28
    "Bavaria": "Munich_Province",  # rb-2026-11-28
    "Mangazeya": "Mangazeya_Province",  # sib-2026-12-04
    "Narym": "Narym_Province",  # sib-2026-12-04
    "Yenisei": "Yeniseysk_Province",  # sib-2026-12-04
    "Chulym": "Tomsk_Province",  # sib-2026-12-04
    "Kuznetsk": "Kuznetsk_Province",  # sib-2026-12-04
    "Altai": "Biysk_Province",  # sib-2026-12-04
    "Upper Irtysh": "Ust_Kamenogorsk_Province",  # sib-2026-12-04
    "Dzungaria": "Chuguchak_Province",  # sib-2026-12-04
    "Uyghuria": "Beshbalik_Province",  # sib-2026-12-04
    "Tarim Basin": "Kucha_Province",  # sib-2026-12-04
    "Anahuac": "Tenochtitlan_Province",  # world-2026-12-17
    "Jalisco": "Tonallan_Province",  # world-2026-12-17
    "Nuevo Leon": "Monterrey_Province",  # world-2026-12-17
    "Yucatan": "Tho_Province",  # world-2026-12-17
    "Peten": "Tikal_Province",  # world-2026-12-17
    "Honduras": "Copan_Province",  # world-2026-12-17
    "Nicaragua": "Nagarando_Province",  # world-2026-12-17
    "Darien": "Veragua_Province",  # world-2026-12-17
    "Tairona": "Tairona_Province",  # world-2026-12-17
    "Muisca": "Bacata_Province",  # world-2026-12-17
    "Coquivacoa": "Maracaibo_Province",  # world-2026-12-17
    "Paria": "Caracas_Province",  # world-2026-12-17
    "Quitu": "Quito_Province",  # world-2026-12-17
    "Orinoco": "Angostura_Province",  # world-2026-12-17
    "Guiana": "Essequibo_Province",  # world-2026-12-17
    "Rio Negro": "Manaos_Province",  # world-2026-12-17
    "Caqueta": "Florencia_Province",  # world-2026-12-17
    "Maynas": "Maynas_Province",  # world-2026-12-17
    "Ucayali": "Ucayali_Province",  # world-2026-12-17
    "Solimoes": "Tefe_Province",  # world-2026-12-17
    "Madeira": "Aripuana_Province",  # world-2026-12-17
    "Tapajos": "Tapajos_Province",  # world-2026-12-17
    "Xingu": "Altamira_Province",  # world-2026-12-17
    "Grao-Para": "Mairi_Province",  # world-2026-12-17
    "Maranhao": "Upaon_Province",  # world-2026-12-17
    "Mato Grosso": "Cuiaba_Province",  # world-2026-12-17
    "Moxos": "Moxos_Province",  # world-2026-12-17
    "Chimor": "Chan_Chan_Province",  # world-2026-12-17
    "Chinchaysuyu": "Pachacamac_Province",  # world-2026-12-17
    "Cuzco": "Cuzco_Province",  # world-2026-12-17
    "Collasuyu": "Tiwanaku_Province",  # world-2026-12-17
    "Chiquitania": "Samaipata_Province",  # world-2026-12-17
    "Atacama": "Arica_Province",  # world-2026-12-17
    "Tucuman": "Tucuman_Province",  # world-2026-12-17
    "Bahia": "Kirimure_Province",  # world-2026-12-17
    "Minas": "Vila_Rica_Province",  # world-2026-12-17
    "Guanabara": "Guanabara_Province",  # world-2026-12-17
    "Pernambuco": "Olinda_Province",  # world-2026-12-17
    "Goias": "Goias_Province",  # world-2026-12-17
    "Guayra": "Guayra_Province",  # world-2026-12-17
    "Rio Grande": "Desterro_Province",  # world-2026-12-17
    "Paraguay": "Asuncion_Province",  # world-2026-12-17
    "Gran Chaco": "Pilcomayo_Province",  # world-2026-12-17
    "Rio de la Plata": "Querandi_Province",  # world-2026-12-17
    "Banda Oriental": "Charrua_Province",  # world-2026-12-17
    "Cuyo": "Huentota_Province",  # world-2026-12-17
    "Chile": "Mapocho_Province",  # world-2026-12-17
    "Araucania": "Penco_Province",  # world-2026-12-17
    "Pampas": "Huecufu_Province",  # world-2026-12-17
    "Patagonia": "Aonikenk_Province",  # world-2026-12-17
    "Tierra del Fuego": "Kaweskar_Province",  # world-2026-12-17
    "Halogaland": "Nidaros_Province",  # towns-2026-12-18
    "Norrland": "Umea_Province",  # towns-2026-12-18
    "Lapland": "Tornea_Province",  # towns-2026-12-18
    "Bjarmia": "Pustozersk_Province",  # towns-2026-12-18
    "Komi": "Cherdyn_Province",  # towns-2026-12-18
    "Yugra": "Berezov_Province",  # towns-2026-12-18
    "Yamal": "Obdorsk_Province",  # towns-2026-12-18
    "Hy-Brasil": "Hy_Brasil_Province",  # towns-2026-12-18
    "Nenets Land": "Yar_Sale_Province",  # split-2026-12-24
    "Yugorsky": "Kara_Province",  # split-2026-12-24
    "Taz": "Khalmer_Sede_Province",  # split-2026-12-24
    "Pur": "Nyda_Province",  # split-2026-12-24
    "Taymyr": "Dudinka_Province",  # split-2026-12-24
    "Putorana": "Igarka_Province",  # split-2026-12-24
    "Iset": "Chelyaba_Province",  # split-2026-12-24
    "Torgai": "Kostanay_Province",  # split-2026-12-24
    "Sary-Arka": "Kokshetau_Province",  # split-2026-12-24
    "Betpak-Dala": "Dzhezkazgan_Province",  # split-2026-12-24
    "Kulunda": "Omsk_Province",  # split-2026-12-24
    "Ustyurt": "Mangyshlak_Province",  # split-2026-12-24
    "Kyzylkum": "Tamdy_Province",  # split-2026-12-24
    "Tafilalt": "Sijilmasa_Province",  # split-2026-12-24
    "Mzab": "Laghouat_Province",  # split-2026-12-24
    "Djerid": "Tozeur_Province",  # split-2026-12-24
    "Fezzan": "Sabha_Province",  # split-2026-12-24
    "Libyan Desert": "Awjila_Province",  # split-2026-12-24
    "Thebaid": "Luxor_Province",  # split-2026-12-24
    "Nubia": "Faras_Province",  # split-2026-12-24
    "Inupiat Land": "Utqiagvik_Province",  # split-na-2026-12-24
    "Yupik Land": "Bethel_Province",  # split-na-2026-12-24
    "Tanana": "Yukon_Province",  # split-na-2026-12-24
    "Klondike": "Dawson_Province",  # split-na-2026-12-24
    "Mackenzie": "Good_Hope_Province",  # split-na-2026-12-24
    "Kitikmeot": "Kugluktuk_Province",  # split-na-2026-12-24
    "Netsilik": "Naujaat_Province",  # split-na-2026-12-24
    "Keewatin": "Baker_Lake_Province",  # split-na-2026-12-24
    "Missinipi": "Brochet_Province",  # split-na-2026-12-24
    "Nunavik": "Kuujjuaq_Province",  # split-na-2026-12-24
    "Najd": "Hail_Province",  # split-3-2026-12-24
    "Belomorie": "Kem_Province",  # split-3-2026-12-24
}
# (settlement, settlement whose cluster it joins): applied after clustering
MOVES = [("Sopron", "Prague"), ("Nicosia", "Malatya"), ("Zagreb", "Zara"), ("Oleshe", "Kiev")]
# one-province realms (2026-11-14, renaissance school: nations with units of their own)
SINGLE_OK = {"Bobovac_Province", "Durazzo_Province", "Bern_Province",
             # ME plan 4 review (2026-11-24): leftover Americas provinces whose realm-mates went with the cut; joined to
             # Morocco / Tripolitania by sea distance they changed Morocco's realm id (the Almohad protectorate key)
             "Veracruz_Province"}
CHECK_CONNECTED = {x + "_Province" for x in ("Sopron", "Regensburg", "Nis", "Sofia", "Florence", "Zagreb", "Prague")}
PURSE_TIERS = [0, 10, 25, 50, 75, 100, 125]

# ---- dominion ranks (docs/features/2026-12-02-realm-dominions-design.md): the Commonwealth's ladder above the base ranks.
# (id, name, genitive, continent, sources); a source is a faction id (its cores) or ("prot", nation) = the realm regions of
# that protectorate nation (script/ss63/protectorate_data.nut)
# continents: (id, nominative, genitive, culmination title); the nominative is for the held-lands tooltip and letters
CONTINENTS = [("slowianszczyzna", "Słowiańszczyzna", "Słowiańszczyzny", "Cesarz Słowiańszczyzny"),
              ("europa", "Europa", "Europy", "Augustus Europy"),
              ("wschod", "Wschód", "Wschodu", "Imperator Wschodu"), ("srodziemie", "Śródziemie", "Śródziemia", "Pan Śródziemia"),
              ("nowy_swiat", "Nowy Świat", "Nowego Świata", "Poskromiciel Nowego Świata")]
DOMINIONS = [
    ("rus", "Ruś Kijowska", "Rusi Kijowskiej", "slowianszczyzna", ["rohan"]),  # not "Ruś": the ruthenia union label
    ("nowogrod", "Nowogród", "Nowogrodu", "slowianszczyzna", ["dale"]),
    ("wolga", "Wołga", "Powołża", "slowianszczyzna", ["thorns"]),
    ("balkany", "Bałkany", "Bałkanów", "slowianszczyzna", [("prot", "serbia"), ("prot", "bulgaria"), ("prot", "croatia")]),
    ("czechy", "Czechy", "Czech", "slowianszczyzna", [("prot", "bohemia")]),
    ("francja", "Francja", "Francji", "europa", ["eldar"]),
    ("brytania", "Brytania", "Brytanii", "europa", ["silvan"]),
    ("hiszpania", "Hiszpania", "Hiszpanii", "europa", ["arnor", "galadhrim"]),
    ("italia", "Italia", "Italii", "europa", ["gondor"]),
    ("germania", "Germania", "Germanii", "europa", ["europa"]),
    ("skandynawia", "Skandynawia", "Skandynawii", "europa", ["norgebor"]),
    ("hellada", "Hellada", "Hellady", "europa", ["laconum"]),
    ("bizancjum", "Bizancjum", "Bizancjum", "europa", ["amroth"]),
    ("kaukaz", "Kaukaz", "Kaukazu", "wschod", ["eriador"]),
    ("turan", "Turan", "Turanu", "wschod", ["rhun"]),
    ("tarym", "Tarym", "Tarymu", "wschod", ["alpenluin"]),
    ("syberia", "Syberia", "Syberii", "wschod", ["ondonti"]),
    ("indie", "Indie", "Indii", "wschod", ["goblins"]),
    ("arabia", "Arabia", "Arabii", "wschod", ["harad"]),
    ("lindon", "Lindon", "Lindonu", "srodziemie", ["lindon"]),
    ("noldor", "Noldor", "Noldoru", "srodziemie", ["noldor"]),
    ("duergar", "Duergar", "Duergaru", "srodziemie", ["duergar"]),
    ("dunland", "Dunland", "Dunlandu", "srodziemie", ["dunland"]),
    ("anduin", "Anduin", "Anduinu", "srodziemie", ["anduin"]),
    ("adunaim", "Adunaim", "Adunaimu", "srodziemie", ["adunaim"]),
    ("rhudaur", "Rhudaur", "Rhudauru", "nowy_swiat", ["rhudaur"]),     # Hudson Bay since the faction moves (2026-12-18)
    ("svart", "Svart", "Svartu", "nowy_swiat", ["svart"]),
    ("uruks", "Uruks", "Uruków", "nowy_swiat", ["uruks"]),
    ("yrch", "Yrch", "Yrchów", "nowy_swiat", ["yrch"]),
    ("dominion", "Dominion", "Dominium", "nowy_swiat", ["dominion"]),
    ("variags", "Variags", "Wariagów", "srodziemie", ["variags"]),     # Rhûn (Middle-earth) since the faction moves
]
# faction moves (2026-12-18): a dominion named after a land (Francja, Italia, Ruś...) keeps that land, built from the
# faction cores as they were before the moves (the named lands); a dominion named after a people follows the faction
# to its new home. A shuffled start (start_shuffle.nut) moves no dominion: Yrch on Goblin land would double Indie
FOLLOW = {"lindon", "noldor", "duergar", "dunland", "anduin", "adunaim", "rhudaur", "svart", "uruks", "yrch", "dominion",
          "variags"}
# dark peoples are slaughtered, not ruled (user 2026-12-03): orc (orcish in this mod), demon/undead (evil), beast and
# Angmar faiths, plus the evil Noldor and the bad dwarves; their dominion names the people slain
PURGE_FAITHS = {"orcish", "evil", "beastmen", "angmari"}
PURGE_FACTIONS = {"noldor", "duergar", "svart"}
PEOPLE = {"indie": "Goblinów", "syberia": "Ondontich", "uruks": "Uruków", "yrch": "Yrchów", "rhudaur": "Rhudaurczyków",
          "dominion": "Angmarczyków", "noldor": "Noldorów", "duergar": "Duergarów", "svart": "Svartalfów"}
PROT_NUT = os.path.join(MOD, "script", "ss63", "protectorate_data.nut")
SM_FACTIONS = os.path.join(DATA, "descr_sm_factions.txt")


def faction_faiths():
    t = open(SM_FACTIONS, encoding="latin-1").read()
    out = {}
    for b in re.split(r"\n(?=faction\s)", t):
        m = re.match(r"faction\s+(\w+)", b)
        r = re.search(r"(?m)^religion\s+(\S+)", b)
        if m and r:
            out[m.group(1)] = r.group(1)
    return out


def prot_regions():
    t = open(PROT_NUT, encoding="utf-8").read()
    return {m.group(1): re.findall(r'"([^"]+)"', m.group(2)) for m in re.finditer(
        r'(?m)^    (\w+) = \{ label = "[^"]*", title = "[^"]*", res = "[^"]*", regions = \[([^\]]*)\] \}', t)}


def build_dominions(cores, rows, land_cores):
    """id -> {name, gen, continent, kind, people, provinces}; land_cores: the cores before the faction moves"""
    region_provs = {r["capital"].replace("_Province", ""): r["provinces"] for r in rows}
    prot = prot_regions()
    faith = faction_faiths()
    out = {}
    for did, name, gen, cont, sources in DOMINIONS:
        provs, facs = [], []
        for s in sources:
            if isinstance(s, tuple):
                provs += [p for reg in prot[s[1]] for p in region_provs[reg]]
            else:
                provs += (cores if did in FOLLOW else land_cores)[s]
                facs.append(s)
        purge = any(faith.get(f) in PURGE_FAITHS or f in PURGE_FACTIONS for f in facs)
        out[did] = dict(name=name, gen=gen, continent=cont, kind="purge" if purge else "rule",
                        people=PEOPLE.get(did, "") if purge else "", provinces=list(dict.fromkeys(provs)))
        assert out[did]["provinces"], did
        assert (out[did]["kind"] == "purge") == (did in PEOPLE), (did, out[did]["kind"])
    return out


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def read_text_table(path):
    t = {}
    with open(path, encoding="utf-16") as f:
        for line in f:
            m = re.match(r"\s*\{([^}]+)\}(.*)", line)
            if m:
                t[m.group(1)] = m.group(2).strip()
    return t


def parse_regions():
    regs, cur = [], None
    with open(os.path.join(BASE, "descr_regions.txt"), encoding="utf-8", errors="replace") as f:
        for l in f:
            if not l.strip() or l.startswith(";"):
                continue
            if l[0] not in " \t":
                cur = [l.strip()]
                regs.append(cur)
            else:
                cur.append(l.strip())
    out = []
    for r in regs:
        if len(r) < 7 or not r[1].startswith("legion:"):
            continue  # Wasteland_Province
        rgb = tuple(int(x) for x in r[5].split())
        out.append({"id": r[0], "legion": r[1].split(":")[1].strip(), "settlement": r[2],
                    "creator": r[3], "rgb": rgb, "res": [x.strip() for x in r[6].split(",")]})
    return out


def parse_strat():
    text = open(STRAT, encoding="utf-8", errors="replace").read()
    levels = {}
    for m in re.finditer(r"^settlement\s*\{\s*level\s+(\S+)\s+region\s+(\S+)", text, re.M):
        lv = m.group(1)
        levels[m.group(2)] = LEVELS.index(lv) if lv in LEVELS else 0
    factions = set(re.findall(r"^faction\t(\w+),", text, re.M))
    return levels, factions


def adjacency(regs):
    img = np.array(Image.open(os.path.join(BASE, "map_regions.tga")).convert("RGB"))
    H, W, _ = img.shape
    key = img[:, :, 0].astype(np.int64) * 65536 + img[:, :, 1].astype(np.int64) * 256 + img[:, :, 2]
    col = {}
    for r in regs:
        k = r["rgb"][0] * 65536 + r["rgb"][1] * 256 + r["rgb"][2]
        assert k not in col, "duplicate colour " + r["id"]
        col[k] = r["id"]
    idm = np.full((H, W), -1, dtype=np.int32)
    ids = [r["id"] for r in regs]
    index = {i: n for n, i in enumerate(ids)}
    for k, i in col.items():
        idm[key == k] = index[i]
    missing = [i for i in ids if not (idm == index[i]).any()]
    adj = collections.defaultdict(set)
    for a, b in ((idm[:, :-1], idm[:, 1:]), (idm[:-1, :], idm[1:, :])):
        m = (a != b) & (a >= 0) & (b >= 0)
        for x, y in set(zip(a[m].tolist(), b[m].tolist())):
            adj[ids[x]].add(ids[y]); adj[ids[y]].add(ids[x])
    return adj, idm, ids, missing


def near_neighbours(idm, ids, rid, exclude):
    """Fallback for island provinces: dilate the region's mask until it touches another region."""
    mask = idm == ids.index(rid)
    for _ in range(40):
        m = mask.copy()
        m[1:, :] |= mask[:-1, :]; m[:-1, :] |= mask[1:, :]; m[:, 1:] |= mask[:, :-1]; m[:, :-1] |= mask[:, 1:]
        m[1:, 1:] |= mask[:-1, :-1]; m[:-1, :-1] |= mask[1:, 1:]; m[1:, :-1] |= mask[:-1, 1:]; m[:-1, 1:] |= mask[1:, :-1]
        mask = m
        hit = set(np.unique(idm[mask]).tolist()) - {-1, ids.index(rid)}
        hit = {ids[h] for h in hit if ids[h] not in exclude}
        if hit:
            return hit
    return set()


def main(argv=None):
    argv = sys.argv if argv is None else argv
    apply = "--apply" in argv
    regs = parse_regions()
    NREG = len(regs)   # was a hard 249; new regions were added on 2026-11-13
    by_id = {r["id"]: r for r in regs}
    by_set = {r["settlement"]: r["id"] for r in regs}
    assert len(by_set) == NREG
    levels, factions = parse_strat()
    names = read_text_table(os.path.join(DATA, "text", "imperial_campaign_regions_and_settlement_names.txt"))
    warnings = []
    adj, idm, ids, missing = adjacency(regs)
    if missing:
        warnings.append("regions with no pixels in map_regions.tga: " + ", ".join(missing))
    for r in regs:
        if r["id"] not in adj:
            warnings.append(f"no land neighbour: {r['id']} ({r['legion']})")

    def rid(settlement):
        if settlement in by_set:
            return by_set[settlement]
        if settlement + "_Province" in by_id:   # e.g. Aland (settlement Kastelholm)
            return settlement + "_Province"
        raise SystemExit("unknown settlement " + settlement)

    # ---------- provinces ----------
    provinces = {}
    for r in regs:
        p = {"settlement": r["settlement"], "legion": r["legion"]}
        hid = [x for x in r["res"] if x in factions]
        if hid:
            p["hidden"] = hid[0]
        provinces[r["id"]] = p

    def disp(i):
        s = by_id[i]["settlement"]
        return names.get(i, i), names.get(s, s)

    # ---------- cores ----------
    def leg(*ls):
        return [r["id"] for r in regs if r["legion"] in ls]

    def sett(*ss):
        return [rid(s) for s in ss]

    def bfs_order(sources, allowed):
        seen, order, frontier = set(sources), [], list(sources)
        while frontier:
            nxt = []
            for s in frontier:
                for n in sorted(adj[s]):
                    if n in allowed and n not in seen:
                        seen.add(n); order.append(n); nxt.append(n)
            frontier = nxt
        return order

    ADDED_SETTS = ("Sligo", "Carrickfergus", "Norwich", "Cadiz", "Heraclea", "Amasya", "Samsun", "Bratslav", "Akkerman",
                   "Bobovac", "Troyes", "Poitiers", "Lubeck", "Konstanz", "Regensburg", "Vitebsk", "Sirte", "Tobruk",
                   "Kursk", "Yelets", "Poltava", "Izium", "Maghas", "Hormuz", "Hamar", "Elverum",
                   "Merv", "Herat", "Bukhara", "Samarkand", "Tashkent", "Akhsikath", "Balkh", "Kabul", "Ghazni", "Kandahar", "Zaranj", "Peshawar", "Srinagar", "Lahore", "Multan", "Delhi", "Mansura", "Debal", "Kalat", "Ajmer", "Kannauj", "Kashgar", "Khotan", "Aksu", "Balasagun", "Taraz", "Otrar", "Almaliq", "Ulytau", "Yangikent", "Kurgan", "Isker", "Kimak",
                   "Altamira", "Belem", "Cajamarca", "Chachapoyas", "Chan_Chan", "Fortaleza", "Guayaquil", "Iquitos", "Manaus", "Maraba", "Natal", "Olinda", "Porto_Velho", "Pucallpa", "Santarem", "Sao_Luis", "Tefe", "Teresina", "Tomebamba", "Tumbes",
                   "Angostura", "Antioquia", "Anuradhapura", "Apure", "Athabasca", "Aztalan", "Bacata", "Barinas", "Boa_Vista", "Boriken", "Caddo", "Cahokia", "Calicut", "Caqueta", "Caracas", "Cartagena", "Cayenne", "Celilo", "Chanda", "Coro", "Cubanacan", "Culiacan", "Cumana", "Devagiri", "Emerald_Mound", "Etowah", "Etzanoa", "Goa", "Hampi", "Higuey", "Hochelaga", "Kalyani", "Kanchipuram", "Karankawa", "Kitchi", "Kjipuktuk", "Kodiak", "Kollam", "Kyk_over_al", "Leifsbudir", "Loreto", "Lovelock", "Macapa", "Madurai", "Maguana", "Manahatta", "Mangalore", "Maracaibo", "Michilimackinac", "Mitu", "Moose_Factory", "Mound_Key", "Moundville", "Nain", "Napi", "Ocale", "Ohlone", "On_a_Slant", "Onondaga", "Ossossane", "Ozette", "Pacaraima", "Paquime", "Paramaribo", "Patuxet", "Pawnee", "Popayan", "Pueblo_Bonito", "Quito", "Red_River", "Riohacha", "Sao_Gabriel", "Sitka", "Snaketown", "Somnath", "Sopara", "Spiro", "Stadacona", "SunWatch", "Surat", "Syuxtun", "Tairona", "Tamtoc", "Tenochtitlan", "Thanjavur", "Tinde", "Unalakleet", "Ures", "Vengi", "Wanuskewin", "Warangal", "Werowocomoco", "Wind_River", "Xamayca", "Xaragua", "Yukon", "Yuta",
                   "Tyumen", "Palisor", "Hildorien", "Tara", "Ishim", "Orocarni", "Akmola", "Semey", "Turgay", "Karkaraly", "Cuivienen", "Kayalyk", "Nasaf", "Khujand", "Osh", "Bamyan", "Maymana", "Faizabad", "Firozkoh", "Shal", "Kech", "Uch", "Gilgit", "Thanesar", "Gwalior", "Ujjain", "Anhilwara", "Jaisalmer", "Chittor", "Bhuj", "Yarkand", "Tumshuq",
                   "Zabid", "Sanaa", "Aden", "Shibam", "Shihr", "Qishn", "Zafar", "Sur",
                   # denser Americas (2026-11-15)
                   "Philadelphia", "Washington", "New_Orleans", "Chicago", "Detroit", "Minneapolis", "Houston", "Dallas", "Toronto", "Guadalajara", "Monterrey", "Cali", "Pittsburgh", "Charlotte", "Charleston", "Miami", "Nashville", "Memphis", "Louisville", "Cleveland", "Indianapolis", "Milwaukee", "Kansas_City", "San_Antonio", "Salt_Lake_City", "San_Diego", "Ottawa", "Vancouver", "Veracruz", "Barranquilla", "Maceio", "Raleigh", "Mobile", "Jackson", "Little_Rock", "Columbus", "Des_Moines", "Omaha", "Oklahoma_City", "Las_Vegas", "Spokane", "Boise", "Billings", "Calgary", "Edmonton", "Anchorage", "Acapulco", "Morelia", "San_Luis_Potosi", "Durango", "Chihuahua", "Bucaramanga", "Barquisimeto", "Piura", "Chiclayo", "Rio_Branco", "Imperatriz", "Juazeiro_do_Norte", "Campina_Grande", "Petrolina", "Bangor", "Macon", "Montgomery", "Duluth", "Springfield_MO", "Fargo", "Rapid_City", "Lubbock", "Sudbury", "Thunder_Bay", "Regina", "Whitehorse", "Matamoros", "Pasto", "Puerto_Ayacucho", "Esmeraldas", "Manta", "Tarapoto", "Huanuco", "Cruzeiro_do_Sul", "Parintins", "Itaituba", "Araguaina", "Palmas", "Balsas", "Parnaiba", "Sobral", "Mossoro", "Lansing", "Cedar_Rapids", "North_Platte", "Dodge_City", "Medford", "Kenora", "Sept_Iles", "Schefferville", "Chibougamau", "Thompson", "The_Pas", "Grande_Prairie", "Prince_Rupert", "Fort_Nelson", "Attawapiskat", "Pickle_Lake", "Radisson", "Yopal", "San_Jose_Guaviare", "Puerto_Inirida", "Leticia", "Tumeremo", "San_Carlos_RN", "La_Esmeralda", "Apoera", "Atalaya", "Eirunepe", "Barcelos", "Manicore", "Jacareacanga", "Breves", "Paragominas", "Redencao", "Sao_Felix", "Novo_Progresso", "Guajara_Mirim", "Bacabal", "Picos", "Paulo_Afonso", "Sao_Raimundo", "Havana", "Santo_Domingo", "Port_au_Prince", "Santiago_de_Cuba", "San_Juan", "Kingston", "Cap_Haitien", "Camaguey", "Port_of_Spain", "Santiago_Caballeros", "Ponce", "Nassau", 
                   "Mangazeya", "Turukhansk", "Verkhneimbatsk", "Vakh", "Narym", "Ketsk", "Yartsevo", "Makovsky", "Yeniseysk", "Tomsk", "Mariinsk", "Achinsk", "Kolyvan", "Barnaul", "Kuznetsk", "Biysk", "Ulala", "Katon_Karagay", "Kosh_Agach", "Zmeinogorsk", "Ust_Kamenogorsk", "Zaysan", "Altay", "Chuguchak", "Karamay", "Manas", "Beshbalik", "Turpan", "Kucha", "Karashahr", "Cherchen", "Ondontian_Folly",
                   "Tenochtitlan", "Tzintzuntzan", "Zaachila", "Tonallan", "Chicomoztoc", "Guadiana", "Monterrey", "Coahuila", "Tamuin", "Tho", "Chetumal", "Champoton", "Tikal", "Iximche", "Chiapan", "Copan", "Comayagua", "Mosquitia", "Nagarando", "Guarco", "Veragua", "Panama", "Tairona", "Zenu", "Antioquia", "Bacata", "Hunza", "Popayan", "Maracaibo", "Coro", "Timotes", "Caracas", "Cumana", "Apure", "Quito", "Tomebamba", "Tumbes", "Angostura", "Atures", "Guaviare", "Essequibo", "Surinen", "Cayenne", "Pacaraima", "Manaos", "Mariua", "Rio_Branco", "Marabitanas", "Florencia", "Vaupes", "Putumayo", "Maynas", "Canelos", "Moyobamba", "Ucayali", "Jurua", "Manu", "Tefe", "Yurimaguas", "Tapaua", "Aripuana", "Jamari", "Aquiri", "Tapajos", "Munduruku", "Trombetas", "Altamira", "Kayapo", "Cachimbo", "Mairi", "Macapa", "Maraba", "Upaon", "Pastos_Bons", "Piaui", "Cuiaba", "Kuhikugu", "Juruena", "Pareci", "Moxos", "Mamore", "Chan_Chan", "Cajamarca", "Huanuco", "Pachacamac", "Huamanga", "Nazca", "Cuzco", "Arequipa", "Tiwanaku", "Oruro", "Chuquisaca", "Potosi", "Samaipata", "Chiquitos", "Xarayes", "Arica", "Atacama", "Copiapo", "Tucuman", "Salta", "Famatina", "Kirimure", "Ilheus", "Pindorama", "Vila_Rica", "Tejuco", "Goitaca", "Guanabara", "Piratininga", "Olinda", "Potengi", "Mucuripe", "Opara", "Goias", "Natividade", "Araguaia", "Paracatu", "Guayra", "Tiete", "Curitiba", "Desterro", "Viamao", "Tape", "Asuncion", "Itatin", "Itapua", "Pilcomayo", "Toba", "Abipon", "Querandi", "Santa_Fe", "Comechingon", "Charrua", "Yapeyu", "Huentota", "Payun", "Rankul", "Mapocho", "Coquimbo", "Penco", "Ainil", "Melipulli", "Huecufu", "Tandil", "Neuquen", "Aonikenk", "Chonk", "Chubut", "Aysen", "Kaweskar", "Selknam",
                   "Nidaros", "Tromso", "Umea", "Froson", "Tornea", "Kola", "Kem", "Pustozersk", "Mezen", "Ust_Tsilma", "Cherdyn", "Ust_Sysolsk", "Berezov", "Pelym", "Surgut", "Obdorsk", "Nadym", "Hy_Brasil", "Saint_Brendan", "Antillia", "Saint_Johns", "Uleaborg", "Viborg", "Leszno", "Calais",
                   "Yar_Sale", "Seyakha", "Kara", "Khabarovo", "Khalmer_Sede", "Sidorovsk", "Tolka", "Gyda", "Nyda", "Tarko_Sale", "Dudinka", "Karaul", "Khantayka", "Igarka", "Kureyka", "Tembenchi", "Chelyaba", "Troitsk", "Irbit", "Kostanay", "Atbasar", "Kokshetau", "Ereymentau", "Petropavl", "Dzhezkazgan", "Omsk", "Karasuk", "Mangyshlak", "Beyneu", "Barsuki", "Karabau", "Tamdy", "Jend", "Sijilmasa", "Figuig", "Timimoun", "Laghouat", "El_Golea", "Ouargla", "In_Salah", "Tozeur", "Ghadames", "Sabha", "Waddan", "Zawila", "Zella", "Awjila", "Kufra", "Siwa", "Asyut", "Bahariya", "Dakhla", "Kharga", "Faras", "Selima", "Saranpaul", "Karsakpay", "Koryakov", "Vazir", "Kungrad", "Uzen",
                   "Utqiagvik", "Kotzebue", "Umiat", "Nome", "Bethel", "Dillingham", "McGrath", "Nuklukayet", "Chena", "Bettles", "Arctic_Village", "Dawson", "Old_Crow", "Good_Hope", "Aklavik", "Paulatuk", "Tulita", "Kugluktuk", "Bathurst_Inlet", "Contwoyto", "Perry_River", "Naujaat", "Back_River", "Taloyoak", "Iglulik", "Baker_Lake", "Arviat", "Rankin_Inlet", "Dubawnt", "Brochet", "Nueltin", "La_Ronge", "Kuujjuaq", "Salluit", "Inukjuak", "Kangirsuk", "Ross_River", "Fort_Simpson", "Hay_River", "Lutselke", "Fond_du_Lac", "York_Factory", "Severn", "Whapmagoostui", "Caniapiscau", "Michikamau", "Nichicun",
                   "Hail", "Dumat_al-Jandal", "Hajr", "Dariya", "Kandalaksha", "Povenets", "Kufa", "Rutba", "Yabrin", "Bisha", "Karasjok", "Rovaniemi", "Ponoy", "Izhma", "Choele_Choel")   # added 2026-11-13: never in faction cores; + Siberia sib-2026-12-04; + the Americas world-2026-12-17; + towns-2026-12-18; + split-2026-12-24; + split-na-2026-12-24; + split-3-2026-12-24
    mosc = set(leg("Moscovia")) - {s + "_Province" for s in ADDED_SETTS}
    reval, novg, pskov = rid("Reval"), rid("Novgorod"), rid("Pskov")
    thorn_mosc = [novg, pskov]
    for n in bfs_order([reval, novg], mosc):
        if len(thorn_mosc) >= 8:
            break
        if n not in thorn_mosc:
            thorn_mosc.append(n)
    IBERIA = sett("Leon", "Toledo", "Salamanca", "Burgos", "Madrid", "Cordoba", "Granada", "Murcia", "Seville", "Lisbon", "Oporto", "Silves")
    cores = {
        # rehome 2 (2026-11-14): Gondor took Arnor's Italy; Arnor and Noldor both want Iberia
        "gondor": leg("Cisalpina") + sett("Pisa", "Rome", "Ancona", "Naples", "Bari", "Foggia"),
        "arnor": IBERIA,
        "amroth": leg("Thracia", "Anatolia", "Pontus", "Cyprus"),
        "rohan": leg("Ruthenia"),
        # 2026-11-13 reshuffle: Dale moved to the Novgorod area, Thorns to the Volga west of the Urals
        "dale": sett("Novgorod", "Pskov", "Reval", "Turku", "Polotsk", "Smolensk", "Korela", "Aland", "Riga", "Curland", "Yaroslavl", "Kholmogory"),
        "eriador": leg("Caucasia", "Armenia"),
        "thorns": sett("Khlynov", "Kazan", "Yelabuga", "Bulgar", "Murom", "Ustyug", "Perm", "Ufa", "Jaiksk", "Saraychik", "Embi"),
        "rhun": sett("Samarkand", "Bukhara", "Urgench", "Khiva", "Tashkent", "Akhsikath", "Otrar", "Taraz", "Nasaf", "Khujand", "Balasagun", "Sygnak"),
        # 2026-11-13 rehome: goblins to the south of India, harad to south Arabia, Altishar-Luin to the Tarim basin,
        # svart to the Rockies, yrch to the north-east of the New World, adunaim in the Amazon (wants the North African coast)
        "goblins": sett("Hampi", "Mangalore", "Thanjavur", "Kanchipuram", "Madurai", "Anuradhapura"),
        "harad": sett("Sanaa", "Zabid", "Aden", "Shibam", "Shihr", "Qishn", "Zafar", "Sur"),
        "svart": sett("Calgary", "Napi", "Edmonton", "Vancouver", "Medford", "Wind_River", "Yuta", "Lovelock", "Celilo", "Ozette"),
        "uruks": sett("Kirimure", "Ilheus", "Pindorama", "Vila_Rica", "Tejuco", "Goitaca", "Guanabara", "Piratininga"),
        "yrch": sett("Cahokia", "Spiro", "Moundville", "Emerald_Mound", "Onondaga", "Ossossane", "Hochelaga", "Stadacona", "Patuxet", "Kjipuktuk", "Werowocomoco", "Manahatta"),
        "dominion": sett("Aonikenk", "Chonk", "Kaweskar", "Chubut", "Aysen", "Selknam"),
        "adunaim": sett("Melilla", "Oran", "Algiers", "Beleb_el_Anab", "Tunis", "Al-Mahdiya", "Tripoli", "Sirte", "Benghazi", "Tobruk", "Alexandria", "Damietta"),
        "ondonti": sett("Kurgan", "Isker", "Tyumen", "Palisor", "Ulytau", "Turgay", "Akmola", "Karkaraly", "Kimak", "Semey", "Tara", "Ishim"),
        "eldar": leg("Gallia", "Armorica", "Aquitania", "Narbonensis"),
        "silvan": [i for i in leg("Britannia", "Caledonia") if i != rid("Skye")],
        "galadhrim": IBERIA,
        "norgebor": leg("Scandinavia"),
        "alpenluin": sett("Kashgar", "Khotan", "Yarkand", "Aksu", "Tumshuq", "Srinagar", "Gilgit"),
        "laconum": leg("Graecia"),
        "commonwealth": sett("Gniezno", "Krakow", "Plock", "Lodz", "Thorn", "Lviv"),
    }
    individa = sett("Hannover", "Groningen", "Paris")
    magna = individa + sett("Vienna", "Rome")
    core_sets = {
        "commonwealth": {
            "lithuania": sett("Palanga", "Vilnius2", "Hrodna"),
            "ruthenia": sett("Lviv", "Halych", "Zhytomyr", "Mensk", "Kiev"),
            "hungary": sett("Munkacs", "Esztergom", "Kassa"),
            "intermare": sett("Baia", "Oleshe", "Targoviste"),
        },
        "europa": {"individa": individa, "magna": magna},
    }
    cores["europa"] = magna
    # provinces added on 2026-11-13 stay out of the faction cores (they would push them past 12)
    added = {s + "_Province" for s in ADDED_SETTS}
    EXEMPT = {"rhun", "goblins", "ondonti", "harad", "svart", "yrch", "alpenluin", "adunaim", "uruks", "dominion", "arnor", "galadhrim"}   # their cores are made of provinces added on 2026-11-13
    cores = {f: [i for i in lst if f in EXEMPT or i not in added] for f, lst in cores.items()}
    for f, lst in cores.items():
        assert len(lst) <= 12 and len(set(lst)) == len(lst), (f, len(lst))
        assert all(i in by_id for i in lst), f
    assert sorted(cores["commonwealth"]) == sorted(sett("Gniezno", "Krakow", "Plock", "Lodz", "Thorn", "Lviv"))
    missing_f = [f for f in list(cores) + list(RULESETS) if f not in factions]
    if missing_f:
        warnings.append("faction ids not in descr_strat: " + ", ".join(sorted(set(missing_f))))

    # ---------- clusters ----------
    cluster_of, clusters = {}, []   # clusters: list of lists of region ids

    def new_cluster(members, pinned=False):
        clusters.append(list(members))
        for m in members:
            cluster_of[m] = len(clusters) - 1

    pinned_names = {}
    frozen = None
    if "--freeze" in argv:   # keep every realm of an earlier realm_data.nut; only new provinces get placed
        src = open(argv[argv.index("--freeze") + 1], encoding="utf-8").read()
        frozen = re.findall(r'\{ id = "[^"]*", name = "([^"]*)", capital = "[^"]*", provinces = \[([^\]]*)\] \}', src)
        for nm, provs in frozen:
            mem = [x for x in re.findall(r'"([^"]+)"', provs) if x in by_id]
            new_cluster(mem)
            pinned_names[len(clusters) - 1] = nm
        warnings.append(f"froze {len(frozen)} realms from {os.path.basename(argv[argv.index('--freeze') + 1])}")
    for nm, ss in ([] if frozen else PINNED):
        mem = [rid(s) for s in ss]
        new_cluster(mem)
        pinned_names[len(clusters) - 1] = nm
    pinned_idx = set(pinned_names)

    free = lambda i: i not in cluster_of
    legions = collections.OrderedDict()
    for r in regs:
        legions.setdefault(r["legion"], []).append(r["id"])

    def rem_deg(i, pool):
        return len([n for n in adj[i] if n in pool])

    for lg, members in legions.items():
        pool = {i for i in members if free(i)}
        while pool:
            # seed: lowest remaining degree inside the pool, ties by file order
            seed = min((i for i in members if i in pool), key=lambda i: rem_deg(i, pool))
            cl = [seed]
            pool.discard(seed)
            while len(cl) < 3:
                cand = {n for c in cl for n in adj[c] if n in pool}
                if not cand:
                    break
                nxt = min(sorted(cand), key=lambda i: (rem_deg(i, pool), members.index(i)))
                cl.append(nxt)
                pool.discard(nxt)
            new_cluster(cl)

    def connected(lst):
        if not lst:
            return True
        seen, st = {lst[0]}, [lst[0]]
        while st:
            x = st.pop()
            for n in adj[x]:
                if n in lst and n not in seen:
                    seen.add(n); st.append(n)
        return len(seen) == len(lst)

    def nbr_clusters(ci):
        s = set()
        for m in clusters[ci]:
            for n in adj[m]:
                if cluster_of[n] != ci:
                    s.add(cluster_of[n])
        return s

    # fix singletons
    for _ in range(50):
        singles = [ci for ci, c in enumerate(clusters) if len(c) == 1 and c[0] not in SINGLE_OK]
        if not singles:
            break
        ci = singles[0]
        m = clusters[ci][0]
        lg = by_id[m]["legion"]
        nb = nbr_clusters(ci)
        island = False
        if not nb:  # island: use pixel-distance neighbours
            island = True
            near = near_neighbours(idm, ids, m, {m})
            nb = {cluster_of[n] for n in near}
            for n in near:
                adj[m].add(n); adj[n].add(m)
            warnings.append(f"island province {m} joined its nearest land by sea distance")
        def pref(c):
            same = sum(1 for x in clusters[c] if by_id[x]["legion"] == lg)
            return (-same, len(clusters[c]))
        done = False
        # 1) merge into a neighbour cluster with <4 (not a pinned one)
        for c in sorted(nb, key=pref):
            if c in pinned_idx or len(clusters[c]) >= 4:
                continue
            clusters[c].append(m); cluster_of[m] = c
            clusters[ci] = []
            done = True
            break
        if done:
            continue
        # 2) take a province from a 4-cluster (non-pinned) leaving it connected, form a 2-cluster
        for c in sorted(nb, key=pref):
            if c in pinned_idx or len(clusters[c]) < 4:
                continue
            for x in clusters[c]:
                rest = [y for y in clusters[c] if y != x]
                if x in adj[m] and connected(rest):
                    clusters[c] = rest
                    clusters[ci] = [m, x]
                    cluster_of[x] = ci
                    done = True
                    break
            if done:
                break
        if done:
            continue
        # 3) pinned neighbour with <4
        for c in sorted(nb, key=pref):
            if len(clusters[c]) < 4:
                clusters[c].append(m); cluster_of[m] = c; clusters[ci] = []
                warnings.append(f"{m} merged into pinned cluster {pinned_names.get(c, '?')}")
                done = True
                break
        # 4) (frozen realms) the smallest neighbouring realm, even past 4
        if not done and frozen:
            c = min(nb, key=lambda c: (len(clusters[c]), pref(c)))
            clusters[c].append(m); cluster_of[m] = c; clusters[ci] = []
            warnings.append(f"{m} joined {pinned_names.get(c, '?')} as province #{len(clusters[c])}")
            done = True
        if not done:
            raise SystemExit("cannot place singleton " + m)
    # compact (drop emptied clusters), keep pinned names
    old_pinned = dict(pinned_names)
    keep = [ci for ci, c in enumerate(clusters) if c]
    clusters = [clusters[ci] for ci in keep]
    pinned_names = {n: old_pinned[ci] for n, ci in enumerate(keep) if ci in old_pinned}
    cluster_of = {m: n for n, c in enumerate(clusters) for m in c}

    for sname, target in ([] if frozen else MOVES):
        m, t = rid(sname), cluster_of[rid(target)]
        clusters[cluster_of[m]].remove(m)
        clusters[t].append(m)
        cluster_of = {x: n for n, c in enumerate(clusters) for x in c}

    # ---------- sanity ----------
    flat = [m for c in clusters for m in c]
    assert len(flat) == len(by_id) and set(flat) == set(by_id), "every region must be in exactly one cluster"
    # frozen realms may be bigger: the approved Middle-earth realms have up to 10 provinces (2026-11-24)
    assert all(2 <= len(c) <= (12 if frozen else 4) for c in clusters if not (len(c) == 1 and c[0] in SINGLE_OK)), [c for c in clusters if not 2 <= len(c) <= (12 if frozen else 4)]
    bad = [c for c in clusters if not connected(c) and set(c) & CHECK_CONNECTED]
    assert not bad, ("realm not connected", bad)

    # ---------- name, capital, order ----------
    rows = []
    used = set()
    for n, c in enumerate(clusters):
        c.sort(key=lambda i: (-levels.get(i, 0), [r["id"] for r in regs].index(i)))
        cap = c[0]
        if n in pinned_names:
            name = pinned_names[n]
        else:
            hits = {NAMES[by_id[m]["settlement"]] for m in c if by_id[m]["settlement"] in NAMES}
            if len(hits) > 1:
                warnings.append(f"conflicting names {hits} in cluster {c}")
            name = sorted(hits)[0] if hits else None
        if name is None:
            name = "?" + names.get(cap, cap)
            warnings.append(f"no name for cluster of {', '.join(by_id[m]['settlement'] for m in c)}")
        if name in used:
            warnings.append("duplicate region name " + name)
        used.add(name)
        if name in CAPITALS:
            assert CAPITALS[name] in c, (name, c)
            c.remove(CAPITALS[name]); c.insert(0, CAPITALS[name]); cap = c[0]
        wl = []
        if len({by_id[m]["legion"] for m in c}) > 1:
            wl.append("mixed legions: " + "/".join(sorted({by_id[m]["legion"] for m in c})))
        if not connected(c):
            wl.append("not land-connected")
        else:
            # connected by land? adj may include sea-distance links added for islands
            pass
        if len(c) == 1:
            wl.append("singleton")
        rows.append({"name": name, "capital": cap, "provinces": c, "warn": wl})
    assert len({r["capital"] for r in rows}) == len(rows), "region ids must be unique"
    rows.sort(key=lambda r: (by_id[r["capital"]]["legion"], r["name"]))
    sizes = collections.Counter(len(r["provinces"]) for r in rows)
    for r in rows:
        for w in r["warn"]:
            if w != "mixed legions" and not (r["name"] in dict(PINNED) and w.startswith("mixed")):
                warnings.append(f"{r['name']}: {w}")

    # ---------- polish names ----------
    for s in POLISH:
        if s not in by_set:
            raise SystemExit("polish name for unknown settlement " + s)

    # ---------- Middle-earth cores (ME plan 5, 2026-11-25): start provinces + the realms they lie in, no filler ----------
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "map"))
    import place_factions
    realm_of = {p: r for r in rows for p in r["provinces"]}
    by_name = {r["name"]: r for r in rows}
    pid = lambda s: s if s.endswith("_Province") else s + "_Province"
    for f in ("lindon", "noldor", "duergar", "dunland"):
        start = [pid(s) for s in place_factions.PLACEMENT[f]]
        cores[f] = list(dict.fromkeys(p for s in start for p in realm_of[s]["provinces"]))
    cores["anduin"] = list(by_name["Anduin Vale"]["provinces"])
    cores["adunaim"] = list(by_name["Dol Amroth"]["provinces"]) + list(by_name["Lamedon & Anfalas"]["provinces"])
    cores["variags"] = [pid(s) for s in place_factions.PLACEMENT["variags"]][:12]
    cores["rhudaur"] = list(realm_of["Hamar_Province"]["provinces"])
    land_cores = {f: list(v) for f, v in cores.items()}          # the named lands, for the dominions (FOLLOW)
    # faction moves (2026-12-18, map/world_sat/faction_moves.py): a moved faction's core = its home region and the
    # realm regions around it (whole regions, by land, nearest capital first, at least 8 provinces when there are, at most 12)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "world_sat"))
    import faction_moves
    radj = collections.defaultdict(set)
    for r in rows:
        for p in r["provinces"]:
            for n in adj[p]:
                if n in realm_of and realm_of[n] is not r:
                    radj[r["capital"]].add(realm_of[n]["capital"])
    by_cap = {r["capital"]: r for r in rows}
    _pj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "map", "world_sat", "ws_stage", "places.json")))
    _tw = _pj["towns"]
    _at = lambda cap: _tw.get(by_id[cap]["settlement"]) or _tw.get(cap[:-len("_Province")])
    _d2 = lambda a, b: (_at(a)["x"] - _at(b)["x"]) ** 2 + (_at(a)["y"] - _at(b)["y"]) ** 2
    for f in faction_moves.HOMES:
        rs = [realm_of[pid(h)] for h in faction_moves.rids(f)]; r0 = rs[0]; frontier = [r["capital"] for r in rs]
        core, seen = [p for r in rs for p in r["provinces"]], set(frontier)
        while frontier and len(core) < 8:
            nxt = []
            for c in frontier:
                for n in sorted(radj[c], key=lambda n: (_d2(r0["capital"], n), n)):
                    if n not in seen and len(core) + len(by_cap[n]["provinces"]) <= 12:
                        seen.add(n); core += by_cap[n]["provinces"]; nxt.append(n)
            frontier = nxt
        cores[f] = core
    for f in ("lindon", "noldor", "duergar", "dunland", "anduin", "adunaim", "variags", "rhudaur", *faction_moves.HOMES):
        assert 1 <= len(cores[f]) <= 12 and len(set(cores[f])) == len(cores[f]), (f, len(cores[f]))

    # ---------- write .nut ----------
    o = ["// GENERATED by _session_tools/gen_realms.py from descr_regions.txt, map_regions.tga and descr_strat.txt.",
         "// Do not edit by hand (except polishNames, which survives only until the next --apply: edit POLISH in the generator).",
         "// provinces: region id -> settlement, legion tag, hidden (faction hidden_resource tag, if any).",
         "// cores: faction -> region ids (max 12). coreSets: named sub-cores (Commonwealth, Europa).",
         "// regions: whole-map clusters of 2-4 provinces; capital = largest starting settlement.",
         "return {", "  provinces = {"]
    for i, p in provinces.items():
        h = f", hidden = {q(p['hidden'])}" if "hidden" in p else ""
        o.append(f"    {q(i)} : {{ settlement = {q(p['settlement'])}, legion = {q(p['legion'])}{h} }}")
    o += ["  }", "  cores = {"]
    for f, lst in cores.items():
        o.append(f"    {f} = [{', '.join(q(i) for i in lst)}]")
    o += ["  }", "  coreSets = {"]
    for f, sets in core_sets.items():
        o.append(f"    {f} = {{")
        for k, lst in sets.items():
            o.append(f"      {k} = [{', '.join(q(i) for i in lst)}]")
        o.append("    }")
    dominions = build_dominions(cores, rows, land_cores)
    o += ["  }", "  dominions = {"]
    for did, d in dominions.items():
        o.append(f"    {did} = {{ name = {q(d['name'])}, gen = {q(d['gen'])}, continent = {q(d['continent'])}, "
                 f"kind = {q(d['kind'])}, people = {q(d['people'])}, provinces = [{', '.join(q(i) for i in d['provinces'])}] }}")
    o += ["  }", "  continents = ["]
    for cid, cname, cgen, culm in CONTINENTS:
        ids = [did for did, *_r in DOMINIONS if _r[2] == cid]
        o.append(f"    {{ id = {q(cid)}, name = {q(cname)}, gen = {q(cgen)}, culm = {q(culm)}, ids = [{', '.join(q(i) for i in ids)}] }}")
    o += ["  ]", "  regions = ["]
    for r in rows:
        o.append(f"    {{ id = {q(r['capital'].replace('_Province', ''))}, name = {q(r['name'])}, capital = {q(r['capital'])}, "
                 f"provinces = [{', '.join(q(i) for i in r['provinces'])}] }}")
    o += ["  ]", "  polishNames = {"]
    for s, pn in POLISH.items():
        o.append(f"    {q(s)} : {q(pn)}")
    o += ["  }", "  polishProvinces = {"]
    for pid, pn in POLISH_PROVINCES.items():          # only provinces / realms still on the map (plan 4 removals)
        if pid + "_Province" in by_id:
            o.append(f"    {q(pid + '_Province')} : {q(pn)}")
    o += ["  }", "  polishRegions = {"]
    names_now = {r["name"] for r in rows}
    for rn, pn in POLISH_REGIONS.items():
        if rn in names_now:
            o.append(f"    {q(rn)} : {q(pn)}")
    o += ["  }", "  rulesets = {"]
    for f, (rs, base) in RULESETS.items():
        o.append(f"    {f} = {{ ruleset = {q(rs)}, stem = {q(base)} }}")
    o += ["  }", f"  purseTiers = [{', '.join(str(x) for x in PURSE_TIERS)}]", "}"]
    text = "\n".join(o) + "\n"
    assert text.count("{") == text.count("}") and text.count("[") == text.count("]")
    assert all(text.count('"', 0) % 2 == 0 for _ in [0])
    for ln in text.split("\n"):
        assert ln.count('"') % 2 == 0, ln

    # ---------- review ----------
    md = ["# Realms review", "", f"{len(rows)} regions covering {len(by_id)} provinces. Sizes: " +
          ", ".join(f"{k} provinces x {v}" for k, v in sorted(sizes.items())), "",
          "Province format: Settlement (province display name). Capital marked with *.", ""]
    cur = None
    for r in rows:
        lg = by_id[r["capital"]]["legion"]
        if lg != cur:
            md += ["", f"## {lg}", ""]
            cur = lg
        parts = []
        for m in r["provinces"]:
            pdn, sdn = disp(m)
            parts.append(f"{sdn} ({pdn}){'*' if m == r['capital'] else ''}")
        w = f"  [{'; '.join(r['warn'])}]" if r["warn"] else ""
        md.append(f"- **{r['name']}**: " + ", ".join(parts) + w)
    md += ["", "## Core lists", ""]
    for f, lst in cores.items():
        md.append(f"- **{f}** ({len(lst)}): " + ", ".join(by_id[i]["settlement"] for i in lst))
    for f, sets in core_sets.items():
        for k, lst in sets.items():
            md.append(f"- {f}.{k}: " + ", ".join(by_id[i]["settlement"] for i in lst))
    md += ["", "## Dominions (Commonwealth ranks above the base ladder)", ""]
    for cid, cname, cgen, culm in CONTINENTS:
        md += ["", f"### {culm}", ""]
        for did, d in dominions.items():
            if d["continent"] == cid:
                how = f"Pogromca {d['people']}" if d["kind"] == "purge" else f"Pan {d['gen']}"
                md.append(f"- **{d['name']}** ({how}, {len(d['provinces'])}): " +
                          ", ".join(by_id[i]["settlement"] for i in d["provinces"] if i in by_id))
    md += ["", "## Warnings", ""] + (["- " + w for w in warnings] or ["- none"])
    review = "\n".join(md) + "\n"

    print(f"{len(rows)} regions; sizes {dict(sorted(sizes.items()))}")
    for f, lst in cores.items():
        print(f"  core {f}: {len(lst)}")
    print("thorns moscovia:", [by_id[i]["settlement"] for i in thorn_mosc])
    print(f"{len(warnings)} warnings")
    for w in warnings:
        print("  !", w)
    if apply:
        with open(OUT, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        with open(REVIEW, "w", encoding="utf-8", newline="\n") as f:
            f.write(review)
        print("wrote", OUT, "and", REVIEW)
    else:
        print("dry run; pass --apply to write", OUT)
    return text


def generate(freeze_path):
    """the realm_data.nut text a frozen run would write (nothing written)"""
    return main(["gen_realms.py", "--freeze", freeze_path])


if __name__ == "__main__":
    main()
# terminology-2026-12: faction ids converted in this file (noldor -> galadhrim, eregion -> noldor). Do not convert again.
# terminology-2026-12: religion ids converted in this file (catholic -> orcish, orthodox -> elvish, islam -> eneidain, pagan -> southron). Do not convert again.
