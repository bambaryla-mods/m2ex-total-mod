// DEV (horde split 2026-12-11, Task 3): the converted evil scripts in a NEW campaign. Copy to
// script/ss63/dev_hooks.nut, start a new campaign, delete after. Logs HSK lines (error level).
//  tick 150: holderAt picks each faction for its own capital; translate keeps every unit owned; spawns through
//            lairs.rise / taint.spawnHost / battlefield_dead.raise / evil_marches.incursion land on the nearest
//            faction with only its own units; castle holder in an evil zone; the hordes' flags
//  turns 1-2: end turn (turn-start handlers of all twelve run), then done.
function say(msg) {
    error($"HSK {msg}\n")
}
let U = require("ss63.util")
let K = require("ss63.evil_kin")
let P = { turn = -1, ticks = 0, acted = false, done = false }
const LAST = 2

function all() {
    return K.members("beast").extend(K.members("dead"))
}

function checkArmy(tag, a) {
    if (a == null) {
        say($"{tag}: NO ARMY")
        return
    }
    let fn = a.faction?.name ?? "?"
    local bad = []
    for (local i = 0; i < a.unitCount; ++i) {
        let n = a.unit(i)?.type?.name ?? "?"
        if (!K.owns(fn, n))
            bad.append(n)
    }
    say($"{tag}: {fn} units={a.unitCount} at {a.tileX},{a.tileY} notOwned={bad.len()} {bad.len() > 0 ? bad[0] : ""}")
}

function act() {
    // holderAt on each capital
    foreach (n in all()) {
        let f = U.factionNamed(n)
        if (f == null || f.settlementCount == 0) {
            say($"holder {n}: no towns")
            continue
        }
        let s = f.settlement(0)
        let h = K.holderAt(s.tileX, s.tileY, K.kindOf(n))
        say($"holder {n} at {s.name}: {h?.name} {h?.name == n ? "OK" : "MISMATCH"}")
    }
    // translate
    let mix = ["Gor Herd", "Ungor Spearmen", "Bestigor Herd", "Centigors", "Undead Skeleton Spearmen", "Tomb Skeleton Archers",
               "Undead Black Knights", "Grave guard", "Chieftain Bodyguard"]
    foreach (n in all()) {
        let t = K.translate(n, mix)
        let bad = t.filter(@(u) !K.owns(n, u))
        say($"translate {n}: {t.len()}/{mix.len()} notOwned={bad.len()} -> {", ".join(t)}")
    }
    // spawns
    let L = require("ss63.lairs")
    let T = require("ss63.taint")
    let B = require("ss63.battlefield_dead")
    let EM = require("ss63.evil_marches")
    let pickTown = @(n) U.factionNamed(n)?.settlement(0)
    try {
        let s = pickTown("ratswarm")
        checkArmy("lair beast_lair near ratswarm " + (s?.name ?? "?"), L.rise(s, "beast_lair"))
    } catch (e) { say($"lair rise threw {e}") }
    try {
        let s = pickTown("ironbound")
        checkArmy("lair ossuary near ironbound " + (s?.name ?? "?"), L.rise(s, "ossuary"))
    } catch (e) { say($"ossuary rise threw {e}") }
    try {
        let s = pickTown("lizards")
        let f = K.holderAt(s.tileX, s.tileY, "beast")
        let D = require("ss63.taint_data")
        checkArmy($"host {f?.name}", T.spawnHost(f, s.tileX, s.tileY + 3, 6, D.HOST_POOL.forest, D.HOST_LEADER.forest, "hsk_host"))
    } catch (e) { say($"host threw {e}") }
    try {
        let s = pickTown("marshknights")
        B.raise({ x = s.tileX + 2, y = s.tileY + 2, dead = 600 })
        say($"battlefield raise near marshknights {s.name} done (see the fielddead line)")
    } catch (e) { say($"raise threw {e}") }
    try {
        EM.incursion()
        say("incursion called")
    } catch (e) { say($"incursion threw {e}") }
    try {
        let C = require("ss63.castles")
        let s = pickTown("saurians")
        let prov = ::stratMap.region(s.regionId)?.name
        say($"castle holder for {prov}: {C.holderFor(prov, null)?.faction}")
    } catch (e) { say($"castle threw {e}") }
    foreach (n in all())
        if (K.isHorde(n))
            say($"horde {n}: {U.factionNamed(n)?.isHorde}")
}

::events.on("campaignTick", function(...) {
    if (P.done)
        return
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    let t = c.turnNumber
    if (t != P.turn) {
        P.turn = t
        P.ticks = 0
        say($"turn {t}")
        foreach (n in all())
            say($"t{t} {n}: horde={U.factionNamed(n)?.isHorde} settl={U.factionNamed(n)?.settlementCount}")
    }
    P.ticks++
    if (!P.acted && P.ticks == 150) {
        P.acted = true
        try { act() } catch (e) { say($"act threw {e}") }
    }
    if (t >= LAST) {
        P.done = true
        say("done")
        return
    }
    if (P.ticks % 200 == 0 && c.currentFaction?.id == ::game.localFaction()?.id) {
        try { ::ui.events.clear() } catch (_e) {}
        try { ::ui.endTurn() } catch (e) { say($"endTurn threw {e}") }
    }
})
