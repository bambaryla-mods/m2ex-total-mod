// DEV TEST (2026-11-22) for ss63/prices.nut (Task 1 of 2026-11-22-sejm-prices-generals-watchtowers-plan.md).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// Marks the capital's province Polonus (established), then checks the price rules. Logs PRICETEST: PASS/FAIL and === DONE.
function say(msg) {
    error($"PRICETEST: {msg}\n")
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

function ctr(name) {
    return ::game.eventCounter(name) ?? 0
}

function run() {
    let Pr = require("ss63.prices")
    let S = require("ss63.schools")
    let f = U.factionNamed("commonwealth")
    let A = f.capital
    let sch = ::persistent.schools
    sch.prov[::stratMap.region(A.regionId).name] <- { s = "polonus", done = true }
    S.applyHidden()
    ::persistent.prices <- { list = [] }
    let now = ::game.campaign().turnNumber
    let inSchool = Pr.settlementsOf("polonus")
    check("settlements_of", inSchool.len() >= 1 && inSchool.findindex(@(s) s.name == A.name) != null, $"{inSchool.len()}")

    // charge
    check("price_charge", Pr.charge("t", "polonus", "tax", 2) && Pr.isOn("polonus", "tax") && ctr(Pr.counterName("polonus", "tax")) == 1,
        $"on={Pr.isOn("polonus", "tax")} ctr={ctr(Pr.counterName("polonus", "tax"))}")
    // extend: one entry, the later end
    Pr.charge("t", "polonus", "tax", 5)
    let taxes = Pr.active().filter(@(p) p.kind == "tax")
    check("price_extend", taxes.len() == 1 && taxes[0].until == now + 5, $"{taxes.len()} until={taxes?[0]?.until} want {now + 5}")
    // no double: income switches tax off
    Pr.charge("t2", "polonus", "income", 1)
    check("price_no_double", !Pr.isOn("polonus", "tax") && ctr(Pr.counterName("polonus", "tax")) == 0 && ctr(Pr.counterName("polonus", "income")) == 1,
        $"tax on={Pr.isOn("polonus", "tax")} ctr={ctr(Pr.counterName("polonus", "tax"))}")
    Pr.lift("t2", "polonus", "income")
    check("price_no_double_lift", Pr.isOn("polonus", "tax") && ctr(Pr.counterName("polonus", "tax")) == 1 && ctr(Pr.counterName("polonus", "income")) == 0)
    Pr.lift("t", "polonus", "tax")
    check("price_lift", !Pr.isOn("polonus", "tax") && ctr(Pr.counterName("polonus", "tax")) == 0)

    // pools: emptied (never below 0) and frozen
    if (A.recruitPoolCount > 0) {
        let e = A.recruitPool(0)
        A.setRecruitPool(e.unitTypeIndex, 0.5)
    }
    Pr.charge("t", "polonus", "pools", 1)
    local neg = false
    for (local j = 0; j < A.recruitPoolCount; ++j)
        if ((A.recruitPool(j)?.available ?? 0) < 0)
            neg = true
    check("price_pools_floor", !neg && A.recruitPoolCount == 0 && A.recruitPoolFrozen == true, $"count={A.recruitPoolCount} frozen={A.recruitPoolFrozen}")
    Pr.lift("t", "polonus", "pools")
    check("price_pools_thaw", A.recruitPoolFrozen == false)

    // two owners, same kind: frozen until the last one goes
    Pr.charge("a", "polonus", "pools", 1)
    Pr.charge("b", "polonus", "pools", 3)
    Pr.lift("a", "polonus", "pools")
    let still = A.recruitPoolFrozen
    Pr.lift("b", "polonus", "pools")
    check("price_two_owners", still == true && A.recruitPoolFrozen == false, $"after a={still} after b={A.recruitPoolFrozen}")

    // masons: queued items frozen, thawed on lift
    if (A.constructionQueueCount == 0 && (A.constructionOptions()?.count ?? 0) > 0) {
        f.money = f.money + 100000
        A.queueConstructionOption(0)
    }
    if (A.constructionQueueCount == 0)
        say("SKIP price_masons: nothing can be queued in the capital")
    else {
        Pr.charge("t", "polonus", "masons", 1)
        let fr = A.queuedConstruction(0)?.frozen
        Pr.lift("t", "polonus", "masons")
        check("price_masons", fr == true && A.queuedConstruction(0)?.frozen == false, $"charged={fr} lifted={A.queuedConstruction(0)?.frozen}")
    }

    // expiry at the turn start
    Pr.charge("t", "polonus", "order", 2)
    ::persistent.prices.list[0].until = now
    Pr.turnStart()
    check("price_expire", Pr.active().len() == 0 && ctr(Pr.counterName("polonus", "order")) == 0, $"{Pr.active().len()}")

    // refusals
    check("price_bad", Pr.charge("t", "polonus", "nope", 1) == false && Pr.charge("t", "polonus", "tax", 0) == false && Pr.active().len() == 0)
    check("price_text", Pr.text("tax", "Polonus", 4) == "Polonus provinces pay no tax for 4 year(s)", Pr.text("tax", "Polonus", 4))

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
