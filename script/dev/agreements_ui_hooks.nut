// DEV (2026-12-14): prepares Foreign Legion Agreement states for screenshots, one after another, and logs AGR: SHOT <n>.
// Run with autoload_agreements.lua; the shooter waits SHOT_TICKS between the pages.
let U = require("ss63.util")
const SHOT_TICKS = 400
local t = 0
local step = 0
let say = @(m) error($"AGR: {m}\n")
let cw = @() U.factionNamed("commonwealth")
let town = @(p) ::stratMap.findRegion(p).settlement

function whole(rid) {
    foreach (p in U.realms().byId[rid].provinces) {
        if (town(p).owner?.name != "commonwealth")
            town(p).changeOwner(cw(), true)
        ::persistent.schools.prov[p] <- { s = "polonus", done = true }
    }
    ::persistent.schools.assigned[rid] <- { s = "polonus", turn = 0 }
    foreach (c in require("ss63.castles").castlesIn(rid))
        if (c.s.owner?.name != "commonwealth")
            c.s.changeOwner(cw(), true)
    require("ss63.schools").applyHidden()
}

let STEPS = [
    function() {    // 1: the offer with the card
        ::persistent.research <- { steps = {}, offer = null, active = null, ledger = [] }
        ::persistent.legionAgreements <- { open = 0, signed = {} }
        foreach (r in ["Krakow", "Gniezno", "Vilnius2", "Argyll", "Arhus", "Prague", "Vienna"])
            whole(r)
        local extra = 0
        foreach (id, r in U.realms().byId)    // enough free regions for two pages
            if (extra < 15 && r.provinces.len() == 2 && r.provinces.filter(@(p) town(p) == null || (town(p).siegeCount ?? 0) > 0).len() == 0) {
                whole(id)
                extra++
            }
        require("ss63.research").offerNow()
    }
    function() {    // 2: the choice page, nothing picked
        ::persistent.research.offer = null
        require("ss63.legion_agreements").grant()
    }
    function() {    // 3: the choice page with both picked
        let w = require("ss63.research_window")
        w.pickForTest("dorwinion", "Krakow")
        w.pageForTest(1)
    }
    function() {    // 4: an agreement put off beside a new offer
        let w = require("ss63.research_window")
        w.laterForTest()
        require("ss63.research").offerNow()
    }
    function() {    // 5: the status page, one legion in each state, and the castle letter
        let L = require("ss63.legion_agreements")
        let C = require("ss63.castles")
        ::persistent.research.offer = null
        L.P().open = 3
        say($"sign {L.sign("lithuania", "Krakow")} {L.sign("khwarazm", "Argyll")} {L.sign("volga_bulgharia", "Arhus")}")
        foreach (p, d in C.S().due)
            if (d.region != "Krakow")
                d.turn = 0
        C.tick()
        C.headquartersOf("Arhus").s.changeOwner(cw(), true)
        C.tick()
        ::persistent.research.ledger = [{ id = "legion_agreement", step = 0, school = null, turn = 30 }, { id = "pol_rotation", step = 1, school = "polonus", turn = 40 }]
        ::persistent.research.active = { id = "legion_agreement", school = null, cost = null, startTurn = 55, endTurn = 60 }
        require("ss63.research_window").openWindow()
    }
]
::events.on("campaignTick", function(...) {
    if (::game.campaign() == null || !U.mapUp() || step > STEPS.len())
        return
    if (++t < (step == 0 ? 250 : SHOT_TICKS))
        return
    t = 0
    if (step > 0)
        say($"SHOT-END {step}")
    if (step == STEPS.len()) {
        step++
        say("=== DONE")
        return
    }
    try { STEPS[step]() } catch (e) { say($"FAIL step {step}: {e}") }
    step++
    say($"SHOT {step}")
})
