// Settlement display names: "<city>, <region>" for every settlement (Gdańsk, Prussia), with the city in Polish
// while the Commonwealth holds it (Thorn -> Olsztyn) and its original name for any other owner.
// Data: ss63.realm_data - polishNames (internal settlement name -> Polish name), regions (realm region -> provinces)
// polishProvinces (province id -> Polish name, only where one fits) and polishRegions (realm region -> Polish name).
// Commonwealth-held: the city shows its Polish name, and its province gets its own Polish name (polishProvinces). When the
// Commonwealth holds EVERY province of a realm region, the region part of the label turns Polish too
// (Olsztyn, Prussia -> Olsztyn, Prusy). Internal names (what scripts and saves use) are never touched.
// No saved state: the names follow from ownership. The original display name is remembered per session from first
// sight (with any region suffix stripped, so a script_reload or a saved name does not stack suffixes).
//
// When: every map open (util.onMapOpen, which also covers a console script_reload), every event that can change a
// settlement's owner, and the local player's turn start as a safety net (it used to run at every faction's).
// CORE module: only registers handlers at load. No game calls at the top level.
//
// baseOf(settlement) gives the city part without the region (realm_titles uses it for "Barony of {capital}").

let U = require("ss63.util")

const FACTION = "commonwealth"
const SHOW_REGION = true // false: plain city names again

let originals = {} // internal name -> display name as the text files give it (this session only)
let bases = {}     // internal name -> the city part currently shown
let provOriginals = {} // province id ("Thorn_Province") -> its display name as the text files give it (this session only)

function say(msg) {
    println($"ss63 city_names: {msg}")
}

// "Gdańsk, Prussia" -> "Gdańsk" when the suffix is this settlement's region
local polishRegions = null // realm region name -> Polish name, set in refresh
local wholeRegion = {}     // realm region name -> true when every province is Commonwealth, set in refresh

function stripRegion(name, region) {
    if (region == null)
        return name
    foreach (rn in [region.name, polishRegions?[region.name]]) {
        if (rn == null)
            continue
        let suffix = $", {rn}"
        let n = name.len()
        let k = suffix.len()
        if (n > k && name.slice(n - k) == suffix)
            return name.slice(0, n - k)
    }
    return name
}

// a realm region as the labels name it: "Prusy" once all of it is ours, else "Prussia"
function regionShown(name) {
    return wholeRegion?[name] ? (polishRegions?[name] ?? name) : name
}

function ownerName(r) {
    return r?.faction?.name ?? r?.settlement?.owner?.name
}

function refresh() {
    let data = require("ss63.realm_data")
    let polishNames = data.polishNames
    polishRegions = data.polishRegions
    let polishProvinces = data.polishProvinces
    let textData = require("ss63.settlement_text_data")
    let regions = U.realms().byProvince
    local changed = 0
    let count = ::stratMap.regionCount()

    // Realm regions held entirely by the Commonwealth show their Polish name.
    let ownedBy = {}
    for (local i = 0; i < count; ++i) {
        let r = ::stratMap.region(i)
        if (r != null)
            ownedBy[r.name] <- ownerName(r)
    }
    wholeRegion = {}
    foreach (rr in data.regions) {
        local all = true
        foreach (p in rr.provinces) {
            if (ownedBy?[p] != FACTION) {
                all = false
                break
            }
        }
        wholeRegion[rr.name] <- all
    }

    for (local i = 0; i < count; ++i) {
        let r = ::stratMap.region(i)
        let s = r?.settlement
        if (s == null)
            continue
        let internal = s.name
        let rr = regions?[r.name]
        let polish = polishNames?[internal]
        let cw = s.owner?.name == FACTION
        if (!(internal in originals)) {
            // The text file is the truth (settlement_text_data, generated from it): the live displayName is our own
            // rename or a save's stale name. NOT game.stratText - that reads strat.txt and returns "" here, which made
            // every city whose English name equals its Polish one (Lviv = "Sandomierz") fall back to its internal id
            // (two "Lviv"s, "Lodz"; fixed 2026-11-15).
            let t = textData?[internal] ?? ""
            let cur = stripRegion(s.displayName ?? "", rr)
            originals[internal] <- t != "" ? t : ((cur == "" || (polish != null && cur == polish)) ? internal : cur)
        }
        let city = (polish != null && cw) ? polish : originals[internal]
        bases[internal] <- city
        local regionName = rr?.name
        if (regionName != null)
            regionName = regionShown(regionName)
        local prefix = ""   // "Ruins of " for a razed town (scars.nut); bases stay unprefixed
        try { prefix = require("ss63.scars").namePrefix(internal) } catch (_e) {}
        let want = prefix + ((SHOW_REGION && regionName != null) ? $"{city}, {regionName}" : city)
        if (s.displayName != want) {
            s.displayName = want
            changed++
        }
        // secondary castles (castles.nut, 2026-11-26): the main town's ENGLISH name, never the Polish one (Kassa stays
        // Kassa while the town is Koszyce), with the same region suffix
        for (local j = 1; j < (r.settlementCount ?? 1); ++j) {
            let c = r.settlementAt(j)
            let given = c == null ? null : require("ss63.outposts").shownOf(c.name)   // the player named it (2026-12-18)
            if (given != null) {
                bases[c.name] <- given
                if (c.displayName != given) {
                    c.displayName = given
                    changed++
                }
                continue
            }
            if (c == null || !c.isMinorSettlement || c.name.len() <= 7 || c.name.slice(c.name.len() - 7) != "_Castle")
                continue
            let C = require("ss63.castles")
            let eng = $"{C.ordinal(C.noOfName(c.name))}Castle of {textData?[internal] ?? originals[internal]}"   // "Castle of Kassa, Hungary" (user 2026-11-26)
            bases[c.name] <- eng
            let cwant = (SHOW_REGION && regionName != null) ? $"{eng}, {regionName}" : eng
            if (c.displayName != cwant) {
                c.displayName = cwant
                changed++
            }
        }

        // The province itself (Region.displayName, "Pomerelia" -> "Pomorze Gdańskie") while the Commonwealth holds it.
        let polishProv = polishProvinces?[r.name]
        if (polishProv == null)
            continue
        if (!(r.name in provOriginals)) {
            let t = textData?[r.name] ?? ""
            provOriginals[r.name] <- t != "" ? t : (r.displayName ?? "") // text first (saves keep old names)
        }
        let provWant = ownerName(r) == FACTION ? polishProv : provOriginals[r.name]
        if (r.displayName != provWant) {
            r.displayName = provWant
            changed++
        }
    }
    if (changed > 0)
        say($"renamed {changed} settlement/province name(s)")
}

function baseOf(s) {
    if (s == null)
        return null
    return bases?[s.name] ?? s.displayName
}

function safeRefresh(what) {
    try {
        refresh()
    }
    catch (err) {
        error($"ss63 city_names: refresh failed on {what}: {err}")
    }
}

U.onMapOpen("city_names", @() safeRefresh("map open"))

foreach (ev in ["GeneralCaptureSettlement", "OccupySettlement", "SackSettlement", "ExterminatePopulation",
        "GiveSettlement", "CityRebels"]) {
    let name = ev
    ::events.on(name, function(...) {
        safeRefresh(name)
    })
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.isPlayerControlled == 1)
        safeRefresh("FactionTurnStart")
})

return { refresh, baseOf, regionShown }
