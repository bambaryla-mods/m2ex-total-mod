// Commonwealth generals: a name from the pool of the school he learnt (feature 5; lineage traits were dropped
// 2026-11-16, user: "renames are based on the school that the guy learnt, instead of what he was born with").
// The starting generals get the same treatment once (st.startersDone); after that only new characters are processed.
//
// 2026-11-29 (bodyguard allegiance): NOTHING schools a general by where he is any more. He is sworn in the bodyguard
// window (allegiance.swear) or arrives sworn (starting generals, crowned kings, Sejm officers); until then he waits
// unnamed on the retry list and is named by the next scan after he swears. A general is bound to his first school for good (schools.pupilOf), so a name is never redrawn.
//
// State (saved): ::persistent.cwGenerals = { seen = {label -> true}, startersDone, bgDone = {label -> true},
//   retry = {label -> turn first looked at} = the unschooled waiting list,
//   due = {label -> {id, turn}} = the school of the province he appeared in, taught at that turn }
// Keys are character label strings, never game references.
//
// School -> name pool: Polonus polish, Britonus english, Romanus latin, Burgensis by the regional pool of the province
// he stands in (see burgherPool), Renaissance french. Native school -> the engine's name stays.
//
// The name is set as the record's real name (shortName / lastName = data/text/names.txt keys; the Phase 0 probe showed
// shortName takes any names.txt key, and every pool name is in names.txt), so the engine adds the titles and saves it.
// Not a UI module: it only registers event handlers, so it is loaded at plugin load.

let U = require("ss63.util")

const FACTION = "commonwealth"

function say(msg) {
    error($"ss63 cw_generals: {msg}") // error level: the mod's cfg hides println
}

function P() {
    let st = U.saved("cwGenerals", { seen = {}, startersDone = false, bgDone = {}, retry = {}, due = {} })
    if (!("due" in st))
        st.due <- {}
    return st
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function faction() {
    return U.factionNamed(FACTION)
}

// Stable key: the record's script label, assigned ("ss63_<n>") if it has none. fullName is not usable: it
// changes when we rename the character.
function labelOf(rec) {
    return require("ss63.labels").ensureLabel(rec)
}

// deterministic string hash (djb2, kept to 28 bits so it never overflows)
function hashOf(s) {
    local h = 5381
    for (local i = 0; i < s.len(); ++i)
        h = (h * 33 + s[i]) & 0x0FFFFFFF
    return h
}

// --- school -----------------------------------------------------------------------------------------------------

// school key (name pool / bodyguard / title words) -> its *_Schooling trait; the keys are schools.SCHOOLS[*].trait
let SCHOOLINGS = [["Polonus", "Polonus_Schooling"], ["Romanus", "Roman_Schooling"], ["Britonus", "British_Schooling"],
    ["Burgensis", "Burger_Schooling"], ["Renaissance", "Renaissance_Schooling"], ["Nativus", "Native_Schooling"],
    ["Apostate", "Apostate"], ["Hunter", "Hunter_of_the_Dark"]]   // the two non-school allegiances (2026-11-29)

// the school he learnt (a *_Schooling trait at level 1+), or null while unschooled. A general only ever has one
// (schools.pupilOf); should an old save hold several, the highest level wins.
function schoolOf(rec) {
    local best = null
    local bestLv = 0
    foreach (p in SCHOOLINGS) {
        let lv = rec.traitLevel(p[1]) ?? 0
        if (lv > bestLv) {
            best = p[0]
            bestLv = lv
        }
    }
    return best
}

function regionOf(ch) {
    let id = ch.regionId
    if (id == null)
        return null
    return ::stratMap.region(id)
}



// --- names ----------------------------------------------------------------------------------------------------

// legion (from realm_data) -> burgher name pool; generated from _session_tools/burgher_name_pools.py, default german
let BURGHER_POOLS = {
    Aegyptus = "arabic"
    Africa = "arabic"
    Anatolia = "greek"
    Aquitania = "french"
    Arabia = "arabic"
    Armenia = "persian"
    Armorica = "french"
    Baetica = "spanish"
    Belgica = "dutch"
    Bohemia = "german"
    Britannia = "english"
    Caledonia = "scottish"
    Campania = "italian"
    Cappadocia = "greek"
    Caucasia = "persian"
    Cilicia = "greek"
    Cisalpina = "italian"
    Cyprus = "greek"
    Cyrenaica = "arabic"
    Dacia = "romanian"
    Dalmatia = "southslav"
    Etruria = "italian"
    Fennia = "scandinavian"
    Gallia = "french"
    Germania = "german"
    Graecia = "greek"
    Helvetia = "german"
    Hibernia = "irish"
    Hispania = "spanish"
    Latium = "italian"
    Lituania = "polish"
    Livonia = "german"
    Lusitania = "portuguese"
    Mauretania = "arabic"
    Mesopotamia = "arabic"
    Moesia = "southslav"
    Moscovia = "russian"
    Narbonensis = "french"
    Noricum = "german"
    Palaestina = "arabic"
    Pannonia = "hungarian"
    Persia = "persian"
    Polonia = "polish"
    Pontus = "greek"
    Ruthenia = "ruthenian"
    Sardinia = "italian"
    Sarmatia = "russian"
    Scandinavia = "scandinavian"
    Sicilia = "italian"
    Syria = "arabic"
    Tarraconensis = "spanish"
    Thracia = "greek"
    Transoxiana = "persian"
}

function burgherPool(ch) {
    let rname = regionOf(ch)?.name
    if (rname != null) {
        let legion = require("ss63.realm_data")?.provinces?[rname]?.legion
        if (legion != null && legion in BURGHER_POOLS)
            return BURGHER_POOLS[legion]
    }
    return "german"
}

function poolFor(school, ch) {
    if (school == "Polonus")
        return "polish"
    if (school == "Britonus")
        return "english"
    if (school == "Romanus")
        return "latin"
    if (school == "Burgensis" || school == "Apostate" || school == "Hunter")
        return burgherPool(ch)   // Apostates and Hunters take a local name the Burgher way (user 2026-11-29)
    if (school == "Renaissance")
        return "french"
    return null // Nativus: the engine's name stays
}

function nameKey(s) {
    local out = ""
    foreach (ch in s)
        out += ch == ' ' ? "_" : ch.tochar()
    return out
}

function pickName(poolName, label) {
    let pools = require("ss63.cw_name_pools")
    let pool = pools?[poolName]
    if (pool == null || pool.first.len() == 0 || pool.last.len() == 0)
        return null
    let h = hashOf(label)
    let first = pool.first[h % pool.first.len()]
    let last = pool.last[(h / 7 + 13 * h) % pool.last.len()]
    return {first = first, last = last}
}

// --- processing -----------------------------------------------------------------------------------------------

// true: decided for good (named, or nothing to do). false: not schooled yet, look again on a later scan.
// firstLook / starters are kept for the caller's bookkeeping only (2026-11-29: no province schooling any more).
function process(rec, label, firstLook, starters = false) {
    let ch = rec.character
    if (ch == null)
        return false
    local school = schoolOf(rec)   // 2026-11-29: no province schooling; he is sworn by the bodyguard window (allegiance.nut)
    if (school != null && label in P().due)
        P().due.$rawdelete(label)
    if (school == null)
        return false // unschooled: the caller keeps him on the waiting list
    let poolName = poolFor(school, ch)
    if (poolName == null)
        return true
    let n = pickName(poolName, label)
    if (n == null) {
        say($"{label}: pool '{poolName}' missing or empty")
        return true
    }
    // names.txt keys use _ for spaces ("z Bedkowic" -> z_Bedkowic)
    rec.shortName = nameKey(n.first)
    rec.lastName = nameKey(n.last)
    say($"{label}: {n.first} {n.last} ({school} school, {poolName}) -> shows as '{rec.displayName}'")
    return true // saved with the record; nothing to re-apply
}

// --- bodyguard: every Commonwealth general starts on Volunteer Infantry BG, the only general unit (2026-11-21,
// docs/features/2026-11-21-generals-service.md); the once-only swap to the school swordsmen is gone.

function scan() {
    let f = faction()
    if (f == null)
        return
    let st = P()
    let first = !st.startersDone // one-off pass over the generals that were already there
    let turn = turnNow()
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let rec = f.characterRecord(i)
        if (rec == null || !rec.isAlive || !rec.isMale)
            continue
        let ch = rec.character
        if (ch == null || !ch.isGeneral())
            continue
        let label = labelOf(rec)
        if (label == "")
            continue
        if (label in st.seen)
            continue
        let firstLook = !(label in st.retry)
        local done = true
        try {
            done = process(rec, label, firstLook, first)
        }
        catch (err) {
            say($"process failed for {label}: {err}")
        }
        if (done) {
            st.seen[label] <- true
            if (label in st.retry)
                st.retry.$rawdelete(label)
            continue
        }
        if (firstLook) {
            st.retry[label] <- turn // unschooled: named once a school teaches him (checked every scan)
            say($"{label}: not schooled yet, waiting")
        }
    }
    if (first) {
        st.startersDone = true
        say($"starting generals processed, {st.seen.len()} character(s) known")
    }
}

// --- events ---------------------------------------------------------------------------------------------------

local scanSoon = false // a hint event asked for a scan; it runs on the next campaign tick

foreach (ev in ["FactionTurnStart", "FactionTurnEnd"]) {
    ::events.on(ev, function(e) {
        if (e?.faction?.name != FACTION)
            return
        try {
            scan()
        }
        catch (err) {
            say($"scan failed: {err}")
        }
    })
}

// hints: the turn scans catch anything these miss. The scan is deferred to the next tick, so the new character is
// fully set up (position, settlement) before we look at him.
foreach (ev in ["CharacterComesOfAge", "BrotherAdopted", "AgentCreated", "CharacterMarriesPrincess"]) {
    ::events.on(ev, function(...) {
        scanSoon = true
    })
}

::events.on("campaignTick", function(...) {
    if (!scanSoon)
        return
    scanSoon = false
    try {
        scan()
    }
    catch (err) {
        say($"scan failed: {err}")
    }
})

return { scan = scan, schoolOf = schoolOf }
