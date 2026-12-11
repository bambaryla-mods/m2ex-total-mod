// Neighbours (CORE module, 2026-12-06): which factions border the local player's territory, from the engine's own
// border map (Faction.isNeighbourFaction, recomputed whenever regions change hands). Replaces the old first-contact
// ("we have met") record of letters_world. No letters of its own: a hook for other modules.
//
// Scanned at the player's turn start and turn end (so the player's own conquests show the same turn) and on map ready.
// scan() is idempotent and cheap (one engine call per faction): a module that reads the record at a turn start calls it
// first, so it never depends on module load order.
//
// API:
//   scan()                 bring the record up to date; fires the hooks for every change
//   isNeighbour(name)      borders the player now (as of the last scan)
//   wasNeighbour(name)     has bordered the player at some point in this campaign
//   current() / ever()     tables name -> true (do not modify)
//   onGained(id, fn)       fn(name) when a faction starts bordering the player
//   onLost(id, fn)         fn(name) when it stops (lost the border, or died)
// The first scan on a save only records the state: no hooks fire for factions that already border the player.
// Rebels (slave) and arrivers still waiting are never neighbours.
//
// State (saved): ::persistent.neighbours = { init, now = { name = true }, ever = { name = true } }

let U = require("ss63.util")

let DEFAULTS = { init = false, now = {}, ever = {} }
let gained = []   // [id, fn]
let lost = []

function say(msg) {
    error($"ss63.neighbours: {msg}\n")
}

function S() {
    return U.saved("neighbours", DEFAULTS)
}

function fire(list, name) {
    foreach (h in list) {
        try {
            h[1](name)
        }
        catch (e) {
            say($"hook {h[0]} failed for {name}: {e}")
        }
    }
}

function scan() {
    let pl = ::game.localFaction()
    if (pl == null)
        return
    let st = S()
    let cur = {}
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        if (f == null || f.name == pl.name || f.name == "slave" || !U.arrived(f))
            continue
        if (pl.isNeighbourFaction(f))
            cur[f.name] <- true
    }
    let first = !st.init
    let was = st.now
    st.now = cur
    st.init = true
    foreach (n, _ in cur)
        st.ever[n] <- true
    if (first) {
        say($"baseline: {cur.len()} neighbours")
        return
    }
    foreach (n, _ in cur)
        if (!(n in was)) {
            say($"new neighbour {n}")
            fire(gained, n)
        }
    foreach (n, _ in was)
        if (!(n in cur)) {
            say($"no longer a neighbour: {n}")
            fire(lost, n)
        }
}

function safeScan(why) {
    try {
        scan()
    }
    catch (e) {
        say($"scan ({why}) failed: {e}")
    }
}

function isNeighbour(name) {
    return name in S().now
}

function wasNeighbour(name) {
    return name in S().ever
}

function current() {
    return S().now
}

function ever() {
    return S().ever
}

function onGained(id, fn) {
    gained.append([id, fn])
}

function onLost(id, fn) {
    lost.append([id, fn])
}

U.onMapReady("neighbours", @() safeScan("map ready"))

function isLocal(e) {
    let f = e?.faction
    let pl = ::game.localFaction()
    return f != null && pl != null && f.name == pl.name
}

::events.on("FactionTurnStart", function(e) {
    if (isLocal(e))
        safeScan("turn start")
})

::events.on("FactionTurnEnd", function(e) {
    if (isLocal(e))
        safeScan("turn end")
})

return { scan, isNeighbour, wasNeighbour, current, ever, onGained, onLost }
