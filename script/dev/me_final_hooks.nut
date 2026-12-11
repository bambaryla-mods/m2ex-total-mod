// ME plan 5 Task 5 (2026-11-25): the final new-campaign test. Copy to script/ss63/dev_hooks.nut, start a NEW campaign,
// delete after. Ends the player's turns up to turn 10; logs MEFINAL lines (error level) each turn and, at turn 10, the
// realm name and ruler title of every Middle-earth faction with a realm core.
function say(msg) {
    error($"MEFINAL {msg}\n")
}
let U = require("ss63.util")
let ME = ["lindon", "noldor", "duergar", "dunland", "variags", "anduin", "rhudaur", "adunaim", "scros"]
let P = { turn = -1, ticks = 0, done = false }
const LAST = 10

::events.on("campaignTick", function(...) {
    if (P.done)
        return
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    let t = c.turnNumber
    if (t != P.turn) {
        P.turn = t
        say($"turn {t}")
    }
    if (t >= LAST) {
        P.done = true
        foreach (n in ME) {
            let f = U.factionNamed(n)
            let e = ::persistent?.realms?[n]
            say($"realm {n} status={f?.status} settl={f?.settlementCount} name={f?.displayName} rank={e?.rank} title={e?.title}")
        }
        say("done")
        return
    }
    P.ticks++
    if (P.ticks % 200 == 0 && c.currentFaction?.id == ::game.localFaction()?.id) {
        try { ::ui.events.clear() } catch (_e) {}
        try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    }
})
