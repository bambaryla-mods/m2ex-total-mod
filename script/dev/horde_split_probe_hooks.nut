// DEV (horde split 2026-12-11): new-campaign check + horde probe. Copy to script/ss63/dev_hooks.nut, start a NEW
// campaign, delete after. Logs HSP lines (error level).
//  turn 1: dump the twelve evil factions + stances; set isHorde on the seven hordes; give one rebel-free deadelves
//          town to the Commonwealth (a horde losing a town) and strip every cairndead town (a horde losing all land)
//  turns 2-3: dump again (flags kept? factions alive?), then done.
function say(msg) {
    error($"HSP {msg}\n")
}
let U = require("ss63.util")
let K = require("ss63.evil_kin")
let P = { turn = -1, ticks = 0, done = false, acted = false }
const LAST = 3

function dump(tag) {
    foreach (n in K.members("beast").extend(K.members("dead"))) {
        let f = U.factionNamed(n)
        if (f == null) {
            say($"{tag} {n} MISSING")
            continue
        }
        say($"{tag} {n} status={f.status} settl={f.settlementCount} armies={f.armyCount} chars={f.characterCount} horde={f.isHorde} name={f.displayName ?? "?"}")
    }
}

function stances() {
    let c = ::game.campaign()
    let pairs = [["ironbound", "undead"], ["drowned", "deadelves"], ["ratswarm", "ratclans"], ["forest", "lizards"],
                 ["undead", "forest"], ["commonwealth", "drowned"], ["commonwealth", "ratswarm"], ["hell", "undead"]]
    foreach (p in pairs) {
        let a = U.factionNamed(p[0]), b = U.factionNamed(p[1])
        if (a == null || b == null)
            continue
        local w = "?"
        try { w = c.checkStance(::Enum.DiplomaticRelation.war, a, b) } catch (e) { w = $"err {e}" }
        local fw = "?"
        try { fw = c.isForeverWar(a, b) } catch (e) { fw = "n/a" }
        say($"stance {p[0]}-{p[1]} war={w} forever={fw}")
    }
}

function act() {
    foreach (n in K.members("beast").extend(K.members("dead"))) {
        let f = U.factionNamed(n)
        if (f != null && K.isHorde(n)) {
            try { f.isHorde = true } catch (e) { say($"isHorde {n} threw {e}") }
        }
    }
    dump("after-flag")
    let cw = U.factionNamed("commonwealth")
    let de = U.factionNamed("deadelves")
    if (de != null && de.settlementCount > 1) {
        let s = de.settlement(1)
        local ok = null
        try { ok = s.changeOwner(cw, false) } catch (e) { ok = $"err {e}" }
        say($"deadelves lost {s.name}: {ok}; horde={de.isHorde} settl={de.settlementCount}")
    }
    let cd = U.factionNamed("cairndead")
    if (cd != null) {
        local guard = 0
        while (cd.settlementCount > 0 && guard++ < 40) {
            let s = cd.settlement(0)
            local ok = null
            try { ok = s.changeOwner(cw, false) } catch (e) { ok = $"err {e}"; break }
        }
        say($"cairndead stripped: settl={cd.settlementCount} horde={cd.isHorde} status={cd.status} chars={cd.characterCount}")
    }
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
        dump($"t{t}")
        if (t <= 1)
            stances()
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
