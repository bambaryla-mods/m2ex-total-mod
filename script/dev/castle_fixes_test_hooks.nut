// DEV TEST (2026-11-27, final-review fix pass of plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md).
// On saves/claude_test.sav. No end turn (B.pass() called directly).
//   F1 a paused build keeps its army locked
//   F2 a fort that will not clear (an agent inside) puts the stepped-off army back in, locked, and retries next turn
//   F3 a captain-led stack is refused before paying; a treasury of cost + 100 still builds (fort first, then the price)
//   F4 automatic castle tiles skip road and river/ford tiles
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let U = require("ss63.util")

function say(msg) {
    error($"ss63.cfix: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

function B() {
    return require("ss63.castle_build")
}

let P = { step = "wait", ticks = 0 }
const PROV = "Curland_Province"
const PROV2 = "Rostock_Province"

function answerSchools() {
    let SC = require("ss63.school_choice")
    let S = require("ss63.schools")
    for (local i = 0; i < 6; ++i) {
        let rid = SC.current.get()
        if (rid == null)
            break
        S.choose(rid, "polonus", true)
        SC.current.set(null)
    }
}

function freeTile(reg, cx, cy, minR, maxR) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                let t = ::stratMap.tile(cx + dx, cy + dy)
                if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.hasSettlement
                    || t.hasFort || t.hasWatchtower || t.characterCount > 0 || t.hasPort || t.hasRoad)
                    continue
                local clear = true
                for (local i = -2; i <= 2 && clear; ++i)
                    for (local j = -2; j <= 2 && clear; ++j) {
                        let n = ::stratMap.tile(t.x + i, t.y + j)
                        if (n != null && !(i == 0 && j == 0) && (n.hasSettlement || n.hasFort || n.hasWatchtower || n.hasPort || n.characterCount > 0 || !n.isLand))
                            clear = false
                    }
                if (clear && dx * dx + dy * dy >= minR * minR)
                    return t
            }
    return null
}

function nextGeneral(used) {
    let cw = ::game.localFaction()
    for (local a = 0; a < cw.armyCount; ++a) {
        let ch = cw.army(a)?.leader
        if (ch != null && ch.settlement == null && ch.fort == null && used.indexof(ch.record?.fullName) == null) {
            used.append(ch.record?.fullName)
            return ch
        }
    }
    return null
}

function fortAt(x, y) {
    let cw = ::game.localFaction()
    for (local k = 0; k < cw.fortCount; ++k) {
        let fo = cw.fort(k)
        if (fo != null && fo.x == x && fo.y == y)
            return fo
    }
    return null
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    try {
        if (st == "wait" && P.ticks >= 300) {
            answerSchools()
            foreach (p in [PROV, PROV2])
                ::stratMap.findRegion(p).settlement.changeOwner(cw, true)
            let used = []
            let reg = ::stratMap.findRegion(PROV)
            // F3a captain
            let t0 = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, 9, 14)
            let cap = require("ss63.spawn").spawnNear(cw, t0.x, t0.y, "Volunteer Infantry BG", { label = "ss63_fix_captain", radius = 2 })
            let c0 = B().canBuild(cap)
            check("F3a captain refused before paying", !c0.ok && c0.reason == "needs a named general", $"'{c0.reason}' type={cap?.leader?.typeName}")
            // F3b treasury cost + 100
            let g1 = nextGeneral(used)
            let t1 = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, 4, 8)
            g1.relocate(t1.x, t1.y)
            let m = cw.money
            cw.money = 2600
            let o1 = B().order(g1.army)
            check("F3b cost + 100 still builds, exact price", o1.ok && cw.money == 100, $"{o1.reason} money={cw.money}")
            cw.money = m - 2500
            P.x <- g1.x
            P.y <- g1.y
            // F1 pause keeps the lock
            let fo = fortAt(P.x, P.y)
            let ch = fo?.characterAt(0)
            ch.movementPoints = 5.0
            ::stratMap.findRegion(PROV).settlement.changeOwner(U.factionNamed("slave"), true)
            B().pass()
            check("F1 paused build keeps the army locked", C.S().building?[PROV]?.paused && ch.movementPoints == 0, $"paused={C.S().building?[PROV]?.paused} mp={ch.movementPoints}")
            ::stratMap.findRegion(PROV).settlement.changeOwner(cw, true)
            // F2 an agent in the fort
            local agent = null
            for (local i = 0; i < cw.characterCount && agent == null; ++i) {
                let c = cw.character(i)
                if (c != null && c.army == null && c.settlement == null && c.fort == null && ["spy", "diplomat", "priest", "merchant", "assassin"].indexof(c.typeName) != null)
                    agent = c
            }
            if (agent == null)
                for (local i = 0; i < cw.characterCount && agent == null; ++i) {
                    let c = cw.character(i)
                    if (c != null && c.army == null && ["spy", "diplomat", "priest", "merchant", "assassin"].indexof(c.typeName) != null)
                        agent = c
                }
            if (agent == null) {
                foreach (sub in [-1, 31]) {
                    if (agent != null)
                        break
                    try { agent = cw.createCharacter("spy", 30, "Test", "Spy", sub, "", P.x + 2, P.y) } catch (e) { say($"createCharacter threw {e}") }
                }
            }
            say($"F2 agent {agent?.typeName} {agent?.record?.fullName} at ({agent?.x},{agent?.y}) moveTo fort -> {agent?.moveTo(P.x, P.y)}")
            P.agent <- agent
            // F4 roads/rivers
            let kreg = ::stratMap.findRegion("Kassa_Province")
            local road = null
            local river = null
            for (local dx = -10; dx <= 10; ++dx)
                for (local dy = -10; dy <= 10; ++dy) {
                    let t = ::stratMap.tile(kreg.settlement.tileX + dx, kreg.settlement.tileY + dy)
                    if (t == null || t.regionId != kreg.index || t.hasSettlement || t.characterCount > 0 || t.hasFort || t.hasWatchtower || !t.isLand || t.isImpassable)
                        continue
                    if (road == null && t.hasRoad && !t.hasRiver)
                        road = t
                    if (river == null && t.hasRiver)
                        river = t
                }
            check("F4 road tile refused", road != null && C.freeTile(kreg, road.x, road.y) == null, $"road=({road?.x},{road?.y})")
            check("F4 river/ford tile refused", river != null && C.freeTile(kreg, river.x, river.y) == null, $"river=({river?.x},{river?.y}) ford={river?.hasCrossing}")
            // F5 dropped: the user says dark factions are never broke (2026-11-27)
            P.step = "f2walk"
            P.ticks = 0
        }
        else if (st == "f2walk" && P.ticks >= 150) {
            say($"F2 after walking: agent at ({P.agent?.x},{P.agent?.y}) agent.fort={P.agent?.fort != null} fort chars={fortAt(P.x, P.y)?.characterCount}")
            P.agentIn <- (fortAt(P.x, P.y)?.characterCount ?? 0) >= 2
            if (P.agentIn) {
                C.S().building[PROV].left = 1
                B().pass()
            }
            P.step = "f2"
            P.ticks = 0
        }
        else if (st == "f2" && P.ticks >= 500) {
            let fo = fortAt(P.x, P.y)
            let b = C.S().building?[PROV]
            let ch = fo?.characterAt(0)
            if (!P.agentIn)
                say("F2 SKIP: no agent could be put into the fort")
            else
                check("F2 uncleared fort: army back in, locked, retry next turn", fo != null && fo.army != null && b?.phase == "build" && b?.left == 1 && (ch?.movementPoints ?? -1) == 0,
                    $"fort={fo != null} army={fo?.army?.unitCount} phase={b?.phase} left={b?.left} chars={fo?.characterCount}")
            say("DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"FAIL threw {e} at {st}")
        say("DONE")
        P.step = "done"
    }
})
