"""New provinces of the satellite world map (2026-12-17): South America, Mexico, Central America; plus the owner
changes of the existing American provinces. User: no islands; Uruks + Angmar in South America, Forest Herds in the
jungles, Scaled Host in Mexico, North America = yrch, dwarves (svart) and the other hordes.
REALMS: (name, Polish, Polish genitive, ruler word, Polish adjective, native faith, owner, provinces)
province: (key, settlement display, province display, lon, lat, level (c = castle), resources, Polish city name[, owner])"""
V, T, L, C, XL = "village", "town", "large_town", "city", "large_city"
F, U, A, R, S = "forest", "uruks", "dominion", "slave", "saurians"
REALMS = [
 # ------------------------------------------------ Mexico and Central America: the Scaled Host
 ("Anahuac", "Anahuac", "Anahuacu", "Tlatoani", "Anahuacki", "eneidain", S, [
  ("Tenochtitlan", "Tenochtitlan", "Mexico", -99.1, 19.5, XL, "gold chocolate", "Tenochtitlan"),
  ("Tzintzuntzan", "Tzintzuntzan", "Michoacan", -101.6, 19.6, T, "silver fish", "Tzintzuntzan"),
  ("Zaachila", "Zaachila", "Oaxaca", -96.8, 16.9, C, "dyes gold", "Zaachila")]),
 ("Jalisco", "Jalisco", "Jalisco", "Cazonci", "Jaliski", "eneidain", S, [
  ("Tonallan", "Tonallan", "Jalisco", -103.3, 20.8, T, "silver tobacco", "Tonallan"),
  ("Chicomoztoc", "Chicomoztoc", "Zacatecas", -102.6, 22.9, "cV", "silver", "Chicomoztoc"),
  ("Guadiana", "Guadiana", "Durango", -104.7, 24.6, V, "iron", "Guadiana")]),
 ("Nuevo Leon", "Nowe Leon", "Nowego Leonu", "Cacique", "Nowoleoński", "eneidain", S, [
  ("Monterrey", "Monterrey", "Monterrey", -100.4, 25.6, V, "iron wool", "Monterrey"),
  ("Coahuila", "Coahuila", "Coahuila", -102.2, 27.4, V, "wool", "Coahuila"),
  ("Tamuin", "Tamuin", "Tamaulipas", -99.0, 22.2, T, "cotton fish", "Tamuin")]),
 ("Yucatan", "Jukatan", "Jukatanu", "Halach Uinik", "Jukatański", "eneidain", S, [
  ("Tho", "T'ho", "Yucatan", -89.5, 20.6, L, "cotton", "T'ho"),
  ("Chetumal", "Chetumal", "Chetumal", -88.6, 18.7, V, "chocolate fish", "Chetumal"),
  ("Champoton", "Champoton", "Campeche", -90.6, 18.9, V, "timber", "Champoton")]),
 ("Peten", "Peten", "Petenu", "Ahau", "Peteński", "eneidain", S, [
  ("Tikal", "Tikal", "Peten", -90.0, 16.9, T, "timber spices", "Tikal"),
  ("Iximche", "Iximche", "Guatemala", -91.0, 14.9, C, "chocolate dyes", "Iximche"),
  ("Chiapan", "Chiapan", "Chiapas", -93.0, 16.6, V, "amber", "Chiapan")]),
 ("Honduras", "Honduras", "Hondurasu", "Ahau", "Honduraski", "eneidain", S, [
  ("Copan", "Copan", "Copan", -88.8, 14.4, V, "tobacco", "Copan"),
  ("Comayagua", "Comayagua", "Honduras", -86.9, 14.5, V, "silver", "Comayagua"),
  ("Mosquitia", "Mosquitia", "Mosquitia", -84.6, 14.4, V, "timber fish", "Moskitia")]),
 ("Nicaragua", "Nikaragua", "Nikaragui", "Cacique", "Nikaraguański", "eneidain", S, [
  ("Nagarando", "Nagarando", "Nicaragua", -86.5, 12.6, T, "chocolate", "Nagarando"),
  ("Guarco", "Guarco", "Costa Rica", -83.9, 9.9, V, "gold", "Guarco")]),
 ("Darien", "Darien", "Darienu", "Cacique", "Darieński", "eneidain", S, [
  ("Veragua", "Veragua", "Veragua", -81.7, 8.5, V, "gold fish", "Veragua"),
  ("Panama", "Panama", "Darien", -78.9, 8.9, T, "gold fish", "Panama")]),
 # ------------------------------------------------ Andes north
 ("Tairona", "Tairona", "Tairony", "Cacique", "Tairoński", "eneidain", R, [
  ("Tairona", "Tairona", "Magdalena", -73.9, 10.7, "cV", "gold", "Tairona"),
  ("Zenu", "Zenu", "Sinu", -75.5, 8.9, V, "gold fish", "Zenu"),
  ("Antioquia", "Antioquia", "Antioquia", -75.7, 6.5, V, "gold", "Antioquia")]),
 ("Muisca", "Muiska", "Muiski", "Zipa", "Muiski", "eneidain", R, [
  ("Bacata", "Bacata", "Muisca", -74.1, 4.5, T, "gold dyes", "Bacata"),
  ("Hunza", "Hunza", "Boyaca", -72.9, 6.2, V, "silver", "Hunza"),
  ("Popayan", "Popayan", "Cauca", -76.5, 2.6, V, "gold", "Popayan")]),
 ("Coquivacoa", "Coquivacoa", "Coquivacoi", "Cacique", "Coquivacki", "eneidain", R, [
  ("Maracaibo", "Maracaibo", "Coquivacoa", -72.0, 10.4, V, "fish dyes", "Maracaibo"),
  ("Coro", "Coro", "Falcon", -69.7, 11.0, V, "wool fish", "Coro"),
  ("Timotes", "Timotes", "Merida", -70.9, 8.6, "cV", "wool", "Timotes")]),
 ("Paria", "Paria", "Parii", "Cacique", "Paryjski", "eneidain", R, [
  ("Caracas", "Caracas", "Caracas", -67.2, 10.1, V, "chocolate sugar", "Caracas"),
  ("Cumana", "Cumana", "Paria", -64.4, 10.0, V, "fish chocolate", "Cumana"),
  ("Apure", "Apure", "Apure", -68.4, 7.8, V, "dogs", "Apure")]),
 ("Quitu", "Quitu", "Quitu", "Shyri", "Quitański", "eneidain", R, [
  ("Quito", "Quito", "Quitu", -78.5, -0.2, "cT", "gold wool", "Quito"),
  ("Tomebamba", "Tomebamba", "Canari", -79.0, -2.8, T, "gold", "Tomebamba"),
  ("Tumbes", "Tumbes", "Tumbes", -80.1, -4.6, V, "fish cotton", "Tumbes")]),
 # ------------------------------------------------ Orinoco, Guiana, Amazon: the Forest Herds
 ("Orinoco", "Orinoko", "Orinoka", "Cacique", "Orinocki", "orcish", F, [
  ("Angostura", "Angostura", "Orinoco", -63.6, 7.7, T, "timber chocolate", "Angostura"),
  ("Atures", "Atures", "Atures", -66.9, 5.6, V, "timber", "Atures"),
  ("Guaviare", "Guaviare", "Guaviare", -70.3, 3.9, V, "dyes", "Guaviare")]),
 ("Guiana", "Gujana", "Gujany", "Cacique", "Gujański", "orcish", F, [
  ("Essequibo", "Essequibo", "Essequibo", -58.7, 6.0, V, "sugar timber", "Essequibo"),
  ("Surinen", "Surinen", "Suriname", -55.8, 5.0, V, "sugar", "Surinen"),
  ("Cayenne", "Cayenne", "Cayenne", -53.0, 4.0, V, "spices", "Cayenne"),
  ("Pacaraima", "Pacaraima", "Roraima", -61.2, 4.3, "cV", "gold", "Pacaraima")]),
 ("Rio Negro", "Rio Negro", "Rio Negro", "Tuxaua", "Rionegryjski", "orcish", F, [
  ("Manaos", "Manaos", "Manaos", -60.2, -2.9, L, "timber spices", "Manaos"),
  ("Mariua", "Mariua", "Rio Negro", -63.2, -0.8, V, "timber", "Mariua"),
  ("Rio_Branco", "Uraricoera", "Rio Branco", -60.9, 1.6, V, "dogs", "Uraricoera"),
  ("Marabitanas", "Marabitanas", "Upper Rio Negro", -66.8, 0.6, V, "spices", "Marabitanas")]),
 ("Caqueta", "Caqueta", "Caquety", "Cacique", "Caquetański", "orcish", F, [
  ("Florencia", "Andaqui", "Caqueta", -75.0, 1.1, V, "timber dyes", "Andaqui"),
  ("Vaupes", "Vaupes", "Vaupes", -70.9, 1.0, V, "timber", "Vaupes"),
  ("Putumayo", "Putumayo", "Putumayo", -72.4, -1.6, V, "spices", "Putumayo")]),
 ("Maynas", "Maynas", "Maynasu", "Curaca", "Majnaski", "orcish", F, [
  ("Maynas", "Maynas", "Maynas", -73.4, -4.1, T, "timber spices", "Maynas"),
  ("Canelos", "Canelos", "Canelos", -76.3, -2.0, V, "spices", "Canelos"),
  ("Moyobamba", "Moyobamba", "Moyobamba", -76.4, -5.8, V, "dyes", "Moyobamba")]),
 ("Ucayali", "Ucayali", "Ucayali", "Curaca", "Ukajalski", "orcish", F, [
  ("Ucayali", "Ucayali", "Ucayali", -74.1, -8.6, V, "timber", "Ucayali"),
  ("Jurua", "Jurua", "Jurua", -71.6, -6.9, V, "timber", "Jurua"),
  ("Manu", "Manu", "Manu", -71.0, -11.2, V, "gold", "Manu")]),
 ("Solimoes", "Solimoes", "Solimoes", "Tuxaua", "Solimoeski", "orcish", F, [
  ("Tefe", "Tefe", "Solimoes", -64.8, -3.6, V, "fish timber", "Tefe"),
  ("Yurimaguas", "Yurimaguas", "Japura", -68.2, -2.6, V, "fish", "Yurimaguas"),
  ("Tapaua", "Tapaua", "Purus", -67.0, -6.2, V, "timber", "Tapaua")]),
 ("Madeira", "Madeira", "Madeiry", "Tuxaua", "Maderski", "orcish", F, [
  ("Aripuana", "Aripuana", "Aripuana", -61.0, -6.4, V, "timber", "Aripuana"),
  ("Jamari", "Jamari", "Madeira", -63.6, -9.2, V, "gold timber", "Jamari"),
  ("Aquiri", "Aquiri", "Acre", -67.8, -9.9, V, "timber", "Aquiri")]),
 ("Tapajos", "Tapajos", "Tapajosu", "Tuxaua", "Tapajoski", "orcish", F, [
  ("Tapajos", "Tapajos", "Tapajos", -55.0, -3.0, L, "chocolate fish", "Tapajos"),
  ("Munduruku", "Munduruku", "Munduruku", -57.6, -6.2, V, "gold", "Munduruku"),
  ("Trombetas", "Trombetas", "Trombetas", -56.6, -0.8, V, "timber", "Trombetas")]),
 ("Xingu", "Xingu", "Xingu", "Cacique", "Xingujski", "orcish", F, [
  ("Altamira", "Altamira", "Xingu", -52.2, -3.9, V, "timber dyes", "Altamira"),
  ("Kayapo", "Kayapo", "Carajas", -51.6, -7.4, V, "iron", "Kayapo"),
  ("Cachimbo", "Cachimbo", "Cachimbo", -55.2, -9.0, "cV", "timber", "Cachimbo")]),
 ("Grao-Para", "Grao-Para", "Grao-Para", "Tuxaua", "Gropariański", "orcish", F, [
  ("Mairi", "Mairi", "Grao-Para", -48.5, -2.0, T, "spices sugar", "Mairi"),
  ("Macapa", "Macapa", "Amapa", -51.6, 0.7, V, "fish timber", "Macapa"),
  ("Maraba", "Maraba", "Tocantins", -48.7, -5.4, V, "iron", "Maraba")]),
 ("Maranhao", "Maranhao", "Maranhao", "Morubixaba", "Maranioński", "orcish", F, [
  ("Upaon", "Upaon", "Maranhao", -44.9, -3.7, T, "sugar fish", "Upaon"),
  ("Pastos_Bons", "Pastos Bons", "Parnaiba", -44.4, -6.9, V, "cotton", "Pastos Bons"),
  ("Piaui", "Piaui", "Piaui", -42.0, -5.0, V, "dogs", "Piaui")]),
 ("Mato Grosso", "Mato Grosso", "Mato Grosso", "Cacique", "Matogroski", "orcish", F, [
  ("Cuiaba", "Cuiaba", "Cuiaba", -56.0, -15.6, V, "gold", "Cuiaba"),
  ("Kuhikugu", "Kuhikugu", "Upper Xingu", -53.3, -12.4, T, "timber", "Kuhikugu"),
  ("Juruena", "Juruena", "Juruena", -58.5, -11.6, V, "timber", "Juruena"),
  ("Pareci", "Pareci", "Guapore", -59.6, -14.4, V, "gold", "Pareci")]),
 ("Moxos", "Moxos", "Moxos", "Curaca", "Moksoski", "orcish", F, [
  ("Moxos", "Moxos", "Moxos", -65.1, -14.6, V, "fish", "Moxos"),
  ("Mamore", "Mamore", "Mamore", -65.4, -11.4, V, "timber", "Mamore")]),
 # ------------------------------------------------ the Andes
 ("Chimor", "Chimor", "Chimoru", "Ciquic", "Chimorski", "eneidain", R, [
  ("Chan_Chan", "Chan Chan", "Chimor", -78.6, -8.3, L, "gold cotton", "Chan Chan"),
  ("Cajamarca", "Cajamarca", "Cajamarca", -79.1, -6.6, "cV", "silver wool", "Cajamarca"),
  ("Huanuco", "Huanuco", "Huanuco", -76.5, -10.0, V, "silver", "Huanuco")]),
 ("Chinchaysuyu", "Chinchaysuyu", "Chinchaysuyu", "Apu", "Czinczasujski", "eneidain", R, [
  ("Pachacamac", "Pachacamac", "Pachacamac", -76.5, -12.1, T, "fish cotton", "Pachacamac"),
  ("Huamanga", "Huamanga", "Huari", -74.2, -13.0, V, "wool", "Huamanga"),
  ("Nazca", "Nazca", "Nazca", -74.7, -15.0, V, "dyes", "Nazca")]),
 ("Cuzco", "Cuzco", "Cuzco", "Sapa Inca", "Kuskański", "eneidain", R, [
  ("Cuzco", "Cuzco", "Cuzco", -71.9, -13.5, C, "gold silver", "Cuzco"),
  ("Arequipa", "Arequipa", "Contisuyu", -71.7, -16.2, V, "wool", "Arequipa")]),
 ("Collasuyu", "Collasuyu", "Collasuyu", "Mallku", "Kolasujski", "eneidain", R, [
  ("Tiwanaku", "Tiwanaku", "Collao", -68.6, -16.8, T, "wool tin", "Tiwanaku"),
  ("Oruro", "Oruro", "Oruro", -67.2, -18.7, V, "tin", "Oruro"),
  ("Chuquisaca", "Chuquisaca", "Charcas", -64.9, -19.4, V, "silver", "Chuquisaca"),
  ("Potosi", "Potosi", "Lipez", -66.3, -21.2, "cV", "silver silver", "Potosi")]),
 ("Chiquitania", "Chiquitania", "Chiquitanii", "Cacique", "Czikitański", "orcish", R, [
  ("Samaipata", "Samaipata", "Grigota", -63.0, -17.6, "cV", "timber", "Samaipata"),
  ("Chiquitos", "Chiquitos", "Chiquitos", -60.4, -17.6, V, "cotton", "Chiquitos"),
  ("Xarayes", "Xarayes", "Pantanal", -57.2, -19.2, V, "fish", "Xarayes")]),
 ("Atacama", "Atakama", "Atakamy", "Mallku", "Atakamski", "eneidain", R, [
  ("Arica", "Arica", "Arica", -69.8, -18.7, V, "fish silver", "Arica"),
  ("Atacama", "Atacama", "Atacama", -68.7, -22.6, V, "silver sulfur", "Atakama"),
  ("Copiapo", "Copiapo", "Copiapo", -70.0, -27.2, V, "gold", "Copiapo")]),
 ("Tucuman", "Tucuman", "Tucumanu", "Curaca", "Tukumański", "eneidain", R, [
  ("Tucuman", "Tucuman", "Tucuman", -65.2, -27.0, T, "cotton", "Tucuman"),
  ("Salta", "Salta", "Salta", -65.3, -24.6, V, "silver", "Salta"),
  ("Famatina", "Famatina", "Famatina", -67.4, -29.3, V, "gold", "Famatina")]),
 # ------------------------------------------------ Uruks: south-east Brazil, by the Middle-earth bridge
 ("Bahia", "Bahia", "Bahii", "Morubixaba", "Bahijski", "orcish", U, [
  ("Kirimure", "Kirimure", "Bahia", -39.3, -12.6, T, "sugar slaves", "Kirimure"),
  ("Ilheus", "Ilheus", "Ilheus", -40.4, -14.8, V, "timber", "Ilheus"),
  ("Pindorama", "Pindorama", "Porto Seguro", -40.0, -17.0, V, "timber fish", "Pindorama")]),
 ("Minas", "Minas", "Minas", "Morubixaba", "Minaski", "orcish", U, [
  ("Vila_Rica", "Vila Rica", "Minas", -43.8, -20.0, "cT", "iron gold", "Vila Rica"),
  ("Tejuco", "Tejuco", "Sertao", -43.5, -17.2, V, "iron", "Tejuco"),
  ("Goitaca", "Goitaca", "Espirito Santo", -41.0, -20.4, V, "fish", "Goitaca")]),
 ("Guanabara", "Guanabara", "Guanabary", "Morubixaba", "Guanabarski", "orcish", U, [
  ("Guanabara", "Guanabara", "Guanabara", -43.4, -22.4, T, "sugar iron", "Guanabara"),
  ("Piratininga", "Piratininga", "Sao Vicente", -46.6, -23.1, V, "timber", "Piratininga")]),
 # ------------------------------------------------ the rest of Brazil
 ("Pernambuco", "Pernambuco", "Pernambuco", "Morubixaba", "Pernambukański", "orcish", R, [
  ("Olinda", "Olinda", "Pernambuco", -35.8, -8.4, T, "sugar dyes", "Olinda"),
  ("Potengi", "Potengi", "Potiguara", -36.2, -6.0, V, "sugar fish", "Potengi"),
  ("Mucuripe", "Mucuripe", "Ceara", -39.0, -4.3, V, "cotton fish", "Mucuripe"),
  ("Opara", "Opara", "Sao Francisco", -40.2, -9.5, V, "wool", "Opara")]),
 ("Goias", "Goias", "Goiasu", "Cacique", "Gojaski", "orcish", R, [
  ("Goias", "Goias", "Goias", -50.0, -16.0, V, "gold", "Goias"),
  ("Natividade", "Natividade", "Jalapao", -47.7, -11.7, V, "gold", "Natividade"),
  ("Araguaia", "Araguaia", "Araguaia", -50.6, -11.0, V, "fish", "Araguaia"),
  ("Paracatu", "Paracatu", "Paracatu", -46.9, -17.4, V, "wool", "Paracatu")]),
 ("Guayra", "Guayra", "Guayry", "Cacique", "Guajrański", "orcish", R, [
  ("Guayra", "Guayra", "Guayra", -52.8, -23.8, V, "timber", "Guayra"),
  ("Tiete", "Tiete", "Tiete", -49.8, -21.2, V, "sugar", "Tiete"),
  ("Curitiba", "Curitiba", "Curitiba", -49.8, -25.3, V, "timber", "Kurytyba")]),
 ("Rio Grande", "Rio Grande", "Rio Grande", "Cacique", "Riograndzki", "northmen", R, [
  ("Desterro", "Desterro", "Santa Catarina", -49.6, -27.7, V, "fish", "Desterro"),
  ("Viamao", "Viamao", "Viamao", -51.3, -30.0, V, "wool", "Viamao"),
  ("Tape", "Tape", "Tape", -54.4, -29.6, V, "wool", "Tape")]),
 ("Paraguay", "Paragwaj", "Paragwaju", "Mburuvicha", "Paragwajski", "orcish", R, [
  ("Asuncion", "Asuncion", "Paraguay", -57.3, -25.4, T, "tobacco cotton", "Asuncion"),
  ("Itatin", "Itatin", "Itatin", -56.6, -22.6, V, "timber", "Itatin"),
  ("Itapua", "Itapua", "Itapua", -55.9, -27.2, V, "timber", "Itapua")]),
 ("Gran Chaco", "Gran Chaco", "Gran Chaco", "Cacique", "Czakoski", "orcish", R, [
  ("Pilcomayo", "Pilcomayo", "Pilcomayo", -61.6, -22.0, V, "dogs", "Pilcomayo"),
  ("Toba", "Toba", "Toba", -60.6, -25.3, V, "timber", "Toba"),
  ("Abipon", "Abipon", "Abipon", -60.2, -28.6, V, "dogs wool", "Abipon")]),
 # ------------------------------------------------ the southern cone
 ("Rio de la Plata", "La Plata", "La Platy", "Cacique", "Laplacki", "northmen", R, [
  ("Querandi", "Querandi", "Rio de la Plata", -59.2, -34.8, T, "grain wool", "Querandi"),
  ("Santa_Fe", "Santa Fe", "Santa Fe", -61.0, -31.6, V, "grain", "Santa Fe"),
  ("Comechingon", "Comechingon", "Comechingonia", -64.4, -31.4, "cV", "silver", "Comechingon")]),
 ("Banda Oriental", "Banda Oriental", "Banda Oriental", "Cacique", "Wschodni", "northmen", R, [
  ("Charrua", "Charrua", "Charrua", -56.2, -34.1, V, "wool fish", "Charrua"),
  ("Yapeyu", "Yapeyu", "Yapeyu", -57.0, -30.9, V, "wool", "Yapeyu")]),
 ("Cuyo", "Cuyo", "Cuyo", "Toqui", "Kujański", "northmen", R, [
  ("Huentota", "Huentota", "Cuyo", -68.2, -32.8, V, "wine", "Huentota"),
  ("Payun", "Payun", "Payun", -68.5, -35.8, V, "silver", "Payun"),
  ("Rankul", "Rankul", "Mamull Mapu", -65.0, -35.7, V, "dogs", "Rankul")]),
 ("Chile", "Chile", "Chile", "Toqui", "Chilijski", "northmen", R, [
  ("Mapocho", "Mapocho", "Mapocho", -70.8, -33.5, T, "wine silver", "Mapocho"),
  ("Coquimbo", "Coquimbo", "Coquimbo", -70.9, -30.2, V, "silver fish", "Coquimbo")]),
 ("Araucania", "Araukania", "Araukanii", "Toqui", "Araukański", "northmen", R, [
  ("Penco", "Penco", "Arauco", -72.5, -37.0, V, "timber fish", "Penco"),
  ("Ainil", "Ainil", "Los Rios", -72.6, -39.7, V, "timber", "Ainil"),
  ("Melipulli", "Melipulli", "Los Lagos", -72.8, -41.7, V, "fish timber", "Melipulli")]),
 ("Pampas", "Pampa", "Pampy", "Toqui", "Pampaski", "northmen", R, [
  ("Huecufu", "Huecufu", "Puelmapu", -62.3, -38.3, V, "grain", "Huecufu"),
  ("Tandil", "Tandil", "Tandil", -59.3, -37.2, V, "wool", "Tandil"),
  ("Neuquen", "Neuquen", "Neuquen", -68.6, -39.0, V, "wool", "Neuquen")]),
 ("Patagonia", "Patagonia", "Patagonii", "Lord", "Patagoński", "angmari", A, [
  ("Aonikenk", "Aonikenk", "Aonikenk", -69.9, -49.6, XL, "iron wool", "Aonikenk"),
  ("Chonk", "Chonk", "Chubut", -66.9, -46.0, C, "coal iron", "Chonk"),
  ("Chubut", "Teushen", "Teushen", -66.6, -43.0, V, "wool", "Teushen", R),
  ("Aysen", "Aysen", "Aysen", -71.9, -45.9, V, "timber", "Aysen", R)]),
 ("Tierra del Fuego", "Ziemia Ognista", "Ziemi Ognistej", "Cacique", "Ognistoziemski", "angmari", R, [
  ("Kaweskar", "Kaweskar", "Magallanes", -71.0, -52.6, V, "fish coal", "Kaweskar", A),
  ("Selknam", "Selk'nam", "Tierra del Fuego", -68.3, -54.2, V, "fish", "Selk'nam")]),
]
NEW = []      # dicts
for _n, _pl, _gen, _word, _adj, _faith, _own, _ps in REALMS:
    for p in _ps:
        lv = p[5]; castle = lv.startswith("c") and lv not in (C,)
        lv = {"cV": V, "cT": T, "cL": L}.get(lv, lv)
        NEW.append(dict(sett=p[0], prov=p[0] + "_Province", sett_disp=p[1], disp=p[2], lon=p[3], lat=p[4], level=lv,
                        kind="castle" if castle else "town", res=p[6].split(), pl=p[7], owner=p[8] if len(p) > 8 else _own, realm=_n))
REMOVED = ["Havana", "Nassau", "Camaguey", "Cubanacan", "Santiago_de_Cuba", "San_Juan"]
OWNER = {}    # existing settlements that change hands
for own, ss in {
    "saurians": "Culiacan Ures Chihuahua Loreto Paquime Veracruz",
    "yrch": "Minneapolis Kansas_City Des_Moines Omaha Duluth Springfield_MO Fargo Pawnee Cedar_Rapids "
            "Hochelaga Kjipuktuk Manahatta Onondaga Ossossane Patuxet Stadacona Werowocomoco",
    "lizards": "Kenora Thompson The_Pas Red_River Regina Wanuskewin Kitchi Pickle_Lake",
    "svart": "Calgary Edmonton Napi Vancouver Medford Ozette Grande_Prairie Prince_Rupert",
    "slave": "Kodiak Sitka Athabasca Tinde",
    "deadelves": "Ohlone Lubbock San_Antonio"}.items():
    for s in ss.split():
        OWNER[s] = own
import towns as _tw                        # the town changes of 2026-12-18: 24 more provinces, two gone
NEW += _tw.NEW; REMOVED += list(_tw.REMOVED)
assert len({e["sett"] for e in NEW}) == len(NEW)
# faction moves (2026-12-18, faction_moves.py --build): final owners of the settlements that change hands
import faction_moves as _fm
MOVES = _fm.load()
if MOVES:
    for e in NEW:
        e["owner"] = MOVES["owner"].get(e["sett"], e["owner"])
    _newset = {e["sett"] for e in NEW}
    OWNER.update({s: o for s, o in MOVES["owner"].items() if s not in _newset and s not in REMOVED})
if __name__ == "__main__":
    import sys, os; from collections import Counter
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import proj as P
    print(len(NEW), Counter(e["owner"] for e in NEW), "realms", len(REALMS))
    q = [(P.ame(e["lon"], e["lat"]), e["sett"]) for e in NEW]
    for i, (a, n) in enumerate(q):
        for b, m in q[:i]:
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
            if d < 15.5: print("close", n, m, round(d, 1))
    t = {l.strip() for l in open("data/world/maps/base/descr_regions.txt", encoding="latin-1")}
    print("clash:", [e["sett"] for e in NEW if e["sett"] in t or e["prov"] in t])
    nm = open("script/ss63/realm_data.nut", encoding="utf8").read()
    print("realm clash:", [r[0] for r in REALMS if f'name = "{r[0]}"' in nm])
