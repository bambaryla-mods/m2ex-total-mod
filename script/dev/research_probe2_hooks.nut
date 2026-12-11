// DEV PROBE 2 (2026-11-21) for school research: reload check + order/scale components. Run with autoload_research_probe.lua.
function say(msg) {
    error($"RESPROBE2: {msg}\n")
}

let U = require("ss63.util")
let P = { step = "start", turn = -1, tries = 0 }

function cw() {
    return U.factionNamed("commonwealth")
}

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

let KEYS = ["publicOrder", "orderEntertainmentBuildings", "orderUnrest", "orderLaw", "orderEntertainment", "orderTaxBonus", "orderTaxPenalty",
    "netIncome", "farmsIncome", "taxesIncome", "tradeIncome", "populationGrowth", "popGrowthBuildings", "popGrowthBaseFarm", "popGrowthFarms"]
function dump(tag) {
    let f = cw()
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let st = s.stats()
        let parts = []
        foreach (k in KEYS)
            parts.append($"{k}={st?[k]}")
        say($"{tag} {s.name}: " + " ".join(parts))
    }
}

function addLine(capName, value, counter) {
    let caps = ::Enum.BuildingCapability
    local n = 0
    foreach (castle in [false, true]) {
        let core = ::buildings.coreBuilding(castle)
        for (local i = 0; i < ::buildings.levelCount(core); ++i) {
            let lv = ::buildings.level(core, i)
            if (lv != null && ::buildings.addCapability(lv, 0, caps[capName], value, true, "factions { commonwealth, } and event_counter " + counter + " 1") != null)
                n++
        }
    }
    say($"line {capName} {value} gated {counter}: {n}")
}

function waitNext(c) {
    if (c.turnNumber <= P.turn) {
        if (++P.tries % 100 == 0)
            endTurn()
        return true
    }
    return false
}

function tick(...) {
    if (P.step == "done" || !myTurnReady())
        return
    let c = ::game.campaign()
    try {
        if (P.step == "start") {
            let ut = ::units.get("Piechota")
            say($"=== RELOAD turn {c.turnNumber}: Piechota att0 {ut.attack(0)} chg0 {ut.charge(0)} morale {ut.morale} cost {ut.recruitCost} (base 10/1/9/200)")
            let f = cw()
            for (local i = 0; i < f.settlementCount; ++i) {
                let s = f.settlement(i)
                say($"pool {s.name}: count {s.recruitPoolCount} frozen {s.recruitPoolFrozen}")
            }
            say($"saved counters: tax {::game.eventCounter("ss63_probe_tax")} o {::game.eventCounter("ss63_probe_o")} u {::game.eventCounter("ss63_probe_u")}")
            foreach (k in ["tax", "trade", "farm", "mine", "o", "u"])
                c.setEventCounter($"ss63_probe_{k}", 0)
            dump("T0")
            addLine("happinessBonus", -6, "ss63_p2_o")
            addLine("populationUnrestBonus", 6, "ss63_p2_u")
            addLine("farmIncomeBonus", 50, "ss63_p2_farm")
            addLine("populationGrowthBonus", 2, "ss63_p2_grow")
            addLine("lawBonus", 1, "ss63_p2_law")
            c.setEventCounter("ss63_p2_o", 1)
            c.setEventCounter("ss63_p2_farm", 1)
            c.setEventCounter("ss63_p2_grow", 1)
            c.setEventCounter("ss63_p2_law", 1)
            dump("T0 counters set (o, farm+50, grow+2, law+1)")
            P.turn = c.turnNumber
            P.step = "t1"
            endTurn()
            return
        }
        if (P.step == "t1") {
            if (waitNext(c))
                return
            dump("T1 (o, farm, grow, law on)")
            c.setEventCounter("ss63_p2_o", 0)
            c.setEventCounter("ss63_p2_farm", 0)
            c.setEventCounter("ss63_p2_grow", 0)
            c.setEventCounter("ss63_p2_law", 0)
            c.setEventCounter("ss63_p2_u", 1)
            P.turn = c.turnNumber
            P.step = "t2"
            endTurn()
            return
        }
        if (P.step == "t2") {
            if (waitNext(c))
                return
            dump("T2 (unrest only)")
            c.setEventCounter("ss63_p2_u", 0)
            P.turn = c.turnNumber
            P.step = "t3"
            endTurn()
            return
        }
        if (P.step == "t3") {
            if (waitNext(c))
                return
            dump("T3 (all off)")
            say("=== DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"ERROR at {P.step}: {e}")
        P.step = "done"
    }
}

::events.on("campaignTick", tick)
