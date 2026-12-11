// Commonwealth chronicle: the names that unit_names draws on.
//   rulers  every faction leader the Commonwealth has had, with the rank he held while ruling (the last rank seen
//           is kept, so a Duke who died as a Duke stays a Duke). Cavalry: "Chorągiew Księcia Andrzeja Sapiehy".
//   lords   per realm region (realm_data.regions[].name, "Prussia"), the surnames of Commonwealth generals who
//           first appeared in it ("born" there) or held its region title. Handgunners: "Batalion Sapiehów".
//
// State (saved): ::persistent.chronicle = { rulers = [ {label, first, last, rank} ],
//   lords = { realmRegion -> [ {label, last} ] }, born = {label -> true} }
// Keyed by character label strings. Ranks come from ::persistent.realms.commonwealth.rank (realm_titles).
// Not a UI module: only registers event handlers; touches no game state at the top level. Loaded after cw_generals
// (its scan names new generals first) and region_titles.

const FACTION = "commonwealth"

let U = require("ss63.util")

function say(msg) {
    println($"ss63 chronicle: {msg}")
}

function P() {
    return U.saved("chronicle", { rulers = [], lords = {}, born = {} })
}

// Realm region name ("Prussia") of a province id ("Thorn_Province"); null when unknown.
function realmRegionOf(provinceId) {
    return U.realms().byProvince?[provinceId]?.name
}

function realmRegionAt(regionIndex) {
    let r = ::stratMap.region(regionIndex)
    return r == null ? null : realmRegionOf(r.name)
}

// [first, last] as the player sees them (cw_generals sets the record's real name, so the engine's parts are ours)
function nameParts(rec) {
    return [rec.displayFirstName ?? "", rec.displayLastName ?? ""]
}

function rankNow() {
    return ::persistent?.realms?[FACTION]?.rank ?? 0
}

// the base ladder (0-6) without the dominions, and the dominion crown: what the ruler is called (unit_names.rulerGenitive)
function baseRankNow() {
    let e = ::persistent?.realms?[FACTION]
    return e == null ? 0 : e.rank - (e?.won ?? []).len()
}

function recordRuler(f) {
    let rec = f.leader
    if (rec == null)
        return
    let label = require("ss63.labels").ensureLabel(rec)
    if (label == "")
        return
    let parts = nameParts(rec)
    if (parts[0] == "" && parts[1] == "")
        return
    let rulers = P().rulers
    let last = rulers.len() > 0 ? rulers[rulers.len() - 1] : null
    if (last != null && last.label == label) {
        last.rank = rankNow()
        last.baseRank <- baseRankNow()
        last.crown <- ::persistent?.realms?[FACTION]?.crown
        last.first = parts[0]
        last.last = parts[1]
        return
    }
    rulers.append({ label = label, first = parts[0], last = parts[1], rank = rankNow(), baseRank = baseRankNow(),
        crown = ::persistent?.realms?[FACTION]?.crown })
    say($"ruler {parts[0]} {parts[1]} (rank {rankNow()})")
}

function addLord(region, label, last) {
    if (region == null || last == "")
        return false
    let lords = P().lords
    if (!(region in lords))
        lords[region] <- []
    foreach (l in lords[region])
        if (l.label == label || l.last == last) // one entry per surname
            return false
    lords[region].append({ label = label, last = last })
    say($"lord {last} of {region}")
    return true
}

function scan(f) {
    let p = P()
    // generals seen for the first time: "born" in the realm region where they stand
    for (local i = 0; i < f.characterCount; ++i) {
        let c = f.character(i)
        if (c == null || !c.isGeneral())
            continue
        let rec = c.record
        if (rec == null || !rec.isAlive)
            continue
        let label = require("ss63.labels").ensureLabel(rec)
        if (label == "" || label in p.born)
            continue
        p.born[label] <- true
        addLord(realmRegionAt(c.regionId), label, nameParts(rec)[1])
    }
    // title holders (region_titles): the lord of the region even if he came from elsewhere
    let holders = ::persistent?.regionTitles?.holders
    if (holders != null) {
        foreach (rid, label in holders) {
            for (local i = 0; i < f.characterRecordCount; ++i) {
                let rec = f.characterRecord(i)
                if (rec == null || rec.label != label)
                    continue
                let r = U.realms().byId?[rid]
                if (r != null)
                    addLord(r.name, label, nameParts(rec)[1])
                break
            }
        }
    }
}

function update() {
    let f = U.factionNamed(FACTION)
    if (f == null)
        return
    recordRuler(f)
    scan(f)
}

function safeUpdate(what) {
    if (!U.mapUp())
        return
    try {
        update()
    }
    catch (err) {
        error($"ss63 chronicle: {what} failed: {err}")
    }
}

U.onMapReady("chronicle", @() safeUpdate("map load"))
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        safeUpdate("FactionTurnStart")
})
::events.on("BecomesFactionLeader", function(e) {
    if (e?.faction?.name == FACTION)
        safeUpdate("BecomesFactionLeader")
})
foreach (ev in ["CharacterComesOfAge", "BrotherAdopted", "AgentCreated"]) {
    let name = ev
    ::events.on(name, function(...) {
        safeUpdate(name)
    })
}

// ruler names are lists for unit_names; both return plain data
function rulers() {
    return P().rulers
}

function lordsOf(region) {
    return P().lords?[region] ?? []
}

return { realmRegionOf, realmRegionAt, rulers, lordsOf, update }
