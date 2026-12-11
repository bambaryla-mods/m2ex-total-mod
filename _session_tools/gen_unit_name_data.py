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
}
PROVINCES = {  # key without _Province
"Gniezno":"Wielkopolski","Wroclaw":"Śląski","Krakow":"Małopolski","Plock":"Mazowiecki","Lodz":"Sieradzki","Gdansk":"Pomorski",
"Thorn":"Kujawski","Palanga":"Pruski","Hrodna":"Nadniemeński","Vilnius2":"Jaćwieski","Vilnius":"Litewski","Mensk":"Poleski",
"Polotsk":"Połocki","Riga":"Łotewski","Reval":"Estoński","Curland":"Kurlandzki","Kiev":"Poleski","Pereyaslav":"Ukraiński",
"Chernigov":"Czernihowski","Oleshe":"Naddnieprzański","Zhytomyr":"Wołyński","Lviv":"Sandomierski","Halych":"Czerwonoruski",
"Prague":"Czeski","Bratislava":"Morawski","Sopron":"Białogrodzki","Brasov":"Siedmiogrodzki","Szeged":"Segedyński",
"Varad":"Waradyński","Esztergom":"Zadunajski","Munkacs":"Nitrzański","Kassa":"Karpacki","Baia":"Bukowiński","Targoviste":"Multański",
"Smolensk":"Smoleński","Stettin":"Zachodniopomorski","Pskov":"Pskowski","Novgorod":"Nowogrodzki",
}
CITIES = {
"Gniezno":"Gnieźnieński","Wroclaw":"Wrocławski","Krakow":"Krakowski","Plock":"Warszawski","Lodz":"Sieradzki","Gdansk":"Gdański",
"Thorn":"Toruński","Palanga":"Królewiecki","Hrodna":"Grodzieński","Vilnius2":"Suwalski","Vilnius":"Wileński","Mensk":"Brzeski",
"Polotsk":"Połocki","Riga":"Ryski","Reval":"Rewalski","Kiev":"Kijowski","Pereyaslav":"Połtawski","Chernigov":"Czernihowski",
"Zhytomyr":"Żytomierski","Lviv":"Sandomierski","Halych":"Lwowski","Prague":"Praski","Bratislava":"Brneński","Brasov":"Braszowski",
"Szeged":"Segedyński","Varad":"Waradyński","Esztergom":"Ostrzyhomski","Munkacs":"Nitrzański","Kassa":"Koszycki",
"Smolensk":"Smoleński","Stettin":"Szczeciński","Pskov":"Pskowski","Novgorod":"Nowogrodzki","Vitebsk":"Miński",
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
