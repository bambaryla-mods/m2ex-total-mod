// DEV PROBE (2026-11-21) for school research, Task 1: unit-type setters, income/order capability lines, pool freeze.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// Set RELOAD_CHECK = true for the second run (load claude_research_probe.sav) - it only reports.
const RELOAD_CHECK = false

function say(msg) {
    error($"RESPROBE: {msg}\n")
}

let U = require("ss63.util")
let P = { step = "start", turn = -1, tries = 0 }

function cw() {
    return U.factionNamed("commonwealth")
}

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    local ok = false
    try { ok = ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    return ok
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function unitLine(name) {
    let ut = ::units.get(name)
    if (ut == null)
        return $"{name}: NOT FOUND"
    return $"{name}: att0 {ut.attack(0)} chg0 {ut.charge(0)} def0 {ut.defence(0)} shd0 {ut.shield(0)} arm0 {ut.armour(0)} att3 {ut.attack(3)} rng0 {ut.range(0)} rng3 {ut.range(3)} ammo0 {ut.ammo(0)} morale {ut.morale} cost {ut.recruitCost} upkeep {ut.upkeep} speed {ut.moveSpeedModifier}"
}

let KEYS = ["totalIncome", "netIncome", "publicOrder", "populationGrowth"]
function statLine(tag, s) {
    if (s == null)
        return say($"{tag}: no settlement")
    let st = s.stats()
    let parts = []
    foreach (k in KEYS)
        parts.append($"{k}={st?[k]}")
    say($"{tag} {s.name}: " + " ".join(parts))
}

function dumpStats(s) {
    let st = s.stats()
    let parts = []
    foreach (k, v in st)
        parts.append($"{k}={v}")
    parts.sort()
    say($"STATS {s.name}: " + " ".join(parts))
}

function addLine(capName, value, counter) {
    let caps = ::Enum.BuildingCapability
    local n = 0
    foreach (castle in [false, true]) {
        let core = ::buildings.coreBuilding(castle)
        if (core == null)
            continue
        for (local i = 0; i < ::buildings.levelCount(core); ++i) {
            let lv = ::buildings.level(core, i)
            if (lv != null && ::buildings.addCapability(lv, 0, caps[capName], value, true, "factions { commonwealth, } and event_counter " + counter + " 1") != null)
                n++
        }
    }
    say($"line {capName} {value} gated {counter}: {n} added")
}

function setC(name, v) {
    ::game.campaign().setEventCounter(name, v)
}

function settlements() {
    let f = cw()
    let out = []
    for (local i = 0; i < f.settlementCount; ++i)
        out.append(f.settlement(i))
    return out
}

function tick(...) {
    if (P.step == "done" || !myTurnReady())
        return
    let c = ::game.campaign()
    try {
        if (RELOAD_CHECK) {
            say("=== RELOAD CHECK")
            say(unitLine("Piechota"))
            say(unitLine("Polonus Serpentine"))
            let ss = settlements()
            foreach (s in ss)
                say($"pool {s.name}: count {s.recruitPoolCount} frozen {s.recruitPoolFrozen}")
            say($"counters e_tax {c.eventCounter("ss63_probe_tax")} o {c.eventCounter("ss63_probe_o")}")
            P.step = "done"
            return
        }
        if (P.step == "start") {
            say($"=== start turn {c.turnNumber}")
            say(unitLine("Piechota"))
            let ut = ::units.get("Piechota")
            let a = ut.attack(0)
            say($"setAttack(0, {a + 1}) -> {ut.setAttack(0, a + 1)}; read back {ut.attack(0)}")
            say($"setCharge -> {ut.setCharge(0, ut.charge(0) + 2)}; setDefence -> {ut.setDefence(0, ut.defence(0) + 1)}; setShield -> {ut.setShield(0, ut.shield(0) + 1)}")
            ut.morale = ut.morale + 1
            ut.moveSpeedModifier = ut.moveSpeedModifier * 1.03
            ut.recruitCost = (ut.recruitCost * 0.95 + 0.5).tointeger()
            say("after: " + unitLine("Piechota"))
            let sp = ::units.get("Polonus Serpentine")
            if (sp != null) {
                say(unitLine("Polonus Serpentine"))
                say($"serp setAttack(3) -> {sp.setAttack(3, sp.attack(3) + 1)} setRange(3) -> {sp.setRange(3, sp.range(3) + 15)}")
                say("after: " + unitLine("Polonus Serpentine"))
            }
            let ss = settlements()
            say($"commonwealth settlements: {ss.len()}")
            let A = cw().capital
            let B = ss.len() > 1 ? ss[1] : A
            dumpStats(A)
            statLine("BEFORE A", A)
            statLine("BEFORE B", B)
            addLine("taxableIncomeBonus", -100, "ss63_probe_tax")
            addLine("tradingIncomeBonus", -100, "ss63_probe_trade")
            addLine("farmIncomeBonus", -100, "ss63_probe_farm")
            addLine("mineIncomeBonus", -100, "ss63_probe_mine")
            addLine("happinessBonus", -6, "ss63_probe_o")
            addLine("populationUnrestBonus", 6, "ss63_probe_u")
            statLine("lines added, counters 0, A", A)
            foreach (k in ["tax", "trade", "farm", "mine"]) {
                setC($"ss63_probe_{k}", 1)
                statLine($"counter {k}=1 A", A)
            }
            dumpStats(A)
            setC("ss63_probe_o", 1)
            statLine("order counter=1 B", B)
            let C3 = ss.len() > 2 ? ss[2] : B
            say($"pool {C3.name} before: count {C3.recruitPoolCount} frozen {C3.recruitPoolFrozen}")
            C3.recruitPoolCount = 0
            C3.recruitPoolFrozen = true
            say($"pool {C3.name} after: count {C3.recruitPoolCount} frozen {C3.recruitPoolFrozen}")
            P.A <- A.name
            P.B <- B.name
            P.C <- C3.name
            say($"save -> {::game.save("claude_research_probe")}")
            P.turn = c.turnNumber
            P.step = "ended"
            endTurn()
            return
        }
        if (P.step == "ended") {
            if (c.turnNumber <= P.turn) {
                if (++P.tries % 100 == 0)
                    endTurn()
                return
            }
            say($"=== next turn {c.turnNumber}")
            foreach (s in settlements()) {
                if (s.name == P.A)
                    statLine("AFTER TURN A", s)
                if (s.name == P.B)
                    statLine("AFTER TURN B (order -6 + unrest 0)", s)
                if (s.name == P.C)
                    say($"pool {s.name} after turn: count {s.recruitPoolCount} frozen {s.recruitPoolFrozen}")
            }
            setC("ss63_probe_o", 0)
            setC("ss63_probe_u", 1)
            say(unitLine("Piechota"))
            P.turn = c.turnNumber
            P.step = "unrest"
            endTurn()
            return
        }
        if (P.step == "unrest") {
            if (c.turnNumber <= P.turn) {
                if (++P.tries % 100 == 0)
                    endTurn()
                return
            }
            foreach (s in settlements())
                if (s.name == P.B)
                    statLine("AFTER TURN B (unrest +6 only)", s)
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
