// PARKED test (2026-11-16) for ss63/revival.nut. To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy.
// DEV TEST (2026-11-16) for ss63/revival.nut. DELETE after testing.
function say(msg) {
    error($"ss63.revtest: {msg}\n")
}

let R = require("ss63.revival")
let VO = require("ss63.letters_voice")
let U = require("ss63.util")
let P = { step = "start", waitTurn = -1, endTries = 0, t0 = -1 }
let fac = @(n) U.factionNamed(n)
let WATCH = ["norgebor", "thorns", "dale", "amroth", "eriador"]

function describe(tag, n) {
    let f = fac(n)
    let st = R.state()
    say($"{tag} {n}: name='{f?.displayName}' ruler='{f?.leader?.displayName}' revolt={st.revolt?[n]?.name} status={f?.status} setts={f?.settlementCount} armies={f?.armyCount} horde={f?.isHorde} leader={f?.leader?.displayName} money={f?.money} deaths={st.deaths?[n]} gone={st.gone?[n]} pending={st.pending?[n]?.stage}/{st.pending?[n]?.due}/{st.pending?[n]?.armies}/{st.pending?[n]?.money}/{st.pending?[n]?.killer}")
}

function giveAll(n, to) {
    let f = fac(n)
    let t = fac(to)
    let names = []
    for (local i = 0; i < f.settlementCount; ++i)
        names.append(f.settlement(i).name)
    foreach (sn in names)
        ::game.campaign().settlementByName(sn).changeOwner(t, false)
    say($"gave {n}'s {names.len()} settlements to {to}")
}

function realmOf(n) {
    let home = R.state().home?[n]
    return U.realms().byProvince?[home?.province]
}

function provState(provs) {
    let evil = ::game.religionId("evil")
    let out = []
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let r = ::stratMap.region(i)
        if (r != null && provs.indexof(r.name) != null)
            out.append($"{r.name}={r.faction?.name}/evil {r.settlement?.religion(evil)}")
    }
    return ", ".join(out)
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

function report(tag) {
    foreach (n in WATCH)
        describe(tag, n)
    let r = realmOf("dale")
    if (r != null)
        say($"{tag} dale realm {r.name}: {provState(r.provinces)}")
}

function tick(...) {
    if (P.step == "done" || !myTurnReady())
        return
    let turn = ::game.campaign().turnNumber
    if (P.waitTurn >= 0 && turn <= P.waitTurn) {
        P.endTries++
        if (P.endTries % 100 == 0)
            endTurn()
        return
    }
    P.endTries = 0
    try {
        if (P.step == "start") {
            P.t0 = turn
            say($"=== start turn {turn}, tracking {R.state().home.len()} homes")
            local bad = 0
            foreach (k, _src in VO.V) {
                let v = VO.voice(k, "revivaltest")
                try {
                    let parts = [v.take("Testburg"), v.lose("Testburg"), v.last("Testburg"), v.war, v.warOn,
                        v.ally, v.up, v.down, v.slay, v.fall, v.end, v.rise("Testburg"), v.restored, v.revolt[0], v.revolt[1]]
                    foreach (x in parts)
                        if (typeof x != "string")
                            throw $"slot not a string: {typeof x}"
                }
                catch (e) {
                    bad++
                    say($"VOICE {k} broken: {e}")
                }
            }
            say($"voices checked: {VO.V.len()}, broken {bad}")
            foreach (pr in [["Bergen", "norgebor", "laconum"], ["Bergen", "norgebor", "yrch"], ["Kiev", "rohan", "laconum"]]) {
                let m = VO.capitalFell(pr[0], pr[1], pr[2])
                say($"SAMPLE capital {pr[1]}->{pr[2]}: [{m.title}] {m.body}")
            }
            foreach (pr in [["gondor", "uruks"], ["uruks", "gondor"], ["eldar", "yrch"]]) {
                let w = VO.war(pr[0], pr[1], "BASE.")
                say($"SAMPLE war {pr[0]}->{pr[1]}: [{w.title}] {w.body}")
            }
            let d = VO.defeated("norgebor", "laconum")
            say($"SAMPLE defeat: [{d.title}] {d.body}")
            let fd = VO.finalDefeat("amroth", "slave")
            say($"SAMPLE final: [{fd.title}] {fd.body}")
            let sl = VO.slaughtered("dale", "slave", "undead")
            say($"SAMPLE slaughter: [{sl.title}] {sl.body}")
            let rr = VO.rise("gondor", "uruks", "Rome", "Revolutionary Republic of Gondor", 4)
            say($"SAMPLE rise: [{rr.title}] {rr.body}")
            let rs = VO.restored("yrch", "Rebel Warband of Yrch", "Hordes of Yrch")
            say($"SAMPLE restored: [{rs.title}] {rs.body}")
            let fl = VO.field("Gondor", "the Uruks", "Lombardy", { kind = "plain", rises = true, dark = null, faith = "the Eneidain" })
            say($"SAMPLE field: [{fl.title}] {fl.body}")
            report("before")
            foreach (n in WATCH)
                say($"home {n}: {R.state().home?[n]?.capital} / {R.state().home?[n]?.province} faith {R.state().faith?[n]} names {R.state().names?[n]?.len()} strong {", ".join(R.strongUnits(fac(n)))}")
            // A same faith
            giveAll("norgebor", "laconum")
            ::game.runConsoleCommand("kill_faction", "norgebor")
            // B other faith
            giveAll("thorns", "gondor")
            ::game.runConsoleCommand("kill_faction", "thorns")
            // C slaughter: whole home realm to undead
            let realm = realmOf("dale")
            let undead = fac("undead")
            let n = ::stratMap.regionCount()
            for (local i = 0; i < n; ++i) {
                let r = ::stratMap.region(i)
                if (r != null && realm.provinces.indexof(r.name) != null && r.faction?.name != "undead")
                    r.settlement?.changeOwner(undead, false)
            }
            say($"dale realm {realm.name} to undead: {provState(realm.provinces)}")
            ::game.runConsoleCommand("kill_faction", "dale")
            // D final defeat
            R.state().deaths["amroth"] <- 3
            ::game.runConsoleCommand("kill_faction", "amroth")
            // E rebels
            ::game.runConsoleCommand("kill_faction", "eriador")
            report("after kills")
            P.step = "force"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "force") {
            // the deaths were processed after the kill tick: fast-forward them now and let revival run again this turn
            report($"turn {turn} (deaths processed)")
            foreach (k, job in R.state().pending) {
                say($"forcing {k}: due {job.due} -> {turn}")
                job.due = turn
            }
            R.state().lastRun = -1
            P.step = "rising"
        }
        else if (P.step == "rising") {
            report($"turn {turn} (rise ran)")
            P.step = "settling"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "settling") {
            report($"turn {turn} (settle ran)")
            P.step = "survive"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "survive") {
            report($"turn {turn} (one round settled)")
            if (!P?.gave) {
                P.gave <- true
                let g = fac("gondor")
                let th = fac("thorns")
                let give = []
                for (local i = 0; i < g.settlementCount && give.len() < 4; ++i)
                    give.append(g.settlement(i).name)
                foreach (sn in give)
                    ::game.campaign().settlementByName(sn).changeOwner(th, false)
                say($"gave thorns {", ".join(give)}: now {th.settlementCount} settlements")
            }
            let ok = ::game.save("claude_revival_test")
            say($"save -> {ok}")
            if (!ok)
                return
            P.step = "reloaded"
            P.waitTurn = -1
            ::game.load("claude_revival_test")
        }
        else if (P.step == "reloaded") {
            report("after reload")
            R.state().lastRun = -1   // let revival run again this turn: thorns holds 6 now, so its revolt should end
            P.step = "checkEnd"
        }
        else if (P.step == "checkEnd") {
            report("after the revolt check")
            P.step = "final"
            P.waitTurn = turn
            endTurn()
        }
        else if (P.step == "final") {
            report($"turn {turn} final")
            say("=== TEST DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"TEST ERROR in {P.step}: {e}")
        P.step = "done"
    }
}

::events.on("campaignTick", tick)
