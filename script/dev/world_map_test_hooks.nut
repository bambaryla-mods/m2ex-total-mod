// DEV (2026-12-17, satellite world map): fog off, a camera tour (one stop every HOLD ticks, the marker tells which),
// then TURNS end turns (SKIP_TOUR = straight to the turns) with their duration. Copy to script/ss63/dev_hooks.nut to run, delete after.
let U = require("ss63.util")
let say = @(m) error($"WMT: {m}\n")
const HOLD = 260
const TURNS = 12
let TOUR = [["poland", 1574, 1245], ["ireland", 1190, 1290], ["newfoundland", 1075, 1240], ["brasil_me", 1200, 720], ["amazon", 980, 640],
            ["andes", 920, 500], ["plata", 1060, 330], ["patagonia", 945, 130], ["mexico", 700, 890], ["panama", 830, 790],
            ["florida", 850, 1000], ["great_lakes", 830, 1230], ["cascadia", 480, 1200], ["iberia", 1280, 1080], ["italy", 1480, 1100],
            ["bosporus", 1650, 1080], ["norway", 1470, 1400], ["egypt", 1660, 890], ["mordor", 1480, 650], ["india", 2160, 850],
            ["baikal", 2250, 1330]]
const SKIP_TOUR = true
let P = { i = -1, ticks = 0, turn = -1, done = false, t0 = 0.0, n = 0 }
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
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (P.done || c == null || !U.mapUp()) return
    ++P.ticks
    if (SKIP_TOUR && P.i < 0) { P.i = TOUR.len(); try { c.fogOfWar = false } catch (_e) {} }
    if (P.i < TOUR.len()) {
        if (P.ticks < HOLD) return
        P.ticks = 0; ++P.i
        if (P.i == 0) { try { c.fogOfWar = false } catch (e) { say($"fog {e}") } }
        quiet()
    if (P.i < TOUR.len()) { let t = TOUR[P.i]; ::stratMap.jumpCamera(t[1], t[2]); say($"TOUR {P.i} {t[0]}") }
        else say("TOUR END")
        return
    }
    if (c.currentFaction?.id != ::game.localFaction()?.id || P.ticks < 100) return
    if (c.turnNumber == P.turn) {
        if (P.ticks % 300 == 0 && ::ui.canEndTurn()) { quiet(); ::ui.endTurn() }
        return
    }
    if (!::ui.canEndTurn()) { if (P.ticks % 600 == 0) { quiet(); say("cannot end turn") } return }
    if (P.n > 0) say($"TURN {P.turn} back")  // the log line times say how long it took
    if (P.n >= TURNS) {
        let own = {}
        for (local i = 0; i < c.settlementCount; ++i) { let o = c.settlement(i)?.owner?.name ?? "?"; own[o] <- (own?[o] ?? 0) + 1 }
        foreach (f, k in own) say($"HOLD {f} {k}")
        P.done = true; say("DONE"); return
    }
    ++P.n; P.turn = c.turnNumber; P.ticks = 0; quiet(); say($"END TURN {P.turn}"); ::ui.endTurn()
})
