// Realm (realm_data.regions name) -> the title its lord bears, used by the rank letters' "sovereign of many" list
// (letters_world.sovereignTitles, 2026-11-15): "Duke of Bohemia", "Knyaz of Ukraine", "Lord Proprietor of Carolinas".
// The words follow the land's own tradition. Orc, elf, dwarf and Angmari rulers use their own word everywhere
// (BY_RULESET). A realm missing here falls back to DEFAULT.

const DEFAULT = "Lord"

// ruler ruleset -> one word for every realm (the land's tradition means nothing to a warboss)
let BY_RULESET = {
    orcs = "Warlord"
    elves = "Lord"
    dwarves = "Thane"
    angmari = "Dread Lord"
}

// ruler ruleset -> the title for another people's whole core held ("King of Arnor")
let CORE_WORD = {
    orcs = "Overlord"
    elves = "High Lord"
    dwarves = "High Thane"
    angmari = "Witch-Lord"
}
const CORE_DEFAULT = "King"

let WORDS = {
    // ---- British Isles
    "Wessex" : "Lord Protector"
    "Dumnonia" : "Earl"
    "Northumbria" : "Earl"
    "Argyll" : "Mormaer"
    "Scotland" : "Thane"
    "Ireland" : "Lord"
    "Munster" : "Prince"
    // ---- France, Low Countries
    "Brittany" : "Duke"
    "Burgundy" : "Duke"
    "Champagne" : "Count"
    "Occitania" : "Marquis"
    "Low Countries" : "Stadtholder"
    // ---- Iberia
    "Leon" : "Count"
    "New Castile" : "Count"
    "Aragon" : "Count"
    "Valencia" : "Viceroy"
    "Andalusia" : "Marquis"
    "Portugal" : "Count"
    // ---- Italy and the islands
    "Lombardy" : "Duke"
    "Milano" : "Duke"  // rb-2026-11-28
    "Emilia-Romagna" : "Doge"  // rb-2026-11-28
    "Tuscany" : "Grand Duke"  // rb-2026-11-28
    "Bavaria" : "Grand Duke"  // rb-2026-11-28
    "Liguria" : "Doge"
    "Lazio" : "Senator"
    "Southern Italy" : "Prince"
    "Sicily" : "Count"
    "Sardinia" : "Judge"
    "Corsica" : "Count"
    // ---- the Empire's lands
    "Swabia" : "Duke"
    "Franconia" : "Margrave"
    "Westphalia" : "Count"
    "Lower Saxony" : "Duke"
    "Pomerania" : "Duke"
    "Switzerland" : "Landammann"
    "Austria" : "Archduke"
    "Bohemia" : "Duke"
    "Prussia" : "Duke"
    // ---- Poland, Lithuania, Ruthenia
    "Greater Poland" : "Duke"
    "Lesser Poland" : "Duke"
    "Lithuania" : "Grand Duke"
    "Livonia" : "Landmeister"
    "Belarus" : "Knyaz"
    "Ruthenia" : "Knyaz"
    "Ukraine" : "Knyaz"
    "Wild Fields" : "Hetman"
    // ---- Scandinavia, Finland
    "Denmark" : "Duke"
    "Skane" : "Count"
    "Norway" : "Jarl"
    "Sweden" : "Jarl"
    "Uplands" : "Lawspeaker"
    "Finland" : "Jarl"
    // ---- Danube and Balkans
    "Hungary" : "Palatine"
    "Transylvania" : "Voivode"
    "Moldova" : "Hospodar"
    "Dalmatia" : "Ban"
    "Bosnia" : "Ban"
    "Serbia" : "Grand Zupan"
    "Bulgaria" : "Tsar"
    "Albania" : "Prince"
    "Macedonia" : "Despot"
    "Peloponnese" : "Despot"
    "Thrace" : "Strategos"
    // ---- Russia and the steppe
    "Muscovy" : "Grand Prince"
    "Novgorod" : "Prince"
    "Pomorie" : "Knyaz"
    "Vyatka" : "Knyaz"
    "Perm" : "Knyaz"
    "Tatarstan" : "Khan"
    "Astrakhan" : "Khan"
    "Crimea" : "Khan"
    "Ciscaucasia" : "Prince"
    "Kazakh Steppe" : "Khan"
    "Kipchak Steppe" : "Khan"
    "Sibir" : "Khan"
    "Irtysh" : "Khan"
    "Baraba" : "Taishi"
    "Halogaland" : "Jarl"  // towns-2026-12-18
    "Norrland" : "Jarl"  // towns-2026-12-18
    "Lapland" : "Jarl"  // towns-2026-12-18
    "Bjarmia" : "Knyaz"  // towns-2026-12-18
    "Komi" : "Knyaz"  // towns-2026-12-18
    "Yugra" : "Knyaz"  // towns-2026-12-18
    "Yamal" : "Khan"  // towns-2026-12-18
    "Hy-Brasil" : "High King"  // towns-2026-12-18
    "Najd" : "Sheikh"  // split-3-2026-12-24
    "Belomorie" : "Prince"  // split-3-2026-12-24
    "Inupiat Land" : "Chief"  // split-na-2026-12-24
    "Yupik Land" : "Chief"  // split-na-2026-12-24
    "Tanana" : "Chief"  // split-na-2026-12-24
    "Klondike" : "Commissioner"  // split-na-2026-12-24
    "Mackenzie" : "Factor"  // split-na-2026-12-24
    "Kitikmeot" : "Chief"  // split-na-2026-12-24
    "Netsilik" : "Chief"  // split-na-2026-12-24
    "Keewatin" : "Factor"  // split-na-2026-12-24
    "Missinipi" : "Factor"  // split-na-2026-12-24
    "Nunavik" : "Chief"  // split-na-2026-12-24
    "Nenets Land" : "Khan"  // split-2026-12-24
    "Yugorsky" : "Khan"  // split-2026-12-24
    "Taz" : "Khan"  // split-2026-12-24
    "Pur" : "Khan"  // split-2026-12-24
    "Taymyr" : "Khan"  // split-2026-12-24
    "Putorana" : "Khan"  // split-2026-12-24
    "Iset" : "Khan"  // split-2026-12-24
    "Torgai" : "Khan"  // split-2026-12-24
    "Sary-Arka" : "Khan"  // split-2026-12-24
    "Betpak-Dala" : "Khan"  // split-2026-12-24
    "Kulunda" : "Khan"  // split-2026-12-24
    "Ustyurt" : "Khan"  // split-2026-12-24
    "Kyzylkum" : "Khan"  // split-2026-12-24
    "Tafilalt" : "Emir"  // split-2026-12-24
    "Mzab" : "Imam"  // split-2026-12-24
    "Djerid" : "Sheikh"  // split-2026-12-24
    "Fezzan" : "Emir"  // split-2026-12-24
    "Libyan Desert" : "Sheikh"  // split-2026-12-24
    "Thebaid" : "Emir"  // split-2026-12-24
    "Nubia" : "King"  // split-2026-12-24
    "Jalisco" : "Cazonci"  // world-2026-12-17
    "Yucatan" : "Halach Uinik"  // world-2026-12-17
    "Peten" : "Ahau"  // world-2026-12-17
    "Honduras" : "Ahau"  // world-2026-12-17
    "Nicaragua" : "Cacique"  // world-2026-12-17
    "Darien" : "Cacique"  // world-2026-12-17
    "Tairona" : "Cacique"  // world-2026-12-17
    "Muisca" : "Zipa"  // world-2026-12-17
    "Coquivacoa" : "Cacique"  // world-2026-12-17
    "Quitu" : "Shyri"  // world-2026-12-17
    "Orinoco" : "Cacique"  // world-2026-12-17
    "Guiana" : "Cacique"  // world-2026-12-17
    "Caqueta" : "Cacique"  // world-2026-12-17
    "Maynas" : "Curaca"  // world-2026-12-17
    "Solimoes" : "Tuxaua"  // world-2026-12-17
    "Madeira" : "Tuxaua"  // world-2026-12-17
    "Xingu" : "Cacique"  // world-2026-12-17
    "Grao-Para" : "Tuxaua"  // world-2026-12-17
    "Mato Grosso" : "Cacique"  // world-2026-12-17
    "Moxos" : "Curaca"  // world-2026-12-17
    "Chinchaysuyu" : "Apu"  // world-2026-12-17
    "Cuzco" : "Sapa Inca"  // world-2026-12-17
    "Collasuyu" : "Mallku"  // world-2026-12-17
    "Chiquitania" : "Cacique"  // world-2026-12-17
    "Atacama" : "Mallku"  // world-2026-12-17
    "Tucuman" : "Curaca"  // world-2026-12-17
    "Bahia" : "Morubixaba"  // world-2026-12-17
    "Minas" : "Morubixaba"  // world-2026-12-17
    "Guanabara" : "Morubixaba"  // world-2026-12-17
    "Goias" : "Cacique"  // world-2026-12-17
    "Guayra" : "Cacique"  // world-2026-12-17
    "Rio Grande" : "Cacique"  // world-2026-12-17
    "Paraguay" : "Mburuvicha"  // world-2026-12-17
    "Gran Chaco" : "Cacique"  // world-2026-12-17
    "Rio de la Plata" : "Cacique"  // world-2026-12-17
    "Banda Oriental" : "Cacique"  // world-2026-12-17
    "Cuyo" : "Toqui"  // world-2026-12-17
    "Chile" : "Toqui"  // world-2026-12-17
    "Araucania" : "Toqui"  // world-2026-12-17
    "Pampas" : "Toqui"  // world-2026-12-17
    "Patagonia" : "Lord"  // world-2026-12-17
    "Tierra del Fuego" : "Cacique"  // world-2026-12-17
    "Mangazeya" : "Prince"  // sib-2026-12-04
    "Narym" : "Prince"  // sib-2026-12-04
    "Yenisei" : "Prince"  // sib-2026-12-04
    "Chulym" : "Prince"  // sib-2026-12-04
    "Kuznetsk" : "Khan"  // sib-2026-12-04
    "Altai" : "Khan"  // sib-2026-12-04
    "Upper Irtysh" : "Khan"  // sib-2026-12-04
    "Dzungaria" : "Khan"  // sib-2026-12-04
    "Uyghuria" : "Idiqut"  // sib-2026-12-04
    "Tarim Basin" : "Khoja"  // sib-2026-12-04
    // ---- Anatolia, Caucasus
    "Bithynia" : "Bey"
    "Ionia" : "Bey"
    "Lycaonia" : "Bey"
    "Paphlagonia" : "Bey"
    "Cappadocia" : "Bey"
    "Armenia" : "Prince"
    "Georgia" : "Eristavi"
    "Azarbaijan" : "Khan"
    // ---- Levant, Mesopotamia, Arabia
    "Syria" : "Emir"
    "Judea" : "Ethnarch"
    "Nabataea" : "Sheikh"
    "Jazira" : "Atabeg"
    "Mesopotamia" : "Sultan"
    "Hejaz" : "Sharif"
    "Al-Hasa" : "Emir"
    "Yemen" : "Imam"
    "Hadramaut" : "Sheikh"
    "Dhofar" : "Emir"
    // ---- North Africa
    "Egypt" : "Sultan"
    "Tripolitania" : "Pasha"
    "Ifriqiya" : "Bey"
    "Maghreb" : "Emir"
    "Morocco" : "Sultan"
    // ---- Persia
    "Fars" : "Shah"
    "Media" : "Satrap"
    "Khorasan" : "Amir"
    "Sistan" : "Malik"
    "Zabulistan" : "Shah"
    // ---- Central Asia
    "Transoxiana" : "Amir"
    "Sogdiana" : "Ikhshid"
    "Khorezm" : "Shah"
    "Ferghana" : "Khan"
    "Tokharistan" : "Yabgu"
    "Turkestan" : "Khan"
    "Semirechye" : "Khan"
    "Altishahr" : "Khoja"
    // ---- India
    "Hindustan" : "Sultan"
    "Punjab" : "Maharaja"
    "Kashmir" : "Maharaja"
    "Sindh" : "Amir"
    "Rajputana" : "Rana"
    "Saurashtra" : "Jam"
    "Malwa" : "Raja"
    "Deccan" : "Nizam"
    "Telingana" : "Raja"
    "Konkan" : "Raja"
    "Karnata" : "Raya"
    "Kerala" : "Zamorin"
    "Tamilakam" : "Raja"
    // ---- North America
    "Alaska" : "Governor"
    "Yukon" : "Commissioner"
    "Great Slave" : "Factor"
    "Athabasca" : "Factor"
    "Alberta" : "Chief Factor"
    "Hudson Bay" : "Governor"
    "James Bay" : "Chief Trader"
    "Labrador" : "Superintendent"
    "Assiniboia" : "Governor"
    "Cascadia" : "Governor"
    "Oregon" : "Chief Factor"
    "Laurentia" : "Intendant"
    "Acadia" : "Seigneur"
    "Upper Canada" : "Lieutenant Governor"
    "Great Lakes" : "Seigneur"
    "New England" : "Governor"
    "Iroquoia" : "Sachem"
    "Appalachia" : "Lord"
    "Ohio Country" : "Lord"
    "Kentucky" : "Commissioner"
    "Carolinas" : "Lord Proprietor"
    "Coosa" : "Mico"
    "Deep South" : "Governor"
    "Florida" : "Adelantado"
    "Gulf Coast" : "Governor"
    "Mississippi" : "Great Sun"
    "Upper Mississippi" : "Commandant"
    "Illinois Country" : "Commandant"
    "Missouri" : "Commandant"
    "Ozarks" : "Lord"
    "Great Plains" : "Chief"
    "Northern Plains" : "Chief"
    "Dakota" : "Chief"
    "Llano Estacado" : "Lord"
    "Colorado" : "Lord"
    "Deseret" : "Governor"
    "California" : "Alcalde"
    "Sonora" : "Captain-General"
    "Chihuahua" : "Corregidor"
    "Tejas" : "Alcalde"
    "Nuevo Leon" : "Governor"
    "Huasteca" : "Cacique"
    "Anahuac" : "Tlatoani"
    // ---- Caribbean
    "Cuba" : "Captain-General"
    "Bahamas" : "Lord Proprietor"
    "Antilles" : "Governor"
    "Borinquen" : "Cacique"
    "Cibao" : "Cacique"
    // ---- South America
    "Tierra Firme" : "Governor"
    "New Granada" : "Viceroy"
    "Cauca" : "Corregidor"
    "Venezuela" : "Captain-General"
    "Llanos" : "Caudillo"
    "Paria" : "Adelantado"
    "Chimor" : "Lord"
    "Tallan" : "Curaca"
    "Ucayali" : "Curaca"
    "Loreto" : "Corregidor"
    "Maranon" : "Adelantado"
    "Vaupes" : "Chief"
    "Suriname" : "Governor"
    "Roraima" : "Commissioner"
    "Rio Negro" : "Captain-Major"
    "Amazonas" : "Donatary"
    "Baixo Amazonas" : "Captain-Major"
    "Lower Amazon" : "Captain-Major"
    "Tapajos" : "Chief"
    "Rondonia" : "Governor"
    "Para" : "Captain-Major"
    "Maranhao" : "Governor"
    "Piaui" : "Captain-Major"
    "Ceara" : "Donatary"
    "Potiguara" : "Chief"
    "Pernambuco" : "Donatary"
    "Sertao" : "Coronel"
    "Tocantins" : "Captain-Major"
}

// the title word for `realm` when held by a ruler of `ruleset`
function wordFor(realm, ruleset) {
    return BY_RULESET?[ruleset] ?? WORDS?[realm] ?? DEFAULT
}

function coreWordFor(ruleset) {
    return CORE_WORD?[ruleset] ?? CORE_DEFAULT
}

return { wordFor, coreWordFor, WORDS }
