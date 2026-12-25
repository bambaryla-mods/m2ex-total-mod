// DEV surge test: turn 0 (surges moved to turn 0), one end turn, where the armies came up
let U = require("ss63.util")
let say = @(m) error($"SGT: {m}\n")
let F = ["ondonti", "uruks", "svart", "yrch", "goblins", "dominion", "adunaim"]
let S = { t = 0, stage = 0, seen = {} }
let R = require("ss63.realm_data")
function armies(tag) {
    let tiles = {}
    foreach (f in F) {
        let fa = U.factionNamed(f), home = {}
        for (local i = 0; i < (fa?.settlementCount ?? 0); ++i) home[fa.settlement(i).regionId] <- true
        local n = 0
        for (local i = 0; i < (fa?.armyCount ?? 0); ++i) {
            let a = fa.army(i)
            if (a == null || !a.valid || a.isNavy) continue
            ++n
            let k = $"{a.tileX},{a.tileY}", fresh = !($"{f}:{k}" in S.seen)
            if (tag == "after" && fresh) {
                let reg = ::stratMap.tile(a.tileX, a.tileY)?.regionId
                say($"NEW {f} {k} units {a?.unitCount} home {reg in home}{k in tiles ? " SHARED with " + tiles[k] : ""}")
            }
            tiles[k] <- f
            S.seen[$"{f}:{k}"] <- true
        }
        say($"{tag} {f} towns {fa?.settlementCount} armies {n} money {fa?.treasury ?? fa?.money}")
    }
}
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (c == null || !U.mapUp()) return
    ++S.t
    if (S.stage == 0 && S.t == 60) {
        let SH = require("ss63.start_shuffle")
        say("took " + " ".join(SH.took().keys().map(@(k) $"{k}->{SH.took()[k]}")))
        foreach (p in require("ss63.state_of_world").paragraphs()) say("TEXT " + p)
        try { c.fogOfWar = false } catch (_e) {}
        try { armies("before") } catch (e) say($"before failed {e}")
        S.stage = 1; say("READY")
    }
    if (S.stage == 1 && c.turnNumber == 1 && c.currentFaction?.id == ::game.localFaction()?.id) {
        S.stage = 2
        try { armies("after") } catch (e) say($"after failed {e}")
        say("DONE")
    }
})
