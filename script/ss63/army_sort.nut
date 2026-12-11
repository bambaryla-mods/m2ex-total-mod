// Army sort on selection (CORE module, 2026-11-29; docs/superpowers/specs/2026-11-29-army-sort-design.md).
// Every time the player selects one of his armies (or a settlement: its garrison), its units are put in the user's
// order: heavy cav, light cav, missile cav, spear, spearwall, halberd, sword/axe 1h, two-hander, archer, crossbow, gun,
// artillery; by display name within a category (army_sort_data.nut, generated offline from the model skeletons).
// Named generals stay at the front (the engine pins them). The reorder is a selection sort done ONE Army.moveUnit per
// campaign tick: the engine queues moves and the stack only reorders when the queue drains, so each step re-reads the
// stack. The unit moved at step i always sits at or after slot i, so the insert lands exactly at i.

let U = require("ss63.util")
let D = require("ss63.army_sort_data")

const MAX_STEPS = 60
let UNKNOWN = D.cats.indexof("twohand") + 0.5   // an unknown type: the end of the melee block (spec)

function say(msg) {
    error($"ss63.army_sort: {msg}\n")
}

local job = null          // { army, steps }

function rankOf(u) {
    return D.rank?[u?.type?.name ?? ""] ?? UNKNOWN
}

function nameOf(u) {
    return u?.type?.displayName ?? u?.type?.name ?? ""
}

// the stack's units now, and the order they should be in (generals first, as they stand)
function plan(army) {
    let cur = []
    for (local k = 0; k < (army.unitCount ?? 0); ++k) {
        let u = army.unit(k)
        if (u != null)
            cur.append({ u, id = u.id, k, gen = u.general != null, rank = rankOf(u), name = nameOf(u) })
    }
    let gens = cur.filter(@(x) x.gen)
    let rest = cur.filter(@(x) !x.gen)
    rest.sort(function(a, b) {
        let r = a.rank <=> b.rank
        if (r != 0)
            return r
        let n = a.name <=> b.name
        return n != 0 ? n : a.k <=> b.k
    })
    let want = []
    want.extend(gens)
    want.extend(rest)
    return { cur, want }
}

// true when the army is in order (nothing left to do). Generals keep their slots (the engine pins them); the other
// units are sorted into the remaining slots, so a general standing mid-stack does not stop the sort.
function step(army) {
    let p = plan(army)
    let slots = []
    foreach (i, x in p.cur)
        if (!x.gen)
            slots.append(i)
    let rest = p.want.filter(@(x) !x.gen)
    foreach (j, i in slots) {
        if (p.cur[i].id == rest[j].id)
            continue
        army.moveUnit(rest[j].u, i)
        return false
    }
    return true
}

function sortArmy(army) {
    if (army == null || !army.valid || army.isNavy == true || (army.unitCount ?? 0) < 2)
        return false
    if (army.faction?.id != ::game.localFactionId())
        return false
    job = { army, steps = 0 }
    return true
}

function armyOfCharacter(ch) {
    return ch?.bodyguard?.army ?? ch?.army
}

function onSelected(army) {
    if (army == null)
        return
    U.whenSafe("army_sort", function() {
        sortArmy(army)
        return true
    }, army)
}

::events.on("CharacterSelected", function(e) {
    try {
        local ch = e?.character
        if (ch == null)
            ch = require("game.ui").cardManager()?.selectedCharacter
        if (ch != null && ch.faction?.id == ::game.localFactionId())
            onSelected(armyOfCharacter(ch))
    }
    catch (err) { say($"CharacterSelected failed: {err}") }
})

::events.on("SettlementSelected", function(e) {
    try {
        local s = e?.settlement
        if (s == null)
            s = require("game.ui").cardManager()?.selectedSettlement
        if (s != null && s.owner?.id == ::game.localFactionId())
            onSelected(s.army)
    }
    catch (err) { say($"SettlementSelected failed: {err}") }
})

::events.on("campaignTick", function(...) {
    if (job == null)
        return
    let j = job
    try {
        if (!j.army.valid || U.battlePending(j.army) || ++j.steps > MAX_STEPS || step(j.army))
            job = null
    }
    catch (err) {
        say($"step failed: {err}")
        job = null
    }
})

::events.on("unloadCampaign", function(...) {
    job = null
})

// in order? (for tests) - rank sequence non-decreasing and names ascending within a rank, generals ignored
function inOrder(army) {
    let p = plan(army)
    local prev = null
    foreach (x in p.cur) {
        if (x.gen)
            continue
        if (prev != null && (x.rank < prev.rank || (x.rank == prev.rank && x.name < prev.name)))
            return false
        prev = x
    }
    return true
}

return { sortArmy, inOrder, plan, rankOf, busy = @() job != null }
