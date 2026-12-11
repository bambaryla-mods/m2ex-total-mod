// Culture follows the conqueror (CORE module, 2026-12-04, user request).
//
// A settlement that changes hands keeps the old owner's town plan, walls and card art (vanilla: until it upgrades).
// Here, once its new owner has held it for HOLD turns, it converts to that owner's culture: Settlement.planFactionId
// written to the owner runs the engine's own culture conversion (models, fog-of-war object, strat terrain; saved).
// Every faction, rebels included; main settlements and secondaries (castles) alike.
//
// Ownership is read at each player turn start (and once when a campaign's map opens), so captures, revolts and gifts
// all count, whoever made them. A settlement that was already of a foreign plan when this module first ran keeps it
// (descr_strat set those up on purpose); only owner changes seen after that start a countdown. Retaking a town resets
// its countdown; a town back with the owner whose plan it already wears simply stops being watched.
// castles.nut still converts Commonwealth castles at once (convertCulture) - those never reach a countdown here.
//
// State (saved): ::persistent.culture_shift = {
//   owners = { "<settlement>": faction }            owner at the last pass
//   watch  = { "<settlement>": { owner, since } }   countdowns: held by `owner` since turn `since`
//   armed                                           the first pass (snapshot only) has run
// }

let U = require("ss63.util")

const HOLD = 5

function say(msg) {
    error($"ss63.culture_shift: {msg}\n")
}

function S() {
    return U.saved("culture_shift", { owners = {}, watch = {}, armed = false })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function convert(s, own) {
    try {
        s.planFactionId = own.id
        say($"{s.name}: now {own.name} culture")
        return true
    }
    catch (ex) {
        say($"{s.name}: conversion to {own.name} refused: {ex}")
        return false
    }
}

function visit(s, st, now) {
    let own = s?.owner
    let key = s?.name
    if (own == null || key == null || key == "")
        return
    let prev = st.owners?[key]
    st.owners[key] <- own.name
    if (!st.armed)
        return
    if (s.planFactionId == own.id) {
        if (key in st.watch)
            st.watch.$rawdelete(key)
        return
    }
    local w = st.watch?[key]
    if ((prev != null && prev != own.name) || (w != null && w.owner != own.name)) {
        w = { owner = own.name, since = now }
        st.watch[key] <- w
    }
    if (w != null && now - w.since >= HOLD && convert(s, own))
        st.watch.$rawdelete(key)
}

function tick() {
    if (::game.localFaction() == null)
        return
    let st = S()
    let now = turnNow()
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r == null)
            continue
        let c = r.settlementCount ?? 0
        for (local j = 0; j < c; ++j)
            visit(r.settlementAt(j), st, now)
    }
    st.armed = true
}

function run() {
    try { tick() } catch (ex) { say($"tick: {ex}") }
}

U.onMapReady("culture_shift", @() U.whenSafe("culture_shift", run))

::events.on("FactionTurnStart", function(e) {
    if (e?.faction != null && e.faction.name == ::game.localFaction()?.name)
        U.whenSafe("culture_shift", run)
})

return { tick, HOLD, S }
