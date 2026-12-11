// stewards_guard.nut (CORE) - user 2026-12-02: the Steward's Guard is a super-elite unit that exists only as the
// bodyguard of Gondor's faction leader. It is a general unit in the EDU (swapBodyguard only takes general units) with
// no recruit lines; this module keeps it out of the engine's random general-unit rotation and moves it with the title:
//   - Gondor's faction leader gets the Steward's Guard as his bodyguard
//   - any other Gondor general found with it (the old leader, a captured or demoted one) gets Boromir's Company back
// Runs when the campaign map opens, at Gondor's turn start, and when the leadership changes. Event handlers only.

const FACTION = "gondor"
const GUARD = "me_stewards_guards"
const DEFAULT_BG = "me_boromir_s_company"

let U = require("ss63.util")

function say(msg) {
    println($"ss63.stewards_guard: {msg}")
}

function unpool() {
    let t = ::units.get(GUARD)
    if (t != null)
        try { t.bodyguardPool = false } catch (e) { error($"ss63.stewards_guard: bodyguardPool: {e}\n") }
}

function swap(ch, unitName) {
    let bg = ch?.bodyguard
    if (bg == null || ::units.get(unitName) == null)
        return false
    let army = bg.army
    if (U.battlePending(army))
        return false
    if (army != null && (army.isNavy == true || army.transportingNavy != null))
        return false
    let men = bg.soldiers
    let uname = bg.name
    if (!ch.swapBodyguard(unitName, bg.experience ?? 0, bg.weaponLevel ?? 0, bg.armourLevel ?? 0))
        return false
    let nb = ch.bodyguard
    if (nb != null && unitName != GUARD && men != null && nb.soldiers > men)
        nb.soldiers = men
    if (nb != null && uname != null && uname != "")
        nb.name = uname
    return ch.bodyguard?.type?.name == unitName
}

function sweep(f) {
    if (f == null || f.name != FACTION)
        return
    local changed = 0
    for (local i = 0; i < (f.characterCount ?? 0); ++i) {
        let ch = f.character(i)
        let rec = ch?.record
        let have = ch?.bodyguard?.type?.name
        if (rec == null || have == null)
            continue
        if (rec.isLeader() && have != GUARD) {
            if (swap(ch, GUARD)) {
                changed++
                say($"{rec.fullName}: Steward's Guard")
            }
        }
        else if (!rec.isLeader() && have == GUARD) {
            if (swap(ch, DEFAULT_BG)) {
                changed++
                say($"{rec.fullName}: no longer leader -> {DEFAULT_BG}")
            }
        }
    }
    return changed
}

function safeSweep(f) {
    try { sweep(f) } catch (e) { error($"ss63.stewards_guard: {e}\n") }
}

U.onMapOpen("stewards_guard", function() {
    unpool()
    safeSweep(U.factionNamed(FACTION))
})
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == FACTION)
        safeSweep(e.faction)
})
::events.on("BecomesFactionLeader", function(e) {
    let f = e?.faction ?? e?.character?.faction
    if (f?.name == FACTION)
        safeSweep(f)
})

return { sweep }
