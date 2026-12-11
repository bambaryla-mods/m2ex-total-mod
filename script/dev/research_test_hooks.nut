// DEV TEST (2026-11-21) for school research (research.nut), Task 3. To run: copy to script/ss63/dev_hooks.nut, launch
// with autoload_test.lua (claude_test.sav), delete the copy. Marks the capital's province Polonus and the second town's
// Burgher (established), then checks the rules. Logs RESTEST: PASS/FAIL lines and === DONE.
function say(msg) {
    error($"RESTEST: {msg}\n")
}

let U = require("ss63.util")
local done = false
local fails = 0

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

function regName(s) {
    return ::stratMap.region(s.regionId).name
}

function run() {
    let R = require("ss63.research")
    let S = require("ss63.schools")
    let G = require("ss63.research_groups")
    let f = U.factionNamed("commonwealth")
    let A = f.capital
    local B = null
    for (local i = 0; i < f.settlementCount; ++i)
        if (f.settlement(i).name != A.name)
            B = f.settlement(i)
    let sch = ::persistent.schools
    let savedProv = clone sch.prov
    ::persistent.research <- { steps = {}, offer = null, active = null, ledger = [] }

    // offer_none: no established school
    sch.prov = {}
    S.applyHidden()
    R.offerNow()
    check("offer_none", R.view().offer == null, $"{R.view().offer}")

    // establish: capital province Polonus, the other town Burgher
    sch.prov = clone savedProv
    sch.prov[regName(A)] <- { s = "polonus", done = true }
    sch.prov[regName(B)] <- { s = "burgher", done = true }
    S.applyHidden()
    say($"established: {R.established()} share polonus {R.shareOf("polonus")} burgher {R.shareOf("burgher")}")

    // offer_cards
    R.offerNow()
    let o1 = R.view().offer
    let ids1 = o1 == null ? [] : o1.cards.map(@(c) c.id)
    R.offerNow()
    let ids2 = R.view().offer.cards.map(@(c) c.id)
    let schools1 = o1 == null ? [] : o1.cards.map(@(c) c.school)
    check("offer_cards", ids1.len() == 2 && schools1.indexof("polonus") != null && schools1.indexof("burgher") != null, $"{schools1}")
    check("offer_seeded", ", ".join(ids1) == ", ".join(ids2), $"{ids1} vs {ids2}")
    check("card_fields", o1 != null && o1.cards[0].costText.len() > 0 && o1.cards[0].touches.len() > 0)

    // accept an E proposal; second accept refused
    let now = ::game.campaign().turnNumber
    ::persistent.research.offer = { turn = now, cards = [{ school = "polonus", id = "pol_granary" }, { school = "burgher", id = "bur_drill" }] }
    check("accept_E", R.accept("pol_granary"))
    ::persistent.research.offer = { turn = now, cards = [{ school = "burgher", id = "bur_drill" }] }
    check("accept_refused_when_active", !R.accept("bur_drill"))
    let a = ::persistent.research.active
    let want = (5.0 * (1.0 - R.shareOf("polonus")) + 0.5).tointeger()
    check("duration", a != null && a.endTurn - a.startTurn == want, $"{a?.endTurn} - {a?.startTurn} vs {want}")
    check("cost_E_counter_on", (::game.eventCounter("ss63_price_polonus_income") ?? 0) == 1)
    R.complete()
    check("cost_E_counter_off", (::game.eventCounter("ss63_price_polonus_income") ?? 0) == 0)
    check("step_counter", (::game.eventCounter("ss63_res_pol_granary_1") ?? 0) == 1 && ::persistent.research.steps?.pol_granary == 1)
    check("ledger", ::persistent.research.ledger.len() == 1)

    // A cost: pools emptied + frozen, lifted on completion; basic morale +1
    let basic = G.basic[0]
    let mBase = ::units.get(basic).morale
    ::persistent.research.offer = { turn = now, cards = [{ school = "burgher", id = "bur_drill" }] }
    check("accept_A", R.accept("bur_drill"))
    let bs = R.schoolSettlements("burgher")
    check("cost_A_settlements", bs.len() == 1 && bs[0].name == B.name, $"{bs.map(@(s) s.name)}")
    check("cost_A", bs.len() > 0 && bs[0].recruitPoolCount == 0 && bs[0].recruitPoolFrozen == true)
    R.complete()
    check("cost_A_lifted", bs.len() > 0 && bs[0].recruitPoolFrozen == false)
    check("unit_morale", ::units.get(basic).morale == mBase + 1, $"{basic}: {::units.get(basic).morale} vs {mBase}+1")

    // idempotent apply + restore
    let sw = G.swordInf[0]
    let attBase = ::units.get(sw).attack(0)
    ::persistent.research.steps.pol_szabla <- 2
    R.applyUnits()
    R.applyUnits()
    check("unit_apply_idempotent", ::units.get(sw).attack(0) == attBase + 2, $"{sw}: {::units.get(sw).attack(0)} vs {attBase}+2")
    R.restoreUnits()
    check("unit_restore", ::units.get(sw).attack(0) == attBase && ::units.get(basic).morale == mBase)
    // a step removed (another save) goes back to base on the next apply
    R.applyUnits()
    ::persistent.research.steps.pol_szabla <- 0
    R.applyUnits()
    check("unit_step_removed", ::units.get(sw).attack(0) == attBase)
    // percentage stats: recruit cost -5% per step
    let cBase = ::units.get(basic).recruitCost
    ::persistent.research.steps.bur_muster <- 2
    R.applyUnits()
    let cWant = (cBase * 0.9 + 0.5).tointeger()
    check("unit_pct", ::units.get(basic).recruitCost == cWant, $"{::units.get(basic).recruitCost} vs {cWant}")
    ::persistent.research.steps.bur_muster <- 0
    R.applyUnits()

    // artillery range uses the gun slot
    let art = G.artillery[0]
    let slot = G.slot[art]
    let rBase = ::units.get(art).range(slot)
    ::persistent.research.steps.bri_gunners <- 1
    R.applyUnits()
    check("artillery_slot", ::units.get(art).range(slot) == rBase + 15, $"{art} slot {slot}: {::units.get(art).range(slot)} vs {rBase}+15")
    ::persistent.research.steps.bri_gunners <- 0
    R.applyUnits()

    // capped proposals leave the pool
    foreach (p in require("ss63.research_data").proposals)
        if (p.school == "polonus" && p.id != "pol_wings")
            ::persistent.research.steps[p.id] <- p.cap
    ::persistent.research.offer = null
    R.offerNow()
    local polCard = null
    foreach (c in (::persistent.research.offer?.cards ?? []))
        if (c.school == "polonus")
            polCard = c.id
    check("capped_leaves_pool", R.poolOf("polonus").len() == 1 && polCard == "pol_wings", $"{polCard}")
    check("decline", R.decline() && ::persistent.research.offer == null)
    check("upcoming", R.upcoming().len() >= 1)

    say($"=== DONE fails={fails}")
}

::events.on("campaignTick", function(...) {
    if (done || !myTurnReady())
        return
    done = true
    try {
        run()
    }
    catch (e) {
        say($"ERROR {e}")
        say($"=== DONE fails=error")
    }
})
