// Army sort: puts an army's units in a fixed order every time the player selects it (or a settlement: its garrison).
// Standalone M2EX module. Install as <mod>/script/modules/army_sort/main.nut, next to the data.nut that
// make_army_sort.py writes for the mod's units; the base game's script loads everything in script/modules by itself.
// Guide: https://bambaryla-mods.github.io/m2ex-total-mod/army-sort.html
//
// The order is `cats` in data.nut; within a category units go by display name. Named generals stay where they are (the
// engine pins them). Only the player's own land armies are touched, on the campaign map, and never around a battle.
// The engine queues moves and the stack only changes once the queue drains, so this does ONE Army.moveUnit per
// campaign tick and reads the stack again before the next. Nothing is stored in the save.

let D = require("modules.army_sort.data")

const MAX_STEPS = 60      // moves before giving up on one army
let UNKNOWN = (D.cats.indexof("twohand") ?? D.cats.len()) + 0.5   // a unit data.nut does not list: after the two-handers

local job = null            // { army, steps }: the army being sorted
local prebattle = false     // the pre-battle scroll is open

function say(msg) {
    error($"army_sort: {msg}\n")
}

// Moving units while a battle is pending or being settled can crash the game: wait until it is over.
function battlePending(army) {
    return prebattle || ::battle.current() != null || army.inBattle || (army.battleOutcome ?? 0) != 0
        || army.battleFinished
}

// One move towards the order; true when there is nothing left to do. Generals keep their slots, the other units are
// sorted into the rest.
function step(army) {
    let units = []
    let slots = []
    for (local k = 0; k < (army.unitCount ?? 0); ++k) {
        let u = army.unit(k)
        if (u == null || u.general != null)
            continue
        slots.append(k)
        units.append({ u, k, id = u.id, rank = D.rank?[u.type?.name ?? ""] ?? UNKNOWN,
            name = u.type?.displayName ?? u.type?.name ?? "" })
    }
    let want = clone units
    want.sort(@(a, b) a.rank <=> b.rank || a.name <=> b.name || a.k <=> b.k)
    foreach (i, w in want)
        if (w.id != units[i].id) {
            army.moveUnit(w.u, slots[i])
            return false
        }
    return true
}

function onSelected(army) {
    if (army == null || !army.valid || army.isNavy == true || (army.unitCount ?? 0) < 2)
        return
    if (army.faction?.id == ::game.localFactionId())
        job = { army, steps = 0 }
}

::events.on("CharacterSelected", function(e) {
    try {
        let ch = e?.character ?? require("game.ui").cardManager()?.selectedCharacter
        onSelected(ch?.bodyguard?.army ?? ch?.army)
    }
    catch (err) { say($"CharacterSelected failed: {err}") }
})

::events.on("SettlementSelected", function(e) {
    try {
        let s = e?.settlement ?? require("game.ui").cardManager()?.selectedSettlement
        onSelected(s?.army)
    }
    catch (err) { say($"SettlementSelected failed: {err}") }
})

::events.on("campaignTick", function(...) {
    if (job == null)
        return
    let j = job
    try {
        if (!j.army.valid)
            job = null
        else if (!battlePending(j.army) && (++j.steps > MAX_STEPS || step(j.army)))
            job = null
    }
    catch (err) {
        say($"sorting failed: {err}")
        job = null
    }
})

::events.on("PreBattlePanelOpen", function(...) { prebattle = true })
::events.on("PostBattle", function(...) { prebattle = false })
::events.on("PreBattleWithdrawal", function(...) { prebattle = false })
::events.on("FactionTurnStart", function(...) { prebattle = false })
::events.on("unloadCampaign", function(...) {
    job = null
    prebattle = false
})

return { sort = onSelected, busy = @() job != null }
