// DEV TEST (2026-11-22) for the final-review fixes of the Sejm prices change.
//   masons_mid_turn   an item queued AFTER Idle masons is charged must not progress over the end of turn (finding 1)
//   thaw_lost         a frozen settlement no longer held by the Commonwealth is thawed by sync (finding 2)
// Copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy. Logs FIXTEST: lines.
function say(msg) {
    error($"FIXTEST: {msg}\n")
}

let U = require("ss63.util")
local fails = 0
let T = { step = "start", turn = -1, town = null, before = null, idx = -1 }

function check(name, ok, detail = "") {
    if (ok)
        say($"PASS {name}")
    else {
        fails++
        say($"FAIL {name} {detail}")
    }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function progress(t) {
    return t == null ? null : $"{t?.percentBuilt}/{t?.turnsPassed}/{t?.turnsRemaining}"
}

function sync() {
    let Pr = require("ss63.prices")
    let f = U.factionNamed("commonwealth")
    let A = f.capital
    ::persistent.schools.prov[::stratMap.region(A.regionId).name] <- { s = "polonus", done = true }
    require("ss63.schools").applyHidden()

    // finding 2: a frozen settlement the Commonwealth does not hold is thawed
    local other = null
    for (local i = 0; i < ::stratMap.regionCount() && other == null; ++i) {
        let r = ::stratMap.region(i)
        let s = r?.settlement
        if (s != null && r.faction?.name != "commonwealth" && r.faction?.name != "slave")
            other = s
    }
    other.recruitPoolFrozen = true
    ::persistent.prices <- { list = [], frozen = { [other.name] = true }, masons = {} }
    Pr.sync()
    check("thaw_lost", other.recruitPoolFrozen == false && !(other.name in ::persistent.prices.frozen), $"{other.name} frozen={other.recruitPoolFrozen}")

    // finding 1: Idle masons charged, then a building queued, then the turn ends
    ::persistent.prices <- { list = [], frozen = {}, masons = {} }
    f.money = f.money + 200000
    while (A.constructionQueueCount > 0)
        A.removeQueuedConstruction(0)
    Pr.charge("t", "polonus", "masons", 3)
    if ((A.constructionOptions()?.count ?? 0) == 0 || !A.queueConstructionOption(0)) {
        say("SKIP masons_mid_turn: nothing can be queued")
        return false
    }
    T.town = A.name
    T.before = progress(A.queuedConstruction(0))
    say($"queued after the charge: {A.queuedConstruction(0)?.frozen} progress {T.before}")
    return true
}

foreach (ev in ["FactionTurnEnd", "FactionTurnStart", "PreFactionTurnStart"]) {
    let name = ev
    try {
        ::events.on(name, function(e) {
            if (T.step != "ended" || e?.faction?.name != "commonwealth")
                return
            let A = U.factionNamed("commonwealth").capital
            say($"{name}: frozen {A.queuedConstruction(0)?.frozen} pct {A.queuedConstruction(0)?.percentBuilt} passed {A.queuedConstruction(0)?.turnsPassed}")
        })
    }
    catch (e) {
        say($"no event {name}: {e}")
    }
}

::events.on("campaignTick", function(...) {
    if (T.step == "done" || !myTurnReady())
        return
    try {
        let c = ::game.campaign()
        if (T.step == "start") {
            T.turn = c.turnNumber
            if (!sync()) {
                T.step = "done"
                say($"=== DONE fails={fails}")
                return
            }
            T.step = "ended"
            try { ::ui.events.clear() } catch (_e) {}
            ::ui.endTurn()
            return
        }
        if (T.step == "ended" && c.turnNumber > T.turn) {
            T.step = "done"
            let A = U.factionNamed("commonwealth").capital
            let after = progress(A.queuedConstruction(0))
            check("masons_mid_turn", A.constructionQueueCount > 0 && after == T.before, $"before {T.before} after {after} queue {A.constructionQueueCount}")
            say($"=== DONE fails={fails}")
        }
    }
    catch (e) {
        T.step = "done"
        say($"ERROR {e}")
        say($"=== DONE fails=error")
    }
})
