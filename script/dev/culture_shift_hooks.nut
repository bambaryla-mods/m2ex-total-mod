// DEV TEST (2026-12-04): culture_shift.nut. A foreign-culture town is handed to the player; the countdown starts, is
// fast-forwarded past HOLD, and the town converts; then an end turn runs the real FactionTurnStart path.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let CS = require("ss63.culture_shift")

function say(msg) {
    error($"ss63.tculture: {msg}\n")
}
function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0, turnSeen = -1, key = null }

function pick(cw) {
    let n = ::stratMap.regionCount()
    for (local i = 0; i < n; ++i) {
        let s = ::stratMap.region(i)?.settlement
        let o = s?.owner
        if (s == null || o == null || o.name == cw.name || o.cultureId == cw.cultureId || s.planFactionId != o.id)
            continue
        return s
    }
    return null
}

::events.on("campaignTick", function(...) {
    let cw = ::game.localFaction()
    if (cw == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 250) {
        P.step = "x"
        CS.tick()
        check("armed", CS.S().armed)
        let s = pick(cw)
        if (s == null) {
            say("no candidate settlement")
            P.step = "done"
            return
        }
        let was = s.owner.name
        let plan0 = s.planFactionId
        say($"target {s.name} owner={was} (culture {::game.cultureName(s.owner.cultureId)}) plan={plan0}; player {cw.name} id={cw.id} culture {::game.cultureName(cw.cultureId)}")
        say($"changeOwner -> {s.changeOwner(cw, true)}")
        check("handed over", s.owner?.name == cw.name, s.owner?.name)
        check("plan kept at capture", s.planFactionId == plan0, $"plan={s.planFactionId}")
        CS.tick()
        let w = CS.S().watch?[s.name]
        check("countdown started", w != null && w.owner == cw.name, $"{w?.owner} since {w?.since}")
        check("not converted yet", s.planFactionId != cw.id, $"plan={s.planFactionId}")
        w.since -= CS.HOLD
        CS.tick()
        check("converted after HOLD", s.planFactionId == cw.id, $"plan={s.planFactionId}")
        check("watch cleared", !(s.name in CS.S().watch))
        P.key = s.name
        P.turnSeen = ::game.campaign().turnNumber
        ::ui.events.clear()
        say($"endTurn -> {::ui.endTurn()}")
        P.step = "turn"
        P.ticks = 0
    }
    else if (P.step == "turn") {
        let t = ::game.campaign()?.turnNumber ?? -1
        if (t != P.turnSeen && P.ticks > 200) {
            let st = CS.S()
            local n = 0
            foreach (_k, _v in st.watch)
                n++
            local o = 0
            foreach (_k, _v in st.owners)
                o++
            say($"after turn: owners tracked={o} watching={n}")
            foreach (k, v in st.watch)
                say($"  watch {k}: {v.owner} since {v.since}")
            say("DONE")
            P.step = "done"
        }
        else if (t == P.turnSeen && P.ticks % 600 == 0) {
            ::ui.events.clear()
            say($"waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
        }
    }
})
