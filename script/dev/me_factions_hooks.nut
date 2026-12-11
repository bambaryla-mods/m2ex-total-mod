// ME plan 1, Task 2.1 (TEMP): on a NEW campaign, log the 8 landless factions' status every turn and end turns to 3.
// Copy to script/ss63/dev_hooks.nut, start a new campaign, delete after.
function say(msg) {
    error($"MEFAC: {msg}\n")
}
let U = require("ss63.util")
let NEW = ["lindon", "noldor", "scros", "duergar", "dunland", "variags", "anduin", "rhudaur"]
let P = { turn = -1, ticks = 0, done = false }

::events.on("campaignTick", function(...) {
    if (P.done)
        return
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    let t = c.turnNumber
    if (t != P.turn) {
        P.turn = t
        local line = $"turn {t} factions {::game.factionCount()}:"
        foreach (n in NEW) {
            let f = U.factionNamed(n)
            line += f == null ? $" {n}=MISSING" : $" {n}=status{f.status},settl{f.settlementCount}"
        }
        say(line)
    }
    if (t >= 3) {
        P.done = true
        say("done")
        return
    }
    P.ticks++
    if (P.ticks % 200 == 0 && c.currentFaction?.id == ::game.localFaction()?.id) {
        try { ::ui.events.clear() } catch (_e) {}
        try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    }
})
