// army.cpp(2702) hunt (2026-11-25): ends the player's turns and logs, around every faction turn / battle / death,
// each land stack whose general units and leader do not line up. Copy to script/ss63/dev_hooks.nut, start a new
// campaign, delete after.
let U = require("ss63.util")
let P = { turn = -1, ticks = 0, done = false }
const LAST = 14
let known = {}
function say(msg) {
    error($"GENTEST {msg}\n")
}
function who(c) {
    if (c == null)
        return "null"
    local s = "?"
    try { s = $"{c.record?.fullName}/t{c.typeId}/f={c.faction?.name}/alive={c.record?.isAlive}/fam={c.record?.isFamilyMember}/lab={c.record?.label}" } catch (e) { s = $"ERR {e}" }
    return s
}
function armyLine(a) {
    local s = ""
    try {
        s = $"{a.faction?.name} at {a.tileX},{a.tileY} n={a.unitCount} chars={a.characterCount} leader={who(a.leader)} lbg={a.leader?.bodyguard?.type?.name}"
        for (local i = 0; i < a.unitCount; ++i) {
            let u = a.unit(i)
            if (u == null)
                continue
            let g = u.general
            if (g != null || (u.type?.generalUnit ?? false))
                s += $" [{i}:{u.type.name} men={u.soldiers} gen={who(g)} gbgSame={g?.bodyguard?.index == u.index} isGU={u.isGeneralUnit}]"
        }
    }
    catch (e) {
        s += $" ERR {e}"
    }
    return s
}
// what is odd about this stack, or ""
function odd(a) {
    local out = ""
    local gens = 0
    for (local i = 0; i < a.unitCount; ++i) {
        let u = a.unit(i)
        let g = u?.general
        if (g == null)
            continue
        gens++
        if (g.typeId != ::Enum.CharacterType.namedCharacter)
            out += $" genNotNamed({i})"
        if (g.bodyguard == null || g.bodyguard.index != u.index)
            out += $" bgMismatch({i})"
        if (!(g.record?.isAlive ?? true))
            out += $" deadGen({i})"
        if (g.faction?.id != a.faction?.id)
            out += $" genOtherFaction({i})"
        if (i > 0 && a.unit(i - 1)?.general == null)
            out += $" genAfterPlain({i})"
    }
    let l = a.leader
    if (l != null && l.typeId == ::Enum.CharacterType.namedCharacter && l.bodyguard == null)
        out += " namedLeaderNoBg"
    if (l != null && l.bodyguard != null && l.bodyguard.army?.index != a.index)
        out += " leaderBgElsewhere"
    if (l != null && l.typeId != ::Enum.CharacterType.namedCharacter && gens > 0)
        out += " captainLeadsGenerals"
    if (l != null && l.typeId == ::Enum.CharacterType.namedCharacter && gens == 0)
        out += " namedLeaderNoGenUnit"
    if (a.characterCount != gens && !(a.characterCount == 1 && gens == 0))
        out += $" chars{a.characterCount}!=gens{gens}"
    return out
}
function scan(tag) {
    let c = ::game.campaign()
    if (c == null || !U.mapUp())
        return
    local n = 0
    for (local i = 0; i < c.factionCount; ++i) {
        let f = c.factionByOrder(i)
        if (f == null)
            continue
        for (local k = 0; k < f.armyCount; ++k) {
            let a = f.army(k)
            if (a == null || a.isNavy)
                continue
            n++
            local o = ""
            try { o = odd(a) } catch (e) { o = $" ERR {e}" }
            if (o == "")
                continue
            let key = $"{a.index}:{a.generation}:{o}"
            if (key in known)
                continue
            known[key] <- true
            say($"ODD [{tag}]{o} :: {armyLine(a)}")
        }
    }
}
::events.on("FactionTurnStart", function(e) {
    say($"TS {e?.faction?.name}")
    try { scan($"TS {e?.faction?.name}") } catch (err) { say($"scan threw {err}") }
})
::events.on("FactionTurnEnd", function(e) {
    try { scan($"TE {e?.faction?.name}") } catch (err) { say($"scan threw {err}") }
    say($"TE {e?.faction?.name}")
})
::events.on("PostBattle", function(...) {
    try {
        let b = ::battle.recent()
        if (b != null) {
            for (local s = 0; s < b.sideCount; ++s) {
                let side = b.side(s)
                for (local k = 0; k < side.armyCount; ++k) {
                    let a = side.armySlot(k)?.army
                    if (a != null && a.valid)
                        say($"PB {b.strategyX},{b.strategyY} side{s}: {armyLine(a)}")
                    else
                        say($"PB {b.strategyX},{b.strategyY} side{s}: army gone")
                }
            }
        }
        scan("PB")
    }
    catch (err) {
        say($"PB threw {err}")
    }
})
::events.on("characterDied", function(ch, ...) {
    try { say($"DIED {who(ch)} at {ch?.x},{ch?.y} bg={ch?.bodyguard?.type?.name} army={ch?.army?.unitCount}") } catch (err) { say($"died threw {err}") }
})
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
        try { scan("tick") } catch (err) { say($"scan threw {err}") }
    }
    if (t >= LAST) {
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
