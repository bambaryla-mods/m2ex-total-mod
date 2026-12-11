// DEV TEST (2026-12-06, border invasions, plan Task 6): run on saves/claude_invasion_test.sav, written by
// dev/invasion_test_hooks.nut. Launch with --script.run mods/SS6.3/script/dev/autoload_invasion.lua and copy this file
// to script/ss63/dev_hooks.nut; DELETE that copy after testing.
// After a load the war lock must hold: forever war on map open, a peace attempt undone by the next invader turn.
// Logs "ss63.invr: PASS|FAIL|INFO ..." and "ss63.invr: DONE pass=N fail=M".

let U = require("ss63.util")
let P = { step = "check", ticks = 0, pass = 0, fail = 0, cwTurns = 0, atEnd = -1, inv = [] }

function say(msg) {
    error($"ss63.invr: {msg}\n")
}
function check(ok, name, detail = "") {
    if (ok)
        P.pass++
    else
        P.fail++
    say($"{ok ? "PASS" : "FAIL"} {name} {detail}")
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == ::game.localFaction()?.name)
        P.cwTurns++
})

function atWar(f, me) {
    return ::game.campaign().checkStance(::Enum.DiplomaticRelation.war, f, me)
}

::events.on("campaignTick", function(...) {
    if (!U.mapUp() || P.step == "done")
        return
    P.ticks++
    if (P.ticks < 200)
        return
    try {
        let c = ::game.campaign()
        let me = ::game.localFaction()
        if (P.step == "check") {
            foreach (n, _ in require("ss63.invasions").state().done)
                P.inv.append(n)
            check(P.inv.len() >= 2, "reload: invasions remembered", ", ".join(P.inv))
            foreach (n in P.inv) {
                let f = U.factionNamed(n)
                check(c.isForeverWar(f, me) && atWar(f, me), $"reload: {n} locked at war after load")
                local ok = null
                try { ok = c.setStance(::Enum.DiplomaticRelation.peace, f, me) } catch (e) { ok = $"threw {e}" }
                say($"INFO peace attempt with {n} -> {ok}, at war now {atWar(f, me)}")
            }
            P.atEnd = P.cwTurns
            ::ui.events.clear()
            say($"INFO endTurn -> {::ui.endTurn()}")
            P.ticks = 0
            P.step = "turn"
        }
        else if (P.step == "turn") {
            if (P.cwTurns == P.atEnd) {
                if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
                    ::ui.events.clear()
                    say($"INFO stuck? endTurn -> {::ui.endTurn()}")
                }
                return
            }
            if (P.ticks < 500)
                return
            foreach (n in P.inv) {
                let f = U.factionNamed(n)
                check(c.isForeverWar(f, me) && atWar(f, me), $"turn: {n} still at war after a peace attempt")
            }
            P.step = "done"
            say($"DONE pass={P.pass} fail={P.fail}")
        }
    }
    catch (e) {
        check(false, $"step {P.step} threw", $"{e}")
        P.step = "done"
        say($"DONE pass={P.pass} fail={P.fail}")
    }
})
