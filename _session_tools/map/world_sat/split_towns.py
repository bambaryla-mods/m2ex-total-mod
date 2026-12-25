"""Provinces cut out of the oversized ones in Siberia, the Kazakh steppe and the Sahara (user 2026-12-24: "too big, making
it very difficult to navigate - especially in early game"), data only. split_regions.py does the work.
All are small rebel villages and mottes. They form their own realm regions, so no faction's home region grows."""
TAG = "split-2026-12-24"; HEAD = {}
GROUPS = [  # the borders inside each group are redrawn; every border to the outside stays
    ["Obdorsk", "Berezov", "Nadym", "Surgut", "Ondontian_Folly", "Mangazeya", "Turukhansk"], ["Jaiksk", "Saraychik", "Embi"], ["Urgench", "Aral", "Yangikent"],
    ["Kurgan", "Turgay", "Akmola", "Ulytau", "Ishim", "Tara", "Kimak", "Orocarni"],
    ["Melilla", "Oran", "Algiers", "Beleb_el_Anab", "Al-Mahdiya", "Tripoli", "Sirte", "Benghazi", "Tobruk", "Cairo"]]
# (id, town, province, lon, lat or None + (x, row), castle, resources, Polish town, its genitive)
M, V = "castle", "town"
_S = "Siberia & Central Asia"; _A = "Africa & the Middle East"; _E = "Europe"
REALMS = [  # name, Polish, Polish genitive, ruler word, Polish adjective, start-pool part, provinces, small places (outpost names)
    ("Nenets Land", "Ziemia Nieńców", "Ziemi Nieńców", "Khan", "Nieniecki", _S, [
        ("Yar_Sale", "Yar-Sale", "Southern Yamal", 70.8, 66.9, V, "furs", "Jar-Sale", "Jar-Sale"),
        ("Seyakha", "Seyakha", "Northern Yamal", 71.6, 69.9, V, "fish", "Sejacha", "Sejachy")],
     "Japtik, Tambej, Charasawej, Jurybej, Morrasale, Sabetta, Jaroto, Nowy Port"),
    ("Yugorsky", "Półwysep Jugorski", "Półwyspu Jugorskiego", "Khan", "Jugorski", _S, [
        ("Kara", "Kara", "Baydarata", 65.5, 68.6, M, "furs", "Kara", "Kary"),
        ("Khabarovo", "Khabarovo", "Pay-Khoy", 61.0, 69.3, V, "fish furs", "Chabarowo", "Chabarowa")],
     "Amderma, Wajgacz, Szojna, Sibircza, Chajpudyra, Korotaicha, Silowa, Talota"),
    ("Taz", "Taz", "Tazu", "Khan", "Tazowski", _S, [
        ("Khalmer_Sede", "Khalmer-Sede", "Taz Estuary", 80.2, 67.7, V, "fish", "Chalmer-Sede", "Chalmer-Sede"),
        ("Sidorovsk", "Sidorovsk", "Upper Taz", 80.6, 65.2, V, "furs", "Sidorowsk", "Sidorowska"),
        ("Tolka", "Tolka", "Tolka", 81.8, 64.0, V, "furs", "Tolka", "Tolki"),
        ("Gyda", "Gyda", "Gydan", None, (2172, 30), V, "furs fish", "Gyda", "Gydy")],
     "Napalkowo, Tadebia, Jurackie, Russkoje, Tibej, Chudosej, Ratta, Kikkiakki"),
    ("Pur", "Pur", "Puru", "Khan", "Purowski", _S, [
        ("Nyda", "Nyda", "Nyda", 73.9, 66.6, V, "fish furs", "Nyda", "Nydy"),
        ("Tarko_Sale", "Tarko-Sale", "Pur", 77.6, 64.8, V, "furs", "Tarko-Sale", "Tarko-Sale")],
     "Urengoj, Samburg, Pangody, Charampur, Wyngapur, Chalasawej, Jewojacha, Puriwo"),
    ("Taymyr", "Tajmyr", "Tajmyru", "Khan", "Tajmyrski", _S, [
        ("Dudinka", "Dudinka", "Taymyr", 86.2, 69.4, M, "furs", "Dudinka", "Dudinki"),
        ("Karaul", "Karaul", "Yenisey Gulf", 82.2, 70.0, V, "fish", "Karauł", "Karaułu"),
        ("Khantayka", "Khantayka", "Norilsk Lakes", 90.4, 69.2, V, "coal", "Chantajka", "Chantajki")],
     "Norylsk, Walek, Ust-Port, Golczicha, Woloczanka, Kresty, Potapowo, Awam"),
    ("Putorana", "Putorana", "Putorany", "Khan", "Putorański", _S, [
        ("Igarka", "Igarka", "Igarka", 85.6, 67.0, V, "timber furs", "Igarka", "Igarki"),
        ("Kureyka", "Kureyka", "Kureyka", 89.8, 66.9, V, "coal", "Kurejka", "Kurejki"),
        ("Tembenchi", "Tembenchi", "Putorana", 91.0, 65.2, M, "iron", "Tembenczi", "Tembenczi")],
     "Kotuj, Ajan, Agata, Siewiernaja, Kutaramakan, Ngu, Sowieczaja, Jeressej"),
    ("Iset", "Iset", "Isetu", "Khan", "Isecki", _S, [
        ("Chelyaba", "Chelyaba", "Iset", 61.9, 55.2, M, "iron", "Czelaba", "Czelaby"),
        ("Troitsk", "Troitsk", "Uy Steppe", 62.4, 53.8, V, "gold", "Troick", "Troicka"),
        ("Irbit", "Irbit", "Irbit", 63.1, 57.4, V, "timber furs", "Irbit", "Irbitu")],
     "Dołmatowo, Miass, Kasli, Kamyszłow, Arkaim, Czebarkul, Techa, Kopiejsk"),
    ("Torgai", "Torgaj", "Torgaju", "Khan", "Torgajski", _S, [
        ("Kostanay", "Kostanay", "Upper Tobol", 63.6, 52.6, V, "grain", "Kustanaj", "Kustanaju"),
        ("Atbasar", "Atbasar", "Esil", 67.2, 51.6, V, "wool", "Atbasar", "Atbasaru")],
     "Naurzum, Dżetygara, Amangeldy, Rudnyj, Auliekol, Tobolak, Denisowka, Sarykol"),
    ("Sary-Arka", "Sary-Arka", "Sary-Arki", "Khan", "Saryarkijski", _S, [
        ("Kokshetau", "Kokshetau", "Kokshe", 69.4, 52.9, M, "gold", "Kokczetaw", "Kokczetawu"),
        ("Ereymentau", "Ereymentau", "Ereymen Hills", 73.4, 51.4, V, "wool", "Jerejmentau", "Jerejmentau"),
        ("Petropavl", "Petropavl", "Ishim Line", 69.1, 54.6, V, "grain", "Kyzyłżar", "Kyzyłżaru")],
     "Bozok, Burabaj, Szczuczyńsk, Stepniak, Korgałżyn, Ekibastuz, Sileti, Zerenda"),
    ("Betpak-Dala", "Betpak-Dala", "Betpak-Dali", "Khan", "Betpakdalski", _S, [
        ("Dzhezkazgan", "Dzhezkazgan", "Betpak-Dala", 68.6, 47.0, V, "iron", "Dżezkazgan", "Dżezkazganu")],
     "Kengir, Sarysu, Basakmar, Aszczykol, Żuantobe, Terekty, Moinkum, Żanaarka"),
    ("Kulunda", "Kulunda", "Kulundy", "Khan", "Kulundzki", _S, [
        ("Omsk", "Omsk", "Om", 73.4, 54.8, M, "furs grain", "Omsk", "Omska"),
        ("Karasuk", "Karasuk", "Kulunda", 78.4, 53.7, V, "fish", "Karasuk", "Karasuka")],
     "Kupino, Barabińsk, Sławgorod, Tiukalińsk, Kałaczyńsk, Jarowoje, Kamień, Krasnoozersk"),
    ("Ustyurt", "Ustiurt", "Ustiurtu", "Khan", "Ustiurcki", _S, [
        ("Mangyshlak", "Mangyshlak", "Mangyshlak", 52.0, 44.0, M, "fish wool", "Mangyszłak", "Mangyszłaku"),
        ("Beyneu", "Beyneu", "Ustyurt", 55.1, 45.6, V, "camels", "Bejneu", "Bejneu"),
        ("Barsuki", "Barsuki", "Barsuki Sands", 59.6, 47.4, V, "camels", "Barsuki", "Barsuków"),
        ("Karabau", "Karabau", "Emba Steppe", 53.4, 48.2, V, "camels", "Karabau", "Karabau")],
     "Szopan Ata, Beket Ata, Karagan, Aktau, Szetpe, Allan, Beleuli, Dewkesken"),
    ("Kyzylkum", "Kyzył-Kum", "Kyzył-Kumu", "Khan", "Kyzyłkumski", _S, [
        ("Tamdy", "Tamdy", "Kyzylkum", 64.6, 42.0, V, "gold camels", "Tamdy", "Tamd"),
        ("Jend", "Jend", "Lower Jaxartes", 63.4, 44.4, V, "wool", "Dżend", "Dżendu")],
     "Zarafszan, Uczkuduk, Nurata, Mynbułak, Bukantau, Czirik Rabat, Barsakelmes, Mujnak"),
    ("Tafilalt", "Tafilalt", "Tafilaltu", "Emir", "Tafilalski", _A, [
        ("Sijilmasa", "Sijilmasa", "Tafilalt", -4.3, 31.0, V, "gold camels", "Sidżilmasa", "Sidżilmasy"),
        ("Figuig", "Figuig", "Figuig", -1.2, 32.0, M, "camels", "Figig", "Figigu"),
        ("Timimoun", "Timimoun", "Gourara", 0.3, 29.3, V, "slaves", "Timimun", "Timimunu")],
     "Rissani, Erfud, Tinghir, Taghit, Beszar, Kenadsa, Tabelbala, Goulmima"),
    ("Mzab", "Mzab", "Mzabu", "Imam", "Mzabski", _A, [
        ("Laghouat", "Laghouat", "Amour Hills", 3.0, 33.3, M, "wool", "Laghuat", "Laghuatu"),
        ("El_Golea", "El-Golea", "Tademait", 2.9, 30.4, V, "camels", "Al-Kulaja", "Al-Kulai"),
        ("Ouargla", "Ouargla", "Mzab", 5.4, 31.7, V, "slaves", "Wargla", "Wargli"),
        ("In_Salah", "In Salah", "Tidikelt", 3.6, 28.0, V, "gold", "In Salah", "In Salah")],
     "Ghardaja, Guerrara, Berriane, Metlili, Tuggurt, Temacine, Sedrata, Melika"),
    ("Djerid", "Dżerid", "Dżeridu", "Sheikh", "Dżerydzki", _A, [
        ("Tozeur", "Tozeur", "Djerid", 8.2, 33.4, V, "sugar", "Tauzar", "Tauzaru"),
        ("Ghadames", "Ghadames", "Ghadames", 9.6, 30.1, M, "slaves camels", "Ghadamis", "Ghadamisu")],
     "Nefta, Gafsa, Kebili, Duz, Tamerza, Szebika, Dirdż, Sinawin"),
    ("Fezzan", "Fezzan", "Fezzanu", "Emir", "Fezzański", _A, [
        ("Sabha", "Sabha", "Fezzan", 14.0, 28.0, M, "slaves", "Sabha", "Sabhy"),
        ("Waddan", "Waddan", "Jufra", 16.1, 29.7, V, "camels", "Waddan", "Waddanu"),
        ("Zawila", "Zawila", "Murzuk", 16.6, 27.2, V, "slaves", "Zawila", "Zawili"),
        ("Zella", "Zella", "Haruj", 19.0, 28.9, V, "sulfur", "Zella", "Zelli")],
     "Murzuk, Ghat, Garama, Ubari, Hun, Sokna, Traghen, Brak"),
    ("Libyan Desert", "Pustynia Libijska", "Pustyni Libijskiej", "Sheikh", "Libijski", _A, [
        ("Awjila", "Awjila", "Awjila", 21.6, 29.3, V, "camels", "Audżila", "Audżili"),
        ("Kufra", "Kufra", "Kufra", 22.8, 26.6, V, "camels", "Kufra", "Kufry"),
        ("Siwa", "Siwa", "Siwa", 25.6, 29.4, M, "sugar", "Siwa", "Siwy")],
     "Dżalu, Dżaghbub, Tazirbu, Rebiana, Dżawf, Aghurmi, Umm Ubajda, Buzajma"),
    ("Thebaid", "Tebaida", "Tebaidy", "Emir", "Tebański", _A, [
        ("Asyut", "Asyut", "Asyut", 30.8, 27.4, V, "grain cotton", "Siut", "Siutu"),
        ("Bahariya", "Bahariya", "Bahariya", 28.6, 28.6, V, "wine", "Baharija", "Baharii"),
        ("Dakhla", "Dakhla", "Dakhla", 28.4, 25.8, M, "sugar", "Dachla", "Dachli"),
        ("Kharga", "Kharga", "Kharga", 30.6, 25.4, V, "camels", "Charga", "Chargi")],
     "Achmim, Farafra, Manfalut, Sohag, Girga, Baris, Mut, Al-Kasr"),
    ("Nubia", "Nubia", "Nubii", "King", "Nubijski", _A, [
        ("Faras", "Faras", "Nobatia", 31.6, 23.4, M, "gold ivory", "Faras", "Farasu"),
        ("Selima", "Selima", "Selima", None, (1655, 782), V, "slaves", "Selima", "Selimy")],
     "Ibrim, Dongola, Abu Simbel, Sai, Soba, Kerma, Meroe, Banganarti")]
VILLAGE_FIX = {  # small places in village_names.nut that are main towns now: region -> {old: new}
    "Yugra": {"Saranpaul": "Szekurja"}, "Mangazeya": {"Igarka": "Worogowo Dolne"},
    "Khorezm": {"Kungrad": "Chodżejli"}, "Tripolitania": {"Audżila": "Szahhat", "Siwa": "Tokra"}, "Egypt": {"Asjut": "Minja"},
    "Ifriqiya": {"Tozeur": "Zarzis"}, "Irtysh": {"Omsk": "Lebiażje"}, "Kipchak Steppe": {"Atbasar": "Dżaksy", "Kokczetaw": "Kijma"}}
JOIN = [  # new provinces of realms that exist: realm, province
    ("Yugra", ("Saranpaul", "Saranpaul", "Sosva", 61.4, 64.2, V, "furs", "Saranpaul", "Saranpaulu")),
    ("Kipchak Steppe", ("Karsakpay", "Karsakpay", "Turgay Desert", 65.2, 48.4, V, "tin", "Karsakpaj", "Karsakpaju")),
    ("Irtysh", ("Koryakov", "Koryakov", "Bayanaul", 76.3, 52.4, V, "coal", "Koriakow", "Koriakowa")),
    ("Khorezm", ("Vazir", "Vazir", "Sarykamysh", 56.0, 42.8, V, "wool", "Wazir", "Waziru")),
    ("Khorezm", ("Kungrad", "Kungrad", "Aral Delta", 58.6, 43.6, V, "fish", "Kungrad", "Kungradu")),
    ("Tatarstan", ("Uzen", "Uzen", "Uzen", 48.8, 51.6, V, "grain", "Uzeń", "Uzenia"))]
MOVED = {  # old provinces whose realm would fall apart into pieces -> the realm they touch
    "Surgut": "Yugra", "Luxor": "Thebaid", "Karkaraly": "Sary-Arka", "Orocarni": "Kulunda", "Sygnak": "Betpak-Dala", "Aral": "Kyzylkum", "Yangikent": "Kyzylkum"}
CAPITAL = {"Thebaid": "Luxor"}     # else the first province of the realm
NATIVE = {**dict.fromkeys(["Nenets Land", "Yugorsky", "Taz", "Pur", "Taymyr", "Putorana", "Iset", "Kulunda", "Yugra", "Tatarstan"], "northmen"),   # faith
          **dict.fromkeys(["Torgai", "Sary-Arka", "Betpak-Dala", "Ustyurt", "Kyzylkum", "Kipchak Steppe", "Irtysh", "Khorezm"], "rhun"),
          **dict.fromkeys(["Tafilalt", "Mzab", "Djerid", "Fezzan"], "eneidain"), **dict.fromkeys(["Libyan Desert", "Thebaid", "Nubia"], "southron")}


def load(argv):
    """the data module named by --data (default: this one) with NEW, its provinces as records"""
    import importlib
    S = importlib.import_module(argv[argv.index("--data") + 1] if "--data" in argv else "split_towns"); S.NEW = []
    for r, p in [(r[0], p) for r in S.REALMS for p in r[6]] + list(S.JOIN):
        S.NEW.append(dict(sett=p[0], prov=p[0] + "_Province", sett_disp=p[1], disp=p[2], lon=p[3], lat=None if p[3] is None else p[4],
                          tile=p[4] if p[3] is None else None, kind=p[5], res=p[6].split(), pl=p[7], gen=p[8], realm=r))
    assert len({e["sett"] for e in S.NEW}) == len(S.NEW) and all(r[4].endswith("i") for r in S.REALMS) and {e["realm"] for e in S.NEW} == set(S.NATIVE)
    return S
