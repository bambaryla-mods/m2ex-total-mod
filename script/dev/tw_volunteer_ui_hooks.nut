// DEV TEST (2026-11-27, TESTWUP phase 3 review fix): a company registered with its own term (Sejm Levy) shows as serving
// in the volunteer UI even before the first school (status().started), and its type reads as the unit's display name.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

function say(msg) {
    error($"ss63.twp3u: {msg}\n")
}
let P = { done = false, ticks = 0 }

::events.on("campaignTick", function(...) {
    if (P.done || ::game.localFaction() == null || ++P.ticks < 250)
        return
    P.done = true
    let V = require("ss63.volunteers")
    let L = require("ss63.battle_ledger")
    let f = ::game.localFaction()
    ::persistent.volunteers.started = false
    local u = null
    for (local a = 0; a < f.armyCount && u == null; ++a) {
        let ar = f.army(a)
        for (local i = 1; i < (ar?.unitCount ?? 0); ++i)
            if (ar.unit(i)?.general == null) { u = ar.unit(i); break }
    }
    let ok = V.register(u, f.capital?.name ?? "", 12)
    let st = V.status(L.unitKey(u))
    say($"{st?.started == true ? "PASS" : "FAIL"} registered company reads as started before any school (started={st?.started})")
    let shown = V.typeLabel(st)
    say($"{shown != null && shown == u.type.displayName ? "PASS" : "FAIL"} type label = display name ({shown} / {u.type.displayName})")
    say($"register={ok} DONE")
})
