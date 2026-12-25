// Which Commonwealth generals and captains stand in the field without orders (CORE module, 2026-12-20). The window is
// field_orders_window.nut.
//
// Listed: a general or captain who leads a land army outside every settlement, castle and fort, is not aboard a
// fleet and not besieging, can still move, has not left the tile he began the turn on, and has no multi-turn move.
//
// The engine has no "has a queued move" field, only the MultiTurnMove event when the order is given. So a general who
// gets one is marked as marching, and at each new turn the mark stays only while the march goes on: he walked last turn
// (or got the order then) and used up his movement. One who stopped with points left has arrived; one who did not move
// had his order cancelled.
//
// State (saved): ::persistent.fieldOrders = { turn, shown, start = {label -> "x,y"}, low = {label -> least share of
//   movement left this turn}, march = {label -> turn of the order} }

let U = require("ss63.util")
let SV = require("ss63.service")

const FACTION = "commonwealth"
const TICK_EVERY = 10
const SPENT = 0.15    // a share of movement too small for another step over rough ground

function say(msg) {
    error($"ss63.field_orders: {msg}\n")
}

function P() {
    return U.saved("fieldOrders", { turn = -1, shown = -1, start = {}, low = {}, march = {} })
}

function tileKey(ch) {
    return $"{ch.x},{ch.y}"
}

function shareLeft(ch) {
    let full = ch.movementPointsPerTurnWithArmy ?? 0
    return full > 0 ? (ch.movementPoints ?? 0) / full.tofloat() : 0.0
}

function ours() {
    return ::game.localFaction()?.name == FACTION
}

// the stack he is in: a captain has no bodyguard unit, only the stack he commands
function armyOf(ch) {
    return ch.bodyguard?.army ?? ch.army
}

function keyOf(ch) {
    let l = require("ss63.labels").ensureLabel(ch.record)
    return l != "" ? l : $"{ch.index}:{ch.generation}"
}

// Follow everyone's movement. It must also run while the turn ends: that is when the marches go on.
function sample() {
    let st = P()
    let C = ::game.campaign()
    if (C == null || !ours())
        return
    let gens = SV.generals()   // captains included
    if (C.currentFaction?.name == FACTION && C.turnNumber != st.turn) {
        let march = {}
        foreach (g in gens) {
            let l = keyOf(g.ch)
            if (!(l in st.march) || (st.low?[l] ?? 1.0) >= SPENT)
                continue
            if (st.march[l] == st.turn || st.start?[l] != tileKey(g.ch))
                march[l] <- st.march[l]
        }
        st.march = march
        st.start = {}
        st.low = {}
        st.turn = C.turnNumber
    }
    foreach (g in gens) {
        let l = keyOf(g.ch)
        if (!(l in st.start))
            st.start[l] <- tileKey(g.ch)
        let s = shareLeft(g.ch)
        if (s < (st.low?[l] ?? 2.0))
            st.low[l] <- s
    }
}

function inField(ch) {
    let a = armyOf(ch)
    return a != null && a.leader?.index == ch.index && !a.isNavy && a.transportingNavy == null
        && a.inSettlement() == null && a.inFort() == null
        && a.besiegedSettlement == null && a.besiegedFort == null
}

// [{ ch, rec, label, units }]
function idle() {
    let st = P()
    let out = []
    if (!ours())
        return out
    foreach (g in SV.generals()) {
        let l = keyOf(g.ch)
        if (l in st.march || (st.start?[l] ?? tileKey(g.ch)) != tileKey(g.ch) || !inField(g.ch) || !g.ch.canMove())
            continue
        out.append({ ch = g.ch, rec = g.rec, label = l, units = armyOf(g.ch).unitCount })
    }
    return out
}

// true once per player turn, when the window should look whether to open
function popupDue() {
    let st = P()
    let C = ::game.campaign()
    return C != null && ours() && C.currentFaction?.name == FACTION && st.turn == C.turnNumber && st.shown != st.turn
}

function popupShown() {
    let st = P()
    st.shown = st.turn
}

::events.on("MultiTurnMove", function(e) {
    try {
        local ch = e?.character
        if (ch == null)
            ch = require("game.ui").cardManager()?.selectedCharacter
        if (ch?.record == null || ch.faction?.name != FACTION || !ours() || !ch.isGeneral())
            return
        P().march[keyOf(ch)] <- ::game.campaign().turnNumber
    }
    catch (err) { say($"MultiTurnMove failed: {err}") }
})

local ticks = 0
local failed = false
::events.on("campaignTick", function(...) {
    if (++ticks % TICK_EVERY != 0 || !U.mapUp())
        return
    try {
        sample()
    }
    catch (err) {
        if (!failed)    // once, not every tick
            say($"sample failed: {err}")
        failed = true
    }
})

return { idle, popupDue, popupShown }
