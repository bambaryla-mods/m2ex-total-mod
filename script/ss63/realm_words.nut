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
