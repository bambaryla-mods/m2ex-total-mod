# Writes script/ss63/unit_name_data.nut: masculine adjectives (feminine = last "i" -> "a") for unit names.
#   regions   realm region name (realm_data.regions[].name) -> adjective      ("Prussia" -> "Pruski")
#   provinces province id ("Thorn_Province")                -> adjective      ("Kujawski")
#   cities    settlement internal name ("Thorn")            -> adjective      ("Toruński")
# Missing entry = no adjective; unit_names then falls back city -> province -> region -> "Ochotniczy".
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REGIONS = {
"Egypt":"Egipski","Ifriqiya":"Ifrykański","Maghreb":"Maghrebski","Bithynia":"Bitynijski","Ionia":"Joński","Hejaz":"Hidżaski",
"Armenia":"Ormiański","Brittany":"Bretoński","Andalusia":"Andaluzyjski","Low Countries":"Niderlandzki","Bohemia":"Czeski",
"Dumnonia":"Dumnoński","Northumbria":"Northumbryjski","Scotland":"Szkocki","Southern Italy":"Południowowłoski",
"Cappadocia":"Kapadocki","Georgia":"Gruziński","Liguria":"Liguryjski","Tripolitania":"Trypolitański",
"Moldova":"Mołdawski","Transylvania":"Siedmiogrodzki","Finland":"Fiński","Burgundy":"Burgundzki","Champagne":"Szampański",
"Franconia":"Frankoński","Lower Saxony":"Dolnosaski","Westphalia":"Westfalski","Macedonia":"Macedoński",
"Peloponnese":"Peloponeski","Ireland":"Irlandzki","Leon":"Leoński","New Castile":"Nowokastylijski","Lazio":"Lacjalski",
"Belarus":"Białoruski","Lithuania":"Litewski","Livonia":"Inflancki","Portugal":"Portugalski","Morocco":"Marokański",
"Jazira":"Dżazirski","Mesopotamia":"Mezopotamski","Serbia":"Serbski","Bulgaria":"Bułgarski","Bosnia":"Bośniacki","Albania":"Albański","Switzerland":"Szwajcarski","Muscovy":"Moskiewski",
"Novgorod":"Nowogrodzki","Vyatka":"Wiacki","Occitania":"Oksytański","Austria":"Austriacki","Judea":"Judzki",
"Nabataea":"Nabatejski","Dalmatia":"Dalmatyński","Hungary":"Węgierski","Azarbaijan":"Azerski","Fars":"Perski",
"Khorasan":"Chorasański","Media":"Medyjski","Greater Poland":"Wielkopolski","Lesser Poland":"Małopolski","Prussia":"Pruski",
"Paphlagonia":"Paflagoński","Ukraine":"Ukraiński","Ruthenia":"Ruski","Sardinia":"Sardyński",
"Astrakhan":"Astrachański","Crimea":"Krymski","Kazakh Steppe":"Kazachski","Perm":"Permski","Tatarstan":"Tatarski",
"Denmark":"Duński","Norway":"Norweski","Skane":"Skański","Sweden":"Szwedzki","Sicily":"Sycylijski","Syria":"Syryjski",
"Aragon":"Aragoński","Valencia":"Walencki","Thrace":"Tracki","Khorezm":"Chorezmijski","Transoxiana":"Transoksański",
"Milano":"Mediolański",  # rb-2026-11-28
"Emilia-Romagna":"Emiliański",  # rb-2026-11-28
"Tuscany":"Toskański",  # rb-2026-11-28
"Bavaria":"Bawarski",  # rb-2026-11-28
"Mangazeya":"Mangazejski",  # sib-2026-12-04
"Narym":"Narymski",  # sib-2026-12-04
"Yenisei":"Jenisejski",  # sib-2026-12-04
"Chulym":"Czułymski",  # sib-2026-12-04
"Kuznetsk":"Kuźniecki",  # sib-2026-12-04
"Altai":"Ałtajski",  # sib-2026-12-04
"Upper Irtysh":"Górnoirtyski",  # sib-2026-12-04
"Dzungaria":"Dżungarski",  # sib-2026-12-04
"Uyghuria":"Ujgurski",  # sib-2026-12-04
"Tarim Basin":"Tarymski",  # sib-2026-12-04
"Anahuac":"Anahuacki",  # world-2026-12-17
"Jalisco":"Jaliski",  # world-2026-12-17
"Nuevo Leon":"Nowoleoński",  # world-2026-12-17
"Yucatan":"Jukatański",  # world-2026-12-17
"Peten":"Peteński",  # world-2026-12-17
"Honduras":"Honduraski",  # world-2026-12-17
"Nicaragua":"Nikaraguański",  # world-2026-12-17
"Darien":"Darieński",  # world-2026-12-17
"Tairona":"Tairoński",  # world-2026-12-17
"Muisca":"Muiski",  # world-2026-12-17
"Coquivacoa":"Coquivacki",  # world-2026-12-17
"Paria":"Paryjski",  # world-2026-12-17
"Quitu":"Quitański",  # world-2026-12-17
"Orinoco":"Orinocki",  # world-2026-12-17
"Guiana":"Gujański",  # world-2026-12-17
"Rio Negro":"Rionegryjski",  # world-2026-12-17
"Caqueta":"Caquetański",  # world-2026-12-17
"Maynas":"Majnaski",  # world-2026-12-17
"Ucayali":"Ukajalski",  # world-2026-12-17
"Solimoes":"Solimoeski",  # world-2026-12-17
"Madeira":"Maderski",  # world-2026-12-17
"Tapajos":"Tapajoski",  # world-2026-12-17
"Xingu":"Xingujski",  # world-2026-12-17
"Grao-Para":"Gropariański",  # world-2026-12-17
"Maranhao":"Maranioński",  # world-2026-12-17
"Mato Grosso":"Matogroski",  # world-2026-12-17
"Moxos":"Moksoski",  # world-2026-12-17
"Chimor":"Chimorski",  # world-2026-12-17
"Chinchaysuyu":"Czinczasujski",  # world-2026-12-17
"Cuzco":"Kuskański",  # world-2026-12-17
"Collasuyu":"Kolasujski",  # world-2026-12-17
"Chiquitania":"Czikitański",  # world-2026-12-17
"Atacama":"Atakamski",  # world-2026-12-17
"Tucuman":"Tukumański",  # world-2026-12-17
"Bahia":"Bahijski",  # world-2026-12-17
"Minas":"Minaski",  # world-2026-12-17
"Guanabara":"Guanabarski",  # world-2026-12-17
"Pernambuco":"Pernambukański",  # world-2026-12-17
"Goias":"Gojaski",  # world-2026-12-17
"Guayra":"Guajrański",  # world-2026-12-17
"Rio Grande":"Riograndzki",  # world-2026-12-17
"Paraguay":"Paragwajski",  # world-2026-12-17
"Gran Chaco":"Czakoski",  # world-2026-12-17
"Rio de la Plata":"Laplacki",  # world-2026-12-17
"Banda Oriental":"Wschodni",  # world-2026-12-17
"Cuyo":"Kujański",  # world-2026-12-17
"Chile":"Chilijski",  # world-2026-12-17
"Araucania":"Araukański",  # world-2026-12-17
"Pampas":"Pampaski",  # world-2026-12-17
"Patagonia":"Patagoński",  # world-2026-12-17
"Tierra del Fuego":"Ognistoziemski",  # world-2026-12-17
"Halogaland":"Halogalandzki",  # towns-2026-12-18
"Norrland":"Norrlandzki",  # towns-2026-12-18
"Lapland":"Lapoński",  # towns-2026-12-18
"Bjarmia":"Biarmijski",  # towns-2026-12-18
"Komi":"Komiacki",  # towns-2026-12-18
"Yugra":"Jugryjski",  # towns-2026-12-18
"Yamal":"Jamalski",  # towns-2026-12-18
"Hy-Brasil":"Hybrazylijski",  # towns-2026-12-18
"Nenets Land":"Nieniecki",  # split-2026-12-24
"Yugorsky":"Jugorski",  # split-2026-12-24
"Taz":"Tazowski",  # split-2026-12-24
"Pur":"Purowski",  # split-2026-12-24
"Taymyr":"Tajmyrski",  # split-2026-12-24
"Putorana":"Putorański",  # split-2026-12-24
"Iset":"Isecki",  # split-2026-12-24
"Torgai":"Torgajski",  # split-2026-12-24
"Sary-Arka":"Saryarkijski",  # split-2026-12-24
"Betpak-Dala":"Betpakdalski",  # split-2026-12-24
"Kulunda":"Kulundzki",  # split-2026-12-24
"Ustyurt":"Ustiurcki",  # split-2026-12-24
"Kyzylkum":"Kyzyłkumski",  # split-2026-12-24
"Tafilalt":"Tafilalski",  # split-2026-12-24
"Mzab":"Mzabski",  # split-2026-12-24
"Djerid":"Dżerydzki",  # split-2026-12-24
"Fezzan":"Fezzański",  # split-2026-12-24
"Libyan Desert":"Libijski",  # split-2026-12-24
"Thebaid":"Tebański",  # split-2026-12-24
"Nubia":"Nubijski",  # split-2026-12-24
"Inupiat Land":"Inupiacki",  # split-na-2026-12-24
"Yupik Land":"Jupicki",  # split-na-2026-12-24
"Tanana":"Tanański",  # split-na-2026-12-24
"Klondike":"Klondycki",  # split-na-2026-12-24
"Mackenzie":"Mackenzki",  # split-na-2026-12-24
"Kitikmeot":"Kitikmeocki",  # split-na-2026-12-24
"Netsilik":"Netsilicki",  # split-na-2026-12-24
"Keewatin":"Keewatyński",  # split-na-2026-12-24
"Missinipi":"Missinipski",  # split-na-2026-12-24
"Nunavik":"Nunawicki",  # split-na-2026-12-24
"Najd":"Nadżdyjski",  # split-3-2026-12-24
"Belomorie":"Białomorski",  # split-3-2026-12-24
}
PROVINCES = {  # key without _Province
"Gniezno":"Wielkopolski","Wroclaw":"Śląski","Krakow":"Małopolski","Plock":"Mazowiecki","Lodz":"Sieradzki","Gdansk":"Pomorski",
"Thorn":"Warmiński","Palanga":"Pruski","Hrodna":"Nadniemeński","Vilnius2":"Żmudzki","Vilnius":"Litewski","Mensk":"Poleski",
"Polotsk":"Połocki","Riga":"Łotewski","Reval":"Estoński","Curland":"Kurlandzki","Kiev":"Poleski","Pereyaslav":"Ukraiński",
"Chernigov":"Czernihowski","Oleshe":"Naddnieprzański","Zhytomyr":"Wołyński","Lviv":"Sandomierski","Halych":"Czerwonoruski",
"Prague":"Czeski","Bratislava":"Morawski","Sopron":"Białogrodzki","Brasov":"Siedmiogrodzki","Szeged":"Segedyński",
"Varad":"Waradyński","Esztergom":"Zadunajski","Munkacs":"Nitrzański","Kassa":"Karpacki","Baia":"Bukowiński","Targoviste":"Multański",
"Smolensk":"Smoleński","Stettin":"Zachodniopomorski","Pskov":"Pskowski","Novgorod":"Nowogrodzki",
"Leszno":"Wschowski",  # towns-2026-12-18
}
CITIES = {
"Gniezno":"Gnieźnieński","Wroclaw":"Wrocławski","Krakow":"Krakowski","Plock":"Warszawski","Lodz":"Sieradzki","Gdansk":"Gdański",
"Thorn":"Olsztyński","Palanga":"Królewiecki","Hrodna":"Grodzieński","Vilnius2":"Kowieński","Vilnius":"Wileński","Mensk":"Brzeski",
"Polotsk":"Połocki","Riga":"Ryski","Reval":"Rewalski","Kiev":"Kijowski","Pereyaslav":"Połtawski","Chernigov":"Czernihowski",
"Zhytomyr":"Żytomierski","Lviv":"Sandomierski","Halych":"Lwowski","Prague":"Praski","Bratislava":"Brneński","Brasov":"Braszowski",
"Szeged":"Segedyński","Varad":"Waradyński","Esztergom":"Ostrzyhomski","Munkacs":"Nitrzański","Kassa":"Koszycki",
"Smolensk":"Smoleński","Stettin":"Szczeciński","Pskov":"Pskowski","Novgorod":"Nowogrodzki","Vitebsk":"Miński",
"Curland":"Lipawski",  # towns-2026-12-18
"Leszno":"Leszczyński","Viborg":"Wyborski",  # towns-2026-12-18
}
nut = open("script/ss63/realm_data.nut", encoding="utf-8").read()
ids = set(re.findall(r'"(\w+)_Province" :', nut))
names = set(re.findall(r'name = "([^"]*)", capital', nut))
sett = set(re.findall(r'settlement = "([^"]*)"', nut))
for k in REGIONS: assert k in names, k
for k in PROVINCES: assert k in ids, k
for k in CITIES: assert k in sett, k
for d in (REGIONS, PROVINCES, CITIES):
    for k, v in d.items(): assert v.endswith("i"), (k, v)
o = ["// GENERATED by _session_tools/gen_unit_name_data.py. Masculine adjectives; the feminine form is the same word with the",
     "// final \"i\" turned into \"a\" (Pruski -> Pruska). A missing key means no adjective (unit_names falls back).",
     "return {", "  regions = {"]
o += [f'    "{k}" : "{v}"' for k, v in REGIONS.items()]
o += ["  }", "  provinces = {"] + [f'    "{k}_Province" : "{v}"' for k, v in PROVINCES.items()]
o += ["  }", "  cities = {"] + [f'    "{k}" : "{v}"' for k, v in CITIES.items()]
o += ["  }", "}", ""]
open("script/ss63/unit_name_data.nut", "w", encoding="utf-8", newline="").write("\n".join(o))
print(len(REGIONS), len(PROVINCES), len(CITIES))
