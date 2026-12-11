// DEV TEST (2026-11-27, plan docs/superpowers/plans/2026-11-27-wish-company.md) on saves/claude_test.sav.
// a) a lone general dies a natural death: his company reappears in a Commonwealth town (name, men, experience kept)
// b) a general dies inside a stack: his company is not duplicated
// c) chooseWish on a natural death with a company -> kind "company"
// d) a company wish whose company is destroyed -> broken at the next turn start
// e) a company wish come due with the company alive -> kept
// Copy to script/ss63/dev_hooks.nut; DELETE after testing.
function say(msg) {
    error($"ss63.twwc: {msg}\n")
}
function check(ok, name, detail = "") {
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}
let P = { step = "wait", ticks = 0, lone = null, stack = null, turnSeen = -1 }

function unitsNamed(f, name) {
    let out = []
    for (local i = 0; i < f.armyCount; ++i)
        for (local k = 0; k < (f.army(i)?.unitCount ?? 0); ++k)
            if (f.army(i).unit(k)?.name == name)
                out.append(f.army(i).unit(k))
    return out
}

::events.on("campaignTick", function(...) {
    let f = ::game.localFaction()
    if (f == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 250) {
        P.step = "dead"
        P.ticks = 0
        let A = []
        for (local i = 0; i < f.armyCount; ++i) {
            let a = f.army(i)
            if (a == null || a.leader == null || a.isNavy || a.inSettlement() != null)
                continue
            if (require("ss63.reigns").isKing(require("ss63.labels").ensureLabel(a.leader.record)))
                continue
            A.append(a)
        }
        A.sort(@(x, y) y.unitCount <=> x.unitCount)
        let loneA = A[0]
        let stackA = A.len() > 1 ? A[1] : null
        while (loneA.unitCount > 1)
            loneA.unit(loneA.unitCount - 1).kill()
        let bg = loneA.leader.bodyguard
        P.lone = { name = bg.name, men = bg.soldiers, exp = bg.experience, type = bg.type.name }
        say($"lone: {loneA.leader.record.displayName} company '{bg.name}' {bg.type.name} men {bg.soldiers} exp {bg.experience}")
        loneA.leader.kill()
        if (stackA != null && stackA.unitCount >= 2) {
            P.stack = { name = stackA.leader.bodyguard.name }
            say($"stack: {stackA.leader.record.displayName} company '{P.stack.name}' in {stackA.unitCount} units")
            stackA.leader.kill()
        }
    }
    else if (P.step == "dead" && P.ticks >= 300) {
        P.step = "turn"
        P.ticks = 0
        let lone = unitsNamed(f, P.lone.name)
        let u = lone?[0]
        check(lone.len() == 1 && u?.type?.name == P.lone.type && u?.soldiers == P.lone.men && u?.experience == P.lone.exp,
            "a lone general's company survives", $"{lone.len()} found, {u?.type?.name} men {u?.soldiers} exp {u?.experience} in {u?.army?.inSettlement()?.name}")
        if (P.stack != null)
            check(unitsNamed(f, P.stack.name).len() == 1, "b stacked company not duplicated", unitsNamed(f, P.stack.name).len())
        let LW = require("ss63.last_wishes")
        let L = require("ss63.battle_ledger")
        let key = L.unitKey(u)
        let w = ("chooseWish" in LW) ? LW.chooseWish({ kind = "natural", company = { name = P.lone.name }, sons = [], besieging = "",
            titleRegion = null, x = -1, y = -1, battle = null }) : null
        check(w?.kind == "company" && w?.target == key, "c natural death picks the company wish", $"{w?.kind} {w?.target} / {key}")
        // d) + e): two company wishes, one on a company that is then destroyed, one come due with the company alive
        let now = ::game.campaign().turnNumber
        let st = ::persistent.wishes
        let tmpl = { who = "", name = "Test General", school = "Polonus", lvl = 1, kind = "company", x = -1, y = -1, t0 = now,
            seq0 = 0, extra = "", year = 0 }
        local victim = null
        for (local i = 0; i < f.armyCount && victim == null; ++i)
            for (local k = 1; k < (f.army(i)?.unitCount ?? 0); ++k) {
                let v = f.army(i).unit(k)
                if (v != null && v.general == null && L.unitKey(v) != null && L.unitKey(v) != key) { victim = v; break }
            }
        st.open.append(tmpl.__merge({ id = 99901, target = L.unitKey(victim), tname = victim.name, due = now + 20 }))
        st.open.append(tmpl.__merge({ id = 99902, target = key, tname = P.lone.name, due = now }))
        say($"wish d on '{victim.name}' (killed now), wish e on '{P.lone.name}'")
        victim.kill()
        P.turnSeen = now
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200 && P.ticks % 200 == 0) {
            let done = ::persistent.wishes.done
            let r = @(id) done.filter(@(x) x.id == id)?[0]?.result
            check(r(99901) == "broken", "d destroyed company breaks the wish", r(99901))
            check(r(99902) == "kept", "e company alive at due keeps the wish", r(99902))
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"turn: waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
