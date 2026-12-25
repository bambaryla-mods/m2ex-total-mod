// The peoples of the Commonwealth (2026-12-25; docs/superpowers/specs/2026-12-25-peoples-of-the-commonwealth-design.md).
// Which people lives in which realm region, and what follows from it:
//   - a general sworn in a people's land takes a name of that people, his rank stays his school's (cw_generals.nut)
//   - two men of random freed peoples stand at the Election Sejm (reigns.nut)
// id = a pool of cw_name_pools.nut; adj = "a Czech lord"; draw = false: never drawn for the Sejm, because the men of the
// Britonus and Burgher schools carry those names already. The Polish regions are left out on purpose: a man sworn at home
// takes his school's names. So are Siberia, India, the Americas and Middle-earth: no people of ours lives there.
// No state here. Names: _session_tools/burgher_name_pools.py.

let U = require("ss63.util")

let LIST = [
    { id = "czech", adj = "Czech", regions = ["Prague"] }
    { id = "hungarian", adj = "Hungarian", regions = ["Esztergom"] }
    { id = "lithuanian", adj = "Lithuanian", regions = ["Vilnius2"] }
    { id = "ruthenian", adj = "Ruthenian", regions = ["Mensk", "Zhytomyr", "Kiev", "Oleshe"] }
    { id = "russian", adj = "Russian", regions = ["Moscow", "Novgorod", "Yaroslavl", "Khlynov", "Kem", "Pustozersk", "Cherdyn", "Perm"] }
    { id = "romanian", adj = "Romanian", regions = ["Baia", "Brasov"] }
    { id = "southslav", adj = "South Slavic", regions = ["Bobovac", "Vidin", "Belgrade", "Zagreb"] }
    { id = "albanian", adj = "Albanian", regions = ["Durazzo"] }
    { id = "greek", adj = "Greek", regions = ["Thessalonica", "Corinth", "Constantinople", "Nicaea", "Smyrna", "Iconium", "Malatya", "Sinop"] }
    { id = "german", adj = "German", draw = false, regions = ["Munich", "Frankfurt", "Hannover", "Stettin", "Munster", "Bern", "Vienna", "Riga"] }
    { id = "dutch", adj = "Dutch", regions = ["Groningen"] }
    { id = "scandinavian", adj = "Scandinavian", regions = ["Arhus", "Nidaros", "Eikundarsund", "Lund", "Nykoeping", "Hamar", "Umea"] }
    { id = "finnish", adj = "Finnish", regions = ["Turku", "Tornea"] }
    { id = "english", adj = "English", draw = false, regions = ["Exeter", "York", "London"] }
    { id = "scottish", adj = "Scottish", regions = ["Argyll", "Edinburgh"] }
    { id = "irish", adj = "Irish", regions = ["Dublin", "Mayo", "Hy_Brasil"] }
    { id = "french", adj = "French", regions = ["Rennes", "Dijon", "Rheims", "Marseille"] }
    { id = "spanish", adj = "Spanish", regions = ["Cordoba", "Leon", "Madrid", "Zaragoza", "Valencia"] }
    { id = "portuguese", adj = "Portuguese", regions = ["Lisbon"] }
    { id = "italian", adj = "Italian", regions = ["Naples", "Venice", "Genoa", "Milan", "Florence", "Rome", "Sassari", "Syracuse"] }
    { id = "georgian", adj = "Georgian", regions = ["Kutaisi"] }
    { id = "armenian", adj = "Armenian", regions = ["Yerevan"] }
    { id = "arabic", adj = "Arab", regions = ["Al-Mu'miniya", "Cairo", "Faras", "Luxor", "Tozeur", "Oran", "Laghouat", "Zafar", "Shibam", "Mecca",
        "Sanaa", "Sabha", "Tripoli", "Awjila", "Benghazi", "Marrakesh", "Sijilmasa", "Edessa", "Baghdad", "Hail", "Jerusalem", "Al_Aqaba", "Antioch"] }
    { id = "persian", adj = "Persian", regions = ["Kermanshah", "Shiraz", "Merv", "Ray", "Zaranj", "Kabul", "Balkh", "Samarkand", "Khiva", "Tashkent"] }
    { id = "turkic", adj = "Turkic", regions = ["Astrakhan", "Izium", "Caffa", "Jaiksk", "Kazan", "Kashgar", "Dzhezkazgan", "Chuguchak", "Urgench", "Ulytau",
        "Tamdy", "Kokshetau", "Balasagun", "Kucha", "Kostanay", "Taraz", "Mangyshlak", "Beshbalik"] }
]

let BY_REGION = {}
let BY_ID = {}
foreach (p in LIST) {
    BY_ID[p.id] <- p
    foreach (r in p.regions)
        BY_REGION[r] <- p.id
}

// the lords who stand, by "a Czech ..., from Bohemia": (adjective, land)
let ORIGIN = [
    @(a, l) $"{a} lord from {l}"
    @(a, l) $"{a} knight from {l}"
    @(a, l) $"{a} nobleman whose lands lie in {l}"
    @(a, l) $"{a} captain who fought for the freedom of {l}"
    @(a, l) $"{a} judge from {l}"
]

function an(word) {
    return ("AEIOU".indexof(word.slice(0, 1).toupper()) != null ? "an " : "a ") + word
}

let origin = @(id, land, h) an(ORIGIN[h % ORIGIN.len()](BY_ID[id].adj, land))
let adjOf = @(id) BY_ID?[id]?.adj ?? ""

// the people (pool id) of a realm region / of a province, or null
let ofRegion = @(id) BY_REGION?[id]
let ofProvince = @(p) BY_REGION?[U.realms().byProvince?[p]?.id]

// the peoples who may stand: [{ id, regions = the free ones }]; free(region id) -> bool
function able(free) {
    return LIST.filter(@(p) p?.draw ?? true).map(@(p) { id = p.id, regions = p.regions.filter(free) }).filter(@(p) p.regions.len() > 0)
}

// n of them by lot, never one twice; roll(n) -> 0 .. n-1
function pick(list, n, roll) {
    let left = clone list
    let out = []
    while (out.len() < n && left.len() > 0)
        out.append(left.remove(roll(left.len())))
    return out
}

// the seat a province votes for: each seat's chance is its following (1 when unknown); roll(n) -> 0 .. n-1
function voter(seats, follow, roll) {
    local all = 0
    foreach (s in seats)
        all += follow?[s] ?? 1
    if (all <= 0)
        return null
    local r = roll(all)
    foreach (s in seats) {
        r -= follow?[s] ?? 1
        if (r < 0)
            return s
    }
    return null
}

return { ofRegion, ofProvince, adjOf, origin, able, pick, voter }
