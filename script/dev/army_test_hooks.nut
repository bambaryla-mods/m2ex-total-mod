// PARKED test (2026-11-19) for the army features. To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// DEV TEST (2026-11-19) for the army features (honours, volunteers, ledger, UI). DELETE after testing.
function say(msg) {
    error($"ARMYTEST: {msg}\n")
}

let U = require("ss63.util")
local tick = 0
local step = 0
local wait = 0
let T = {}

function cw() {
    return U.factionNamed("commonwealth")
}

function townArmy(f) {
    // a Commonwealth army standing in its capital (garrison or a general's stack)
    let cap = f.capital
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army != null && army.tileX == cap.tileX && army.tileY == cap.tileY && army.unitCount < 18)
            return army
    }
    return cap.army
}

function regularUnit(f) {
    let V = require("ss63.volunteers")
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        for (local i = 0; i < (army?.unitCount ?? 0); ++i) {
            let u = army.unit(i)
            if (u != null && u.general == null && !V.isVolunteer(u) && (u.name ?? "") != "" && u.soldiers > 10)
                return u
        }
    }
    return null
}

function generalUnit(f) {
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        for (local i = 0; i < (army?.unitCount ?? 0); ++i) {
            let u = army.unit(i)
            if (u != null && u.general != null)
                return u
        }
    }
    return null
}

function stepOne() {
    let f = cw()
    let V = require("ss63.volunteers")
    let L = require("ss63.battle_ledger")
    let H = require("ss63.honours")
    say($"start: turn {::game.campaign().turnNumber}, cw money {f.money}, schools done {V.started()}, volunteer types {require("ss63.volunteer_data").types.len()}")
    let army = townArmy(f)
    say($"capital {f.capital.name} ({require("ss63.city_names").baseOf(f.capital)}) army units {army?.unitCount}")
    T.units <- []
    foreach (t in ["bord spe", "carlsson cav", "LuchnikiC"]) {
        let u = army.createUnit(t, 0, 0, 0, -1)
        say($"created {t}: {u != null}")
        if (u != null)
            T.units.append(u)
    }
    require("ss63.unit_names").sweep()
    foreach (u in T.units)
        say($"named: '{u.name}' type {u.type.name} kind volunteer={V.isVolunteer(u)} key={L.unitKey(u)}")
    V.sweep()
    foreach (u in T.units)
        say($"status {L.unitKey(u)}: {V.status(L.unitKey(u))?.state} home={V.status(L.unitKey(u))?.home} ends={V.status(L.unitKey(u))?.ends}")
    // P11: add_population from script
    let s = f.capital
    let before = s.population
    let reply = ::game.runConsoleCommand("add_population", $"{s.name} 500")
    say($"P11 add_population {s.name} 500: reply '{reply}', population {before} -> {s.population}")
    // force the terms to start and run out
    ::persistent.volunteers.started = true
    foreach (u in T.units)
        ::persistent.volunteers.c[L.unitKey(u)].ends = ::game.campaign().turnNumber
    V.turnStart()
    foreach (u in T.units)
        say($"after turnStart {L.unitKey(u)}: {V.status(L.unitKey(u))?.state} deadline={V.status(L.unitKey(u))?.deadline}")
    // pay / force / let go
    f.money = f.money + 5000
    let k0 = L.unitKey(T.units[0])
    let k1 = L.unitKey(T.units[1])
    let k2 = L.unitKey(T.units[2])
    let m0 = f.money
    say($"pay {k0}: err={V.pay(k0)} cost={V.costOf(T.units[0])} money {m0} -> {f.money} state={V.status(k0)?.state} ends={V.status(k0)?.ends}")
    let men1 = T.units[1].soldiers
    say($"force {k1}: err={V.force(k1)} men {men1} -> {T.units[1].soldiers} state={V.status(k1)?.state}")
    T.homePop <- s.population
    T.goMen <- T.units[2].soldiers
    say($"letGo {k2}: err={V.letGo(k2)} men {T.goMen} (population now {T.homePop})")
    // honours: a regular unit and a general's company
    let ru = regularUnit(f)
    if (ru != null) {
        let key = L.unitKey(ru)
        let xp = ru.experience
        H.award(ru, key, { turn = ::game.campaign().turnNumber, year = ::game.campaign().year, place = s.name, shown = "Toruń",
            suffix = " spod Torunia", enemy = "forest", odds = 1.8, cost = 0.31, heroic = false })
        say($"honour regular {key}: name '{ru.name}' xp {xp} -> {ru.experience}, count {H.count(key)}")
        T.ru <- ru
        T.ruKey <- key
    }
    let gu = generalUnit(f)
    if (gu != null) {
        let key = L.unitKey(gu)
        H.award(gu, key, { turn = ::game.campaign().turnNumber, year = ::game.campaign().year, place = s.name, shown = "Gniezno",
            suffix = " (Gniezno)", enemy = "forest", odds = 2.2, cost = 0.45, heroic = true })
        say($"honour company {key}: name '{gu.name}' count {H.count(key)}")
    }
    // the rules on sample numbers
    foreach (c in [{ result = 2, odds = 1.58, cost = 0.1, success = 1 }, { result = 2, odds = 0.7, cost = 0.3, success = 1 },
                   { result = 2, odds = 1.0, cost = 0.2, success = 2 }, { result = 2, odds = 0.45, cost = 0.5, success = 0 },
                   { result = 2, odds = 2.22, cost = 0.45, success = 1 }])
        say($"hardness odds {c.odds} cost {c.cost}: {H.hardness(c, 2) == null ? "not hard" : H.hardness(c, 2).heroic ? "heroic" : "hard"}")
    let rows = [{ key = "a", start = 100, end = 60, killed = 80, lost = 40, routed = false, xpGained = 1, isBg = false, source = "stats" },
                { key = "b", start = 100, end = 90, killed = 10, lost = 10, routed = false, xpGained = 0, isBg = false, source = "stats" },
                { key = "c", start = 100, end = 50, killed = 70, lost = 50, routed = true, xpGained = 2, isBg = false, source = "stats" }]
    say($"pick: {", ".join(H.pick(rows, 2).map(@(r) r.key))} (expect a)")
}

function stepTwo() {
    let f = cw()
    let V = require("ss63.volunteers")
    let s = f.capital
    say($"let go done: unit valid={T.units[2].valid}, population {T.homePop} -> {s.population} (+{T.goMen} expected)")
    // floor: drop the honoured unit's xp, run the turn-start pass
    if ("ru" in T) {
        T.ru.experience = 0
        require("ss63.honours").turnStart()
        say($"floor: xp after turnStart {T.ru.experience} (expect 1), name '{T.ru.name}'")
    }
    // disband (no special logic): kill one volunteer the plain way, sweep twice
    let k0 = require("ss63.battle_ledger").unitKey(T.units[0])
    T.units[0].kill()
    V.sweep()
    V.sweep()
    say($"after disband+2 sweeps: record {k0} = {V.status(k0) == null ? "gone" : "still there"}")
    require("ss63.army_panel").openPanel("honours")
}

function stepThree() {
    require("ss63.army_panel").closePanel()
    let L = require("ss63.battle_ledger")
    let k1 = L.unitKey(T.units[1])
    ::persistent.volunteers.c[k1].state = "asking"
    ::persistent.volunteers.c[k1].deadline = ::game.campaign().turnNumber + 1
    say($"info scroll on the asking company: {T.units[1].showInfoScroll()}")
}

function stepFour() {
    T.units[1].showInfoScroll()
    if ("ru" in T)
        say($"info scroll on the honoured unit: {T.ru.showInfoScroll()}")
}

function stepFive() {
    if ("ru" in T)
        T.ru.showInfoScroll()
    require("ss63.army_panel").openPanel("volunteers")
}

::events.on("campaignTick", function(...) {
    tick++
    if (!U.mapUp() || tick < 150)
        return
    if (wait > 0) {
        wait--
        return
    }
    try {
        if (step == 0) { stepOne(); say("MARK step1"); wait = 30 }
        else if (step == 1) { stepTwo(); say("MARK step2 (honours panel open)"); wait = 240 }
        else if (step == 2) { stepThree(); say("MARK step3 (strip, asking)"); wait = 120 }
        else if (step == 3) { stepFour(); say("MARK step4 (strip, honours)"); wait = 120 }
        else if (step == 4) { stepFive(); say("MARK step5 (volunteers panel)"); wait = 120 }
        else if (step == 5) {
            require("ss63.army_panel").openPanel("honours")
            T.turn0 <- ::game.campaign().turnNumber
            T.pop0 <- cw().capital.population
            say($"MARK step6 honours panel; ending turn {T.turn0}, capital pop {T.pop0}")
            wait = 90
        }
        else if (step == 6) {
            require("ss63.army_panel").closePanel()
            ::ui.events.clear()
            if (::game.campaign().turnNumber == T.turn0) {
                if (::ui.canEndTurn())
                    ::ui.endTurn()
                wait = 60
                return
            }
            let V = require("ss63.volunteers")
            let L = require("ss63.battle_ledger")
            say($"new turn {::game.campaign().turnNumber}: asking company valid={T.units[1].valid} status={V.status(L.unitKey(T.units[1]))?.state}, capital pop {T.pop0} -> {cw().capital.population}")
            if ("ru" in T)
                say($"honoured unit xp {T.ru.experience} name '{T.ru.name}'")
            say("MARK done")
        }
        else return
    }
    catch (e) {
        say($"FAILED at step {step}: {e}")
    }
    step++
})
