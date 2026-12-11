// No battering rams (2026-12-06). Sieges with a ram were unplayable: the men pushing it sit on skeletons whose
// push anims are commented out (MTW2_2H_Axe, MTW2_2HSwordsman, some MTW2_Spear), so every soldier hits
// "anim not valid: INVALID_ANIM" every tick - tens of thousands of fatal asserts and a frozen ram.
// Ladders, siege towers and sapping stay. CORE module: event handlers only. Applies to every faction.
//
// Two parts:
//  1. game.setSiegeEquipmentCost(0 = ram, COST): a ram never finishes. Not saved, so re-applied on every map open.
//  2. Any ram that still gets queued is cut out of the siege queue. Army.siegeQueueCount can only trim from the
//     END, so cutting a ram also drops whatever was queued after it - which is why the player's queue is scrubbed
//     every few ticks (the ram goes the moment it is clicked, before anything else lands behind it).
//     A ram is told apart by its cost: at COST nothing else comes close (ladder 15, tower 65, sap 75 by default).

let U = require("ss63.util")

const COST = 100000
const RAM_MIN_COST = 1000   // anything this dear in a siege queue is a ram
const TICK_EVERY = 15

function say(msg) { error($"ss63.no_rams: {msg}\n") }

function applyCost() {
    try {
        if (::game.setSiegeEquipmentCost(0, COST) != true)
            say($"setSiegeEquipmentCost(0, {COST}) refused")
    }
    catch (e) {
        say($"cost: {e}")
    }
}

local loggedTypes = false
function isRam(item) {
    return (item?.cost ?? 0) >= RAM_MIN_COST
}

// Trim one besieging army's queue at its first ram. Returns how many items went.
function scrubArmy(a) {
    if (a == null || !(a?.valid ?? true) || a?.siege == null)
        return 0
    let n = a?.siegeQueueCount ?? 0
    for (local i = 0; i < n; ++i) {
        let item = a.siegeQueueItem(i)
        if (!isRam(item))
            continue
        if (!loggedTypes) {
            loggedTypes = true
            say($"ram in queue: type={item?.type} cost={item?.cost} remaining={item?.remainingCost}")
        }
        a.siegeQueueCount = i
        return n - i
    }
    return 0
}

function scrubFaction(f) {
    local cut = 0
    if (f == null)
        return 0
    for (local i = 0; i < (f?.armyCount ?? 0); ++i) {
        try {
            cut += scrubArmy(f.army(i))
        }
        catch (e) {
            say($"scrub {f?.name}: {e}")
        }
    }
    return cut
}

U.onMapOpen("no_rams", function() {
    applyCost()
    let c = ::game.campaign()
    local cut = 0
    for (local i = 0; i < (c?.factionCount ?? 0); ++i)
        cut += scrubFaction(c.factionByOrder(i))
    if (cut > 0)
        say($"map open: cut {cut} queued item(s) at rams")
})

// AI: before and after its own turn (it queues during the turn; points are spent between turns).
::events.on("FactionTurnStart", function(e) { if (U.mapUp()) scrubFaction(e?.faction) })
::events.on("FactionTurnEnd", function(e) { if (U.mapUp()) scrubFaction(e?.faction) })

// Player: the siege panel queues a ram on click; take it out straight away.
local ticks = 0
::events.on("campaignTick", function(...) {
    if (++ticks % TICK_EVERY != 0 || !U.mapUp())
        return
    try {
        scrubFaction(::game.localFaction())
    }
    catch (e) {
        say($"tick: {e}")
    }
})

return { applyCost, scrubFaction, COST }
