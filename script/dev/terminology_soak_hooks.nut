// DEV (2026-12-04, terminology migration): new-campaign soak. Copy to script/ss63/dev_hooks.nut, start a NEW campaign,
// delete after. Logs TERM lines (error level): every faction at the start (id, settlements, religion), each new turn, and
// the factions again at the last turn. Ends the player's turns up to LAST.
function say(msg) {
    error($"TERM: {msg}\n")
}
let U = require("ss63.util")
let P = { turn = -1, ticks = 0, done = false, listed = false }
const LAST = 3

function listFactions(tag) {
    let c = ::game.campaign()
    for (local i = 0; i < 45; i++) {
        local f = null
        try { f = c.factionByOrder(i) } catch (_e) {}
        if (f == null)
            continue
        local rel = "?"
        try { rel = f.religion } catch (_e) {}
        say($"{tag} {i} {f.name} settl={f.settlementCount} status={f?.status} religion={rel} shown={f?.displayName}")
    }
}

::events.on("campaignTick", function(...) {
    if (P.done)
        return
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    if (!P.listed) {
        P.listed = true
        say("=== UP")
        try { listFactions("start") } catch (e) { say($"list threw {e}") }
    }
    let t = c.turnNumber
    if (t != P.turn) {
        P.turn = t
        say($"turn {t}")
    }
    if (t >= LAST) {
        P.done = true
        try { listFactions("end") } catch (e) { say($"list threw {e}") }
        say("=== DONE")
        return
    }
    P.ticks++
    if (P.ticks % 150 == 0 && c.currentFaction?.id == ::game.localFaction()?.id) {
        try { ::ui.events.clear() } catch (_e) {}
        try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    }
})
