// DEV E2E (2026-12-14, plan 2026-12-14-foreign-legion-agreements Task 7): the whole loop over real end turns on
// saves/claude_agreements_test.sav (a copy of a Quicksave). Copy to script/ss63/dev_hooks.nut to run, delete after.
// Krakow's region kept whole -> the natural offer on a turn divisible by 10 -> accept -> 5 turns -> sign Lithuania -> the
// castle rises within 6 turns -> taken by script -> one turn later its recruitment lists Lithuanians.
let U = require("ss63.util")
let L = require("ss63.legion_agreements")
let C = require("ss63.castles")
let R = require("ss63.research")
let S = require("ss63.schools")

const REG = "Krakow"
const ID = "legion_agreement"
let P = { step = "start", ticks = 0, turn = -1, signed = -1, before = {}, log = {} }

let say = @(m) error($"AGR: {m}\n")
let check = @(n, ok, d = "") say($"{ok ? "PASS" : "FAIL"} {n} {d}")
let cw = @() U.factionNamed("commonwealth")
let town = @(p) ::stratMap.findRegion(p).settlement

function keepWhole() {    // the AI's conquests undone, so only our own code is under test
    foreach (p in U.realms().byId[REG].provinces) {
        if (town(p).owner?.name != "commonwealth")
            town(p).changeOwner(cw(), true)
        ::persistent.schools.prov[p] <- { s = "polonus", done = true }
    }
    ::persistent.schools.assigned[REG] <- { s = "polonus", turn = 0 }
    let hq = C.headquartersOf(REG)
    foreach (c in C.castlesIn(REG))
        if (c.prov != hq.prov && c.s.owner?.name != "commonwealth")
            c.s.changeOwner(cw(), true)
    S.applyHidden()
}

function recruits(s) {
    let out = []
    for (local i = 0; i < 120; ++i) {
        let o = s?.recruitmentOption(i)
        if (o == null)
            break
        out.append(o?.unitType?.name ?? "?")
    }
    return out
}

let lith = @(s) recruits(s).filter(@(n) n.indexof("Lithuanian") != null)

function endTurn() {
    let SC = require("ss63.school_choice")
    for (local i = 0; i < 8; ++i) {
        let rid = SC.current.get()
        if (rid == null)
            break
        S.choose(rid, "polonus", true)
        SC.current.set(null)
    }
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
    try { require("ss63.research_window").closeWindow() } catch (_e) {}
    try { ::ui.events.clear() } catch (_e) {}
    return ::ui.endTurn()
}

function state(tag) {
    let r = ::stratMap.findRegion("Krakow_Province")
    let s = C.castleOf("Krakow_Province")
    let own = U.realms().byId[REG].provinces.map(@(p) town(p).owner?.name)
    say($"{tag} towns {" ".join(own)} castle {s?.owner?.name} full {r.hasHiddenResource("region_full")} tag {r.hasHiddenResource("prot_lithuania")} opts {recruits(s).len()} lith [{", ".join(lith(s))}]")
}
// strong garrisons, so nothing of the region is lost and only our own code is under test
function guard() {
    let f = cw()
    let hold = U.realms().byId[REG].provinces.map(town)
    let cs = C.castleOf("Krakow_Province")
    if (cs != null)
        hold.append(cs)
    foreach (s in hold) {
        let g = s.army ?? s.createGarrisonArmy()
        for (local i = g.unitCount; i < 20; ++i)
            g.createUnit("doomforge_overseers", 9, 0, 0, -1)
        say($"guard {s.name} {g.unitCount}")
    }
}
::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == "commonwealth")
        state("TURNSTART")
})
::events.on("SettlementTurnStart", function(e) {
    if (e?.settlement?.name == "Krakow_Castle")
        state("SETTLEMENTSTART")
})
::events.on("GeneralCaptureSettlement", function(e) {
    say($"captured {e?.settlement?.name} by {e?.faction?.name}")
})
local n = 0
function turnWork(now) {
    state($"T{now} before")
    if (n == 0) {
        keepWhole()
        C.S().due["Krakow_Province"].turn = now
        C.tick()
        C.headquartersOf(REG).s.changeOwner(cw(), true)
        S.applyHidden()
        guard()
    }
    state($"T{now} after")
    return ++n < 3
}

::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (P.step == "done" || c == null || !U.mapUp())
        return
    ++P.ticks
    if (c.currentFaction?.id != ::game.localFaction()?.id || P.ticks < 250)
        return
    if (c.turnNumber == P.turn) {
        if (P.ticks % 400 == 0 && ::ui.canEndTurn())
            endTurn()
        return
    }
    if (!::ui.canEndTurn())
        return
    P.turn = c.turnNumber
    P.ticks = 100
    try {
        if (turnWork(P.turn)) {
            say($"turn {P.turn} step {P.step} endTurn -> {endTurn()}")
            return
        }
    }
    catch (e) { say($"FAIL threw {e} at {P.step}") }
    P.step = "done"
    say("=== DONE")
})
