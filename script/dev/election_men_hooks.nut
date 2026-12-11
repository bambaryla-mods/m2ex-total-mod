// PARKED test (2026-11-30, passed). To rerun: copy to script/ss63/dev_hooks.nut, launch with autoload_election.lua (saves/claude_election_test.sav = copy of an autosave), delete the copy.
// DEV TEST (2026-11-30) for reigns.nut: the Regent and the top-Authority general stand for their schools.
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_election.lua, delete the copy.
function say(msg) {
    error($"ss63.electtest: {msg}\n")
}

let U = require("ss63.util")
let R = require("ss63.reigns")
let D = require("ss63.chronicle_data")
let CW = "commonwealth"
let P = { step = "start", ticks = 0, oldLeader = "", waitTurn = -1, endTries = 0, round = 1, want = "" }

function cw() {
    return U.factionNamed(CW)
}

function endTurn() {
    try { ::ui.events.clear() } catch (_e) {}
    local ok = false
    try { ok = ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    return ok
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id
}

function generals() {
    let f = cw()
    for (local i = 0; i < f.characterRecordCount; ++i) {
        let r = f.characterRecord(i)
        if (r == null || !r.isAlive || !r.isMale || !(r.character?.isGeneral() ?? false))
            continue
        local s = null
        try { s = require("ss63.cw_generals").schoolOf(r) } catch (_e) {}
        say($"  general {r.displayFirstName} {r.displayLastName} [{r.label}] school={s} auth={r.authority} family={r.isFamilyMember} leader={(r.status & 1) != 0}")
    }
}

function cands(tag) {
    let p = R.all().pending
    if (p == null) {
        say($"{tag}: no Sejm")
        return
    }
    say($"{tag}: regent={p.regent} session={p.session} drawn={p?.drawn}")
    foreach (i, c in p.cands)
        say($"  cand {i}: {c.name} school={c.school} role={c?.role} man={c?.man} label={c.label} origin='{c.origin}' age={c.age}")
}

function killLeader() {
    let f = cw()
    let l = f.leader
    P.oldLeader = l?.label ?? ""
    say($"killing the king {l?.displayFirstName} {l?.displayLastName} [{P.oldLeader}]")
    l.character.kill()
    P.ticks = 0
}

function force(role) {
    let p = R.all().pending
    local idx = null
    foreach (i, c in p.cands)
        if (c?.role == role)
            idx = i
    if (idx == null) {
        say($"FORCE: no {role} candidate")
        return false
    }
    P.want = p.cands[idx].label
    p.session = D.SESSIONS
    p.drawn <- idx
    say($"FORCE: drawing {p.cands[idx].name} ({role})")
    R.electionTick()
    P.ticks = 0
    return true
}

function tick(...) {
    if (P.step == "done" || !myTurnReady())
        return
    if (P.waitTurn >= 0 && ::game.campaign().turnNumber <= P.waitTurn) {
        if (++P.endTries % 200 == 0)
            endTurn()
        return
    }
    P.waitTurn = -1
    P.ticks++
    try {
        if (P.step == "start") {
            if (P.ticks < 60)
                return
            say($"=== start turn {::game.campaign().turnNumber}, local {::game.localFaction()?.name}")
            foreach (k, v in require("ss63.schools").stats()?.done ?? {})
                say($"  school {k}: {v} established")
            generals()
            killLeader()
            P.step = "waitSejm"
        }
        else if (P.step == "waitSejm") {
            if (R.all().pending != null) {
                cands($"round {P.round} Sejm")
                generals()
                P.step = "force"
                P.ticks = 0
            }
            else if (P.ticks == 400) {
                say("no Sejm yet: ending the turn")
                P.waitTurn = ::game.campaign().turnNumber
                endTurn()
            }
            else if (P.ticks > 3000) {
                say("FAIL: no Sejm")
                P.step = "done"
            }
        }
        else if (P.step == "force") {
            if (P.ticks < 30)
                return
            if (P.round == 2) {
                // an unschooled Regent is sworn to Polonus: he must take the Polonus slot; the standing general dies: the
                // next most respected general must step up
                let p = R.all().pending
                let rg = ::game.campaign().findCharacterByLabel(p.regent)
                if (require("ss63.cw_generals").schoolOf(rg) == null) {
                    say($"teaching the Regent {rg.displayFirstName} Polonus: {require("ss63.schools").learn(rg, "polonus", null)}")
                }
                foreach (c in p.cands)
                    if (c?.role == "general") {
                        let r = ::game.campaign().findCharacterByLabel(c.label)
                        say($"killing the standing general {c.name}")
                        r.character.kill()
                        P.step = "refresh"
                        P.ticks = 0
                        return
                    }
            }
            if (!force(P.round == 1 ? "general" : "regent"))
                force(P.round == 1 ? "regent" : "general")
            P.step = "check"
        }
        else if (P.step == "refresh") {
            if (P.ticks < 200)
                return
            R.electionTick()   // runs refreshCands (the session is not due)
            cands("after the general's death")
            if (!force("regent"))
                force("general")
            P.step = "check"
        }
        else if (P.step == "check") {
            if (P.ticks < 200)
                return
            let f = cw()
            let st = R.all()
            say($"CHECK round {P.round}: wanted [{P.want}], leader [{f.leader?.label}] {f.leader?.displayName}, pending={st.pending != null}, cur={st.cur?.label} elected={st.cur?.elected?.school}/{st.cur?.elected?.pct}, king={st.king?.school}")
            say($"  leader traits: CW_Regent={f.leader?.traitLevel("CW_Regent")} CW_Was_Regent={f.leader?.traitLevel("CW_Was_Regent")}")
            say(f.leader?.label == P.want && st.pending == null ? $"PASS round {P.round}" : $"FAIL round {P.round}")
            let le = st.elections.len() > 0 ? st.elections[st.elections.len() - 1] : {}
            say($"  last election: {le?.name} {le?.school} {le?.pct}% by {le?.by}")
            generals()
            if (P.round == 1) {
                P.round = 2
                killLeader()
                P.step = "waitSejm"
            }
            else {
                say("=== done")
                P.step = "done"
            }
        }
    }
    catch (e) {
        say($"step {P.step} threw {e}")
        P.step = "done"
    }
}

::events.on("campaignTick", tick)
say("armed")
