// DEV (2026-12-18, faction moves + randomized AI starts): at the first map tick logs every group faction's holdings,
// capital, armies far from the capital, first core province and religionId, Rhudaur's state; then TURNS end turns.
// Copy to script/ss63/dev_hooks.nut to run, delete after.
let U = require("ss63.util")
let say = @(m) error($"SHT: {m}\n")
const TURNS = 1
let P = { first = false, ticks = 0, turn = -1, done = false, n = 0 }
function quiet() {
    let SC = require("ss63.school_choice"), S = require("ss63.schools")
    for (local i = 0; i < 8; ++i) {
        let rid = SC.current.get()
        if (rid == null) break
        S.choose(rid, "polonus", true); SC.current.set(null)
    }
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
    try { require("ss63.research_window").closeWindow() } catch (_e) {}
    try { ::ui.events.clear() } catch (_e) {}
}
// land armies more than 60 tiles from the faction's capital
function farArmies(fa) {
    local far = 0, at = ""
    let cap = fa?.capital
    for (local i = 0; cap != null && i < fa.armyCount; ++i) {
        let a = fa.army(i)
        if (a == null || !a.valid || a.isNavy || a.tileX == null) continue
        let dx = a.tileX - cap.tileX, dy = a.tileY - cap.tileY
        if (dx * dx + dy * dy > 3600) { ++far; at += $" {a.tileX},{a.tileY}" }
    }
    return [far, at]
}
function report() {
    let D = require("ss63.start_shuffle_data"), R = require("ss63.realm_data"), SH = require("ss63.start_shuffle")
    say("took " + " ".join(SH.took().keys().map(@(k) $"{k}={SH.took()[k]}")))
    foreach (g in D.groups)
        foreach (f in g.factions) {
            let fa = U.factionNamed(f)
            let fr = farArmies(fa)
            let far = fr[0], farAt = fr[1]
            let names = []
            for (local i = 0; i < (fa?.settlementCount ?? 0); ++i) names.append(fa.settlement(i).name)
            say($"{g.id} {f}: {fa?.settlementCount} cap@{fa?.capital?.tileX},{fa?.capital?.tileY} [{", ".join(names)}] capital {fa?.capital?.name} armies {fa?.armyCount} far {far}{farAt} core0 {R.cores?[f]?[0]} rel {fa?.religionId}")
        }
    let rh = U.factionNamed("rhudaur")
    say($"rhudaur status {rh?.status} towns {rh?.settlementCount} leader {rh?.leader?.name} waiting {U.waiting("rhudaur")}")
    foreach (f in ["tanarukk", "europa", "imperium", "hell"]) say($"{f} status {U.factionNamed(f)?.status}")
}
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (P.done || c == null || !U.mapUp()) return
    ++P.ticks
    if (!P.first) {
        P.first = true
        try { c.fogOfWar = false } catch (_e) {}
        try { report() } catch (e) { say($"report failed: {e}") }
    }
    if (c.currentFaction?.id != ::game.localFaction()?.id || P.ticks < 100) return
    if (c.turnNumber == P.turn) {
        if (P.ticks % 300 == 0 && ::ui.canEndTurn()) { quiet(); ::ui.endTurn() }
        return
    }
    if (!::ui.canEndTurn()) { if (P.ticks % 600 == 0) { quiet(); say("cannot end turn") } return }
    if (P.n > 0) say($"TURN {P.turn} back")
    if (P.n >= TURNS) {
        let own = {}
        for (local i = 0; i < c.settlementCount; ++i) { let o = c.settlement(i)?.owner?.name ?? "?"; own[o] <- (own?[o] ?? 0) + 1 }
        foreach (f, k in own) say($"HOLD {f} {k}")
        let D = require("ss63.start_shuffle_data")
        foreach (g in D.groups)
            foreach (f in g.factions) {
                let fa = U.factionNamed(f), fr = farArmies(fa)
                say($"ARMIES {f} {fa?.armyCount} far {fr[0]}{fr[1]}")
            }
        P.done = true; say("DONE"); return
    }
    ++P.n; P.turn = c.turnNumber; P.ticks = 0; quiet(); say($"END TURN {P.turn}"); ::ui.endTurn()
})
