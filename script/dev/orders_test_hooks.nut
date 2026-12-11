// DEV TEST (2026-11-29, knightly orders) on saves/claude_test.sav. Copy to script/ss63/dev_hooks.nut to run; DELETE
// after testing. Logs "ss63.ordt: PASS|FAIL <case> ...", then "ss63.ordt: DONE". Runs once the map has been up ~250 ticks;
// unit creation goes through util.whenSafe, so the checks that need the new units run 150 ticks later.

let O = require("ss63.orders")
let D = require("ss63.orders_data")
let { min } = require("math")

function say(msg) {
    error($"ss63.ordt: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

let T = { step = "wait", ticks = 0, snap = {} }

function cw() {
    return ::game.localFaction()
}
function countOrd(prefix) {
    local n = 0
    let f = cw()
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        for (local k = 0; k < (a?.unitCount ?? 0); ++k)
            if ((a.unit(k)?.type?.name ?? "").indexof(prefix) == 0)
                n++
    }
    return n
}
function fieldArmy() {
    let f = cw()
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a != null && !a.isNavy && a.leader != null && a.inSettlement() == null && a.unitCount < 18)
            return a
    }
    return null
}
function garrison() {
    let f = cw()
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        let g = s?.army ?? s?.createGarrisonArmy()
        if (g != null && g.unitCount < 18 && s.level >= 1)
            return { s, g }
    }
    return null
}

function setup() {
    // 1. all 100 types known to the engine
    local missing = []
    foreach (o in D.ORDERS)
        foreach (t in o.units)
            if (::units.get(t) == null)
                missing.append(t)
    check(missing.len() == 0, "types", $"missing {missing.len()}: {", ".join(missing.slice(0, min(missing.len(), 6)))}")
    // 2. queue + choose
    O.view()                                   // creates ::persistent.orders on first use
    let p = ::persistent.orders
    let before = p.pool.templar
    T.snap.ordBefore <- countOrd("ord_templar_")
    let fa = fieldArmy()
    let cap = cw().capital
    O.queue(null, "undead", "test", fa?.tileX ?? cap.tileX, fa?.tileY ?? cap.tileY, fa)
    check(p.pending.len() >= 1, "queue", $"pending {p.pending.len()}")
    let err = O.choose(p.pending.len() - 1, "templar")
    check(err == null && p.pool.templar == before - 3, "choose", $"err {err}, pool {before} -> {p.pool.templar}")
    // 3. three refusals refill the emptiest order (the Templars now: 7 -> 9)
    let r0 = p.refusals
    for (local i = 0; i < 3; ++i) {
        O.queue(null, "forest", "test", cap.tileX, cap.tileY)
        O.refuse(p.pending.len() - 1)
    }
    let refills = ((r0 + 3) / 3) - (r0 / 3)
    check(p.refusals == r0 + 3, "refuse count", $"{r0} -> {p.refusals}, refills expected {refills}")
    check(refills == 0 || p.pool.templar == min(10, before - 3 + 2 * refills), "refuse refill", $"templar {p.pool.templar}")
    // 4. empty order cannot send
    let keepT = p.pool.teutonic
    p.pool.teutonic = 0
    O.queue(null, "hell", "test", cap.tileX, cap.tileY)
    let e2 = O.choose(p.pending.len() - 1, "teutonic")
    check(e2 != null, "empty order refused", $"{e2}")
    O.refuse(p.pending.len() - 1)
    p.pool.teutonic = keepT
    // 5. the Sejm petition: freeze
    p.pool.hospitaller = 4
    let e3 = O.petition("hospitaller")
    let s0 = cw().settlement(0)
    check(e3 == null && p.pool.hospitaller == 10 && O.view().freezing, "petition", $"err {e3}, pool {p.pool.hospitaller}")
    check(s0.recruitPoolFrozen && s0.recruitPoolCount == 0, "freeze", $"{s0.name} frozen {s0.recruitPoolFrozen} pools {s0.recruitPoolCount}")
    check(O.petition("templar") != null, "one freeze at a time")
    // 6. land presence: a Montesa, a Santiago and a Hospitaller company in a garrison; a Livonian one in a field army
    let gs = garrison()
    T.snap.town <- gs.s.name
    foreach (t in ["ord_montesa_spear", "ord_santiago_spear", "ord_hospitaller_spear"])
        T.snap[t] <- gs.g.createUnit(t, 0, 0, 0, -1)
    if (fa != null)
        T.snap.liv <- fa.createUnit("ord_livonian_spear", 0, 0, 0, -1)
    T.snap.fa <- fa
}

function checks() {
    let p = ::persistent.orders
    check(countOrd("ord_templar_") >= T.snap.ordBefore + 3, "companies created", $"{T.snap.ordBefore} -> {countOrd("ord_templar_")}")
    // thaw
    p.freezeUntil = ::game.campaign().turnNumber
    O.freezeTick()
    let s0 = cw().settlement(0)
    check(!s0.recruitPoolFrozen && p.frozen.len() == 0, "thaw", $"{s0.name} frozen {s0.recruitPoolFrozen}")
    // land
    let s = ::game.campaign().settlementByName(T.snap.town)
    let reg = ::stratMap.region(s.regionId)
    let pol = ::game.religionId("polish")
    let polBefore = s.religion(pol)
    O.landTick()
    check(s.buildingOfChain(D.MONTESA_CHAIN) != null, "montesa planted", s.name)
    check(s.religion(pol) >= polBefore, "santiago faith", $"polish {polBefore} -> {s.religion(pol)}")
    check(O.healBonus(reg.name) == D.SCAR_HEAL, "hospitaller heal", $"{O.healBonus(reg.name)}")
    // Montesa company gone -> encampment struck
    let mu = T.snap.ord_montesa_spear
    if (mu != null && mu.valid)
        mu.soldiers = 0
    T.step = "strike"
    T.ticks = 0
}

function strike() {
    O.landTick()
    let s = ::game.campaign().settlementByName(T.snap.town)
    check(s.buildingOfChain(D.MONTESA_CHAIN) == null, "montesa struck", s.name)
    // Livonian march
    let fa = T.snap.fa
    if (fa != null && fa.valid && fa.leader != null) {
        let before = fa.leader.movementPoints ?? 0
        O.livonianTick()
        let after = fa.leader.movementPoints ?? 0
        check(after > before * 1.1 || before == 0, "livonian march", $"{before} -> {after}")
    }
    else
        check(false, "livonian march", "no field army")
    // a pending reward: the window opens by itself in choice mode (screenshot)
    let cap = cw().capital
    O.queue(null, "undead", "test", cap.tileX, cap.tileY)
    say("DONE")
}

::events.on("campaignTick", function(...) {
    if (cw() == null || cw().name != "commonwealth")
        return
    ++T.ticks
    try {
        if (T.step == "wait" && T.ticks >= 250) {
            T.step = "checks"
            T.ticks = 0
            setup()
        }
        else if (T.step == "checks" && T.ticks >= 150) {
            T.step = "busy"
            checks()
        }
        else if (T.step == "strike" && T.ticks >= 160) {
            T.step = "end"
            strike()
        }
    }
    catch (e) {
        T.step = "end"
        say($"FAIL exception {e}")
        say("DONE")
    }
})
