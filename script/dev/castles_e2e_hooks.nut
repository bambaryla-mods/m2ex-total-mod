// DEV E2E (2026-11-26, plan Task 9) on saves/claude_castles_e2e.sav (a copy of the user's latest save).
// The migration (schools.migrateNative + castles.migrate) runs by itself on load; this hook only ends 6 turns and logs
// the castles, countdowns, missions and the native regions waiting for a choice each turn.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")

function say(msg) {
    error($"ss63.e2e: {msg}\n")
}

let P = { ticks = 0, turnSeen = -1, turns = 0, logged = -1 }

function report(tag) {
    let st = C.S()
    local risen = 0
    let holders = {}
    foreach (p, e in st.prov) {
        risen++
        holders[e.holder] <- (holders?[e.holder] ?? 0) + 1
    }
    local h = ""
    foreach (k, v in holders)
        h += $" {k}={v}"
    let open = ::persistent?.missions?.open ?? []
    let cr = open.filter(@(m) m.kind == "castle_root").len()
    let cut = open.filter(@(m) m.kind == "cut_root").len()
    let sp = ::persistent.schools
    say($"{tag} turn {::game.campaign().turnNumber}: castles {risen} ({h} ), due {st.due.len()}, missions castle_root {cr} cut_root {cut} (open {open.len()}), school queue {sp.queue.len()}, free {sp?.free?.len() ?? 0}, letters this turn {::persistent?.letters?.count}, money {::game.localFaction().money}")
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let t = ::game.campaign()?.turnNumber ?? -1
    if (P.ticks == 250) {
        report("start")
        local d = ""
        foreach (p, e in C.S().due)
            d += $" {p}@{e.turn}"
        say($"countdowns:{d}")
    }
    if (P.ticks < 300)
        return
    if (t != P.turnSeen) {
        if (P.logged != t && P.ticks % 100 == 0) {
            P.logged = t
            report("turn")
            if (P.turns >= 6) {
                say("DONE")
                P.turnSeen = 99999
                return
            }
            P.turnSeen = t
            P.turns++
            ::ui.events.clear()
            say($"endTurn -> {::ui.endTurn()}")
        }
    }
    else if (P.ticks % 600 == 0) {
        ::ui.events.clear()
        say($"waiting (canEndTurn={::ui.canEndTurn()}) endTurn -> {::ui.endTurn()}")
    }
})
