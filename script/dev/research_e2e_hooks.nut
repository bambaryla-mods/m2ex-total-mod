// DEV TEST (2026-11-21) for school research, Task 5: accept an E proposal and end turns until it completes, logging the
// paying town's income during and after. Copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete after.
function say(msg) {
    error($"RESE2E: {msg}\n")
}
let U = require("ss63.util")
let P = { step = "setup", turn = -1, tries = 0, town = null }

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function report(tag) {
    let f = U.factionNamed("commonwealth")
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let st = s.stats()
        say($"{tag} {s.name}{s.name == P.town ? " (pays)" : ""}: netIncome {st.netIncome} farms {st.farmsIncome} taxes {st.taxesIncome} order {st.publicOrder} unrest {st.orderUnrest}")
    }
    say($"{tag} active {::persistent.research.active?.id} steps {::persistent.research.steps?.pol_rotation} ledger {::persistent.research.ledger.len()}")
}

::events.on("campaignTick", function(...) {
    if (P.step == "done" || !myTurnReady())
        return
    let c = ::game.campaign()
    if (P.turn >= 0 && c.turnNumber <= P.turn) {
        if (++P.tries % 100 == 0)
            endTurn()
        return
    }
    P.tries = 0
    try {
        let R = require("ss63.research")
        if (P.step == "setup") {
            let f = U.factionNamed("commonwealth")
            let sch = ::persistent.schools
            for (local i = 0; i < f.settlementCount; ++i) {
                let s = f.settlement(i)
                sch.prov[::stratMap.region(s.regionId).name] <- { s = i == 0 ? "polonus" : "burgher", done = true }
            }
            require("ss63.schools").applyHidden()
            ::persistent.research <- { steps = {}, offer = { turn = c.turnNumber, cards = [{ school = "polonus", id = "pol_rotation" }] }, active = null, ledger = [] }
            P.town = R.schoolSettlements("polonus")[0].name
            report("BEFORE")
            say($"accept -> {R.accept("pol_rotation")}, ends turn {::persistent.research.active?.endTurn}")
            P.step = "running"
        }
        else {
            report($"TURN {c.turnNumber}")
            if (::persistent.research.active == null) {
                P.step = P.step == "running" ? "after" : "done"
                if (P.step == "done") {
                    say("=== DONE")
                    return
                }
            }
        }
        P.turn = c.turnNumber
        endTurn()
    }
    catch (e) {
        say($"ERROR {e}")
        P.step = "done"
        say("=== DONE")
    }
})
