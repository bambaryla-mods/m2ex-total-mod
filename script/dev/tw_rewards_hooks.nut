// DEV TEST (2026-11-27, TESTWUP phase 3 Tasks 4-7) on saves/claude_test.sav: reward units, wish reward, volunteer
// registration and the Sejm Levy. Each case logs "ss63.twp3r: PASS|FAIL <case> ...". Copy to script/ss63/dev_hooks.nut
// to run; DELETE after testing. Run order: setup at tick 250, checks after the safe jobs ran (tick 400), then one end turn
// for the volunteer ageing case, then DONE.

let D = require("ss63.taint_data")

function say(msg) {
    error($"ss63.twp3r: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

let P = { step = "wait", ticks = 0, turnSeen = -1, snap = {} }

function cw() {
    return ::game.localFaction()
}
function armies() {
    let out = []
    let f = cw()
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a != null && !a.isNavy && a.inSettlement() == null && a.leader != null)
            out.append(a)
    }
    return out
}
function typesIn(a) {
    let out = []
    for (local i = 0; i < (a?.unitCount ?? 0); ++i)
        out.append(a.unit(i)?.type?.name ?? "?")
    return out
}
function countTw(a, prefix) {
    return typesIn(a).filter(@(n) n.indexof(prefix) == 0).len()
}
function townTw(prefix) {
    local n = 0
    let f = cw()
    for (local i = 0; i < f.settlementCount; ++i)
        n += countTw(f.settlement(i)?.army, prefix)
    return n
}

::events.on("campaignTick", function(...) {
    if (cw() == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 250) {
        P.step = "check"            // first: a failing setup must not run again every tick
        P.ticks = 0
        let R = require("ss63.reward_units")
        let H = require("ss63.hunters")
        // room in the garrisons (the test save's towns are full): each garrison down to 8 units
        for (local i = 0; i < cw().settlementCount; ++i) {
            let g = cw().settlement(i)?.army
            while (g != null && g.unitCount > 8) {
                let u = g.unit(g.unitCount - 1)
                if (u == null || u.general != null)
                    break
                u.kill()
            }
            say($"garrison {cw().settlement(i)?.name}: {g?.unitCount}")
        }
        let A = armies()
        // a) an army with room; b) an army with 19 units; c) no army
        let small = A.filter(@(a) a.unitCount <= 15)[0]
        let full = A.filter(@(a) a.unitCount > 15)?[0] ?? A.filter(@(a) a != small)[0]
        while (full.unitCount < 19)
            full.createUnit("tw_sejm_levy_infantry", 0, 0, 0, -1)
        P.snap = { small, full, smallN = small.unitCount, dawnTowns = townTw("ord_dawnguard"), huntTowns = townTw("ord_hunters"),
                   oathTowns = townTw("ord_oathkeepers") }
        P.snap.a <- R.give(D.ORDER_UNITS.undead, 3, small, small.tileX, small.tileY, "test a")
        P.snap.b <- R.give(D.ORDER_UNITS.undead, 3, full, full.tileX, full.tileY, "test b")
        P.snap.c <- R.give(D.ORDER_UNITS.forest, 3, null, small.tileX, small.tileY, "test c")
        P.snap.e <- R.give(["no such unit", "ord_dawnguard_dism"], 2, null, small.tileX, small.tileY, "test e")
        // f/g) the hunt hook itself, no live army: units still go to a town
        P.snap.f <- H.rewardWinner(null, "forest")
        P.snap.g <- H.rewardWinner(null, "hell")
        say($"given a={P.snap.a.len()} b={P.snap.b.len()} c={P.snap.c.len()} e={P.snap.e.len()} f='{P.snap.f}' g='{P.snap.g}'")
        // h) Task 5: a "take" wish whose town is already ours -> kept at the next turn start, 1 Oathkeeper unit
        let town = cw().settlement(0)
        let now = ::game.campaign().turnNumber
        ::persistent.wishes.open.append({ id = 99999, who = "", name = "Test General", school = "Polonus", lvl = 1, kind = "take",
            target = town.name, tname = town.name, x = town.tileX, y = town.tileY, t0 = now, due = now + 5, seq0 = 0, extra = "", year = 0 })
        // c) Task 6: a registered company with a 1-turn term ages even before any school (started forced false)
        let V = require("ss63.volunteers")
        ::persistent.volunteers.started = false
        local reg = null
        for (local i = 0; i < full.unitCount; ++i)
            if (full.unit(i)?.general == null) { reg = full.unit(i); break }
        P.snap.regOk <- ("register" in V) ? V.register(reg, town.name, 1) : "no register()"
        P.snap.regUnit <- reg
        say($"register -> {P.snap.regOk}")
        // i) Task 7: the Sejm Levy, 2 stacks
        P.snap.armiesBefore <- cw().armyCount
        require("ss63.sejm").grant("levy", 2, "polonus")
        P.step = "check"
        P.ticks = 0
    }
    else if (P.step == "check" && P.ticks >= 150) {
        let s = P.snap
        check(countTw(s.small, "tw_dawnguard") == 3 && s.small.unitCount == s.smallN + 3, "a army gets 3", typesIn(s.small).filter(@(n) n.indexof("tw_dawnguard") == 0).len())
        check(s.full.unitCount == 20, "b full army capped at 20", s.full.unitCount)
        let dawnNow = townTw("ord_dawnguard")
        // b sends 2 to a town, e sends 2 (drawn from the one known type)
        check(dawnNow - s.dawnTowns >= 3, "b+e overflow to towns", $"{s.dawnTowns} -> {dawnNow}")
        // c (3) + f (3) Hunters' Order units in towns
        check(townTw("ord_hunters") - s.huntTowns == 6, "c+f hunters to towns", $"{s.huntTowns} -> {townTw("ord_hunters")}")
        check(s.e.len() == 2, "e bogus type skipped, n still given from the known ones", s.e.len())
        check(s.f.indexof("Hunters") != null || s.f.indexof("Order") != null, "f text names the units", s.f)
        check(s.g.indexof("Dawnguard") != null, "g hell gives Dawnguard", s.g)
        // i) levy stacks
        let V = require("ss63.volunteers")
        let L = require("ss63.battle_ledger")
        let now = ::game.campaign().turnNumber
        local stacks = 0
        local bad = 0
        local regd = 0
        local units = 0
        foreach (a in armies()) {
            if (countTw(a, "tw_sejm_levy_") < 8)
                continue
            stacks++
            say($"levy captain's unit (unit 0): {a.unit(0)?.type?.name} general={a.unit(0)?.general != null}")
            if (V.records()?[L.unitKey(a.unit(0))] != null)
                bad++                                         // the captain's bodyguard must not be a volunteer
            for (local i = 0; i < a.unitCount; ++i)
                if ((a.unit(i)?.type?.name ?? "").indexof("tw_sejm_levy_") != 0)
                    bad++
            for (local i = 1; i < a.unitCount; ++i) {
                let u = a.unit(i)
                units++
                let r = V.records()?[L.unitKey(u)]
                if (r != null && r?.term == 12 && r.ends == now + 12)
                    regd++
            }
        }
        check(stacks == 2 && bad == 0, "i levy = 2 levy-only stacks", $"stacks {stacks} foreign {bad}")
        check(units == 16 && regd == 16, "i 16 levy companies registered for 12 turns", $"{regd}/{units}")
        check(s.regOk == true, "c register returns true", s.regOk)
        P.snap.oathTowns2 <- townTw("ord_oathkeepers")
        P.snap.regKey <- L.unitKey(s.regUnit)
        P.turnSeen = now
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            let s = P.snap
            let V = require("ss63.volunteers")
            check(townTw("ord_oathkeepers") - s.oathTowns2 == 1, "h kept wish gives 1 Oathkeeper", $"{s.oathTowns2} -> {townTw("ord_oathkeepers")}")
            let r = V.records()?[s.regKey]
            check(r?.state == "asking", "c 1-turn company asks before any school", r?.state)
            let err = V.pay(s.regKey)
            let r2 = V.records()?[s.regKey]
            check(err == null && r2?.ends == t + 1, "e pay renews by its own term (1)", $"{err} ends {r2?.ends} now {t}")
            local kept = 0
            foreach (_k, rec in V.records())
                if (rec?.term == 12)
                    kept++
            check(kept >= 16, "d levy records survive the turn-start sweep", kept)
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
