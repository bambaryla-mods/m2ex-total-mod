// DEV TEST (2026-11-27, plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md Task 3): player castle builds
// (ss63/castle_build.nut). On saves/claude_test.sav (commonwealth turn 1). Curland + Rostock (rebel, non-nation) are
// handed to the Commonwealth. Ends 4 turns: restore saves/Autosave.sav afterwards.
// Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let U = require("ss63.util")

function say(msg) {
    error($"ss63.cbuild: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

let P = { step = "wait", ticks = 0, turnSeen = -1, cwTurns = 0, atEnd = 0 }

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == ::game.localFaction()?.name)
        P.cwTurns++
})
const PROV = "Curland_Province"
const PROV2 = "Rostock_Province"

function B() {
    return require("ss63.castle_build")
}

function freeTile(reg, cx, cy, minR, maxR) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
                if (dx * dx + dy * dy < rad * rad - rad || dx * dx + dy * dy > rad * rad + rad)
                    continue
                let t = ::stratMap.tile(cx + dx, cy + dy)
                if (t == null || t.regionId != reg.index || !t.isLand || t.isImpassable || t.hasRiver || t.hasSettlement
                    || t.hasFort || t.hasWatchtower || t.characterCount > 0 || t.hasPort)
                    continue
                local clear = true
                for (local i = -2; i <= 2 && clear; ++i)
                    for (local j = -2; j <= 2 && clear; ++j) {
                        let n = ::stratMap.tile(t.x + i, t.y + j)
                        if (n != null && !(i == 0 && j == 0) && (n.hasSettlement || n.hasFort || n.hasWatchtower || n.hasPort || n.characterCount > 0 || !n.isLand))
                            clear = false
                    }
                if (clear)
                    return t
            }
    return null
}

// free Commonwealth generals with a field army, not yet used
function nextGeneral(used) {
    let cw = ::game.localFaction()
    for (local a = 0; a < cw.armyCount; ++a) {
        let army = cw.army(a)
        let ch = army?.leader
        if (army != null && ch != null && !(army.isNavy ?? false) && ch.settlement == null && ch.fort == null
            && used.indexof(ch.record?.fullName) == null) {
            used.append(ch.record?.fullName)
            return ch
        }
    }
    return null
}

function placeIn(prov, used, minR = 5) {
    let reg = ::stratMap.findRegion(prov)
    let t = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, minR, minR + 8)
    let ch = nextGeneral(used)
    if (t == null || ch == null)
        return null
    ch.relocate(t.x, t.y)
    say($"placed {ch.record?.fullName} at ({ch.x},{ch.y}) in {prov}")
    return ch
}

function fortAt(x, y) {
    for (local i = 0; i < ::game.factionCount(); ++i) {
        let f = ::game.faction(i)
        for (local k = 0; k < (f?.fortCount ?? 0); ++k) {
            let fo = f.fort(k)
            if (fo != null && fo.x == x && fo.y == y)
                return fo
        }
    }
    return null
}

function endTurn() {
    P.atEnd = P.cwTurns
    ::ui.events.clear()
    say($"endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}

// our next turn has started (FactionTurnStart counted) and settled; a stuck end turn (popup) is pushed once a minute
function newTurn() {
    if (P.cwTurns == P.atEnd) {
        if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
            ::ui.events.clear()
            say($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return false
    }
    return P.ticks > 300
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    let st = P.step
    let cw = ::game.localFaction()
    try {
        if (st == "wait" && P.ticks >= 250) {
            P.step = "x"
            foreach (p in [PROV, PROV2])
                ::stratMap.findRegion(p).settlement.changeOwner(cw, true)
            let used = []
            let g1 = placeIn(PROV, used)
            let c1 = B().canBuild(g1.army)
            check("canBuild ok", c1.ok && c1.cost == 2500 && c1.prov == PROV, $"{c1.ok} {c1.reason} {c1.cost} {c1.prov}")
            let thorn = ::stratMap.findRegion("Thorn_Province").settlement
            let ct = B().canBuild(thorn.army)
            check("inside a settlement", !ct.ok && ct.reason == "inside a settlement or fort", ct.reason)
            let g2 = placeIn("Gdansk_Province", used, 4)
            let cg = B().canBuild(g2?.army)
            check("nation province", !cg.ok && cg.reason == "nation province", cg.reason)
            let m = cw.money
            cw.money = 100
            let cp = B().canBuild(g1.army)
            let op = B().order(g1.army)
            check("too poor", !cp.ok && cp.reason == "too poor" && !op.ok && cw.money == 100, $"{cp.reason} {op.reason} money={cw.money}")
            cw.money = m
            P.x <- g1.x
            P.y <- g1.y
            let o1 = B().order(g1.army)
            check("order ok, exact price", o1.ok && cw.money == m - 2500, $"{o1.reason} paid={m - cw.money}")
            let g3 = placeIn(PROV, used, 3)
            let m2 = cw.money
            let o3 = B().order(g3?.army)
            check("building already", !o3.ok && o3.reason == "building already" && cw.money == m2, $"{o3.reason} money diff={m2 - cw.money}")
            let fo = fortAt(P.x, P.y)
            let b = C.S().building?[PROV]
            check("fort with the army in it, no castle yet", fo != null && fo.army != null && C.castleOf(PROV) == null && b?.left == 5,
                $"{fo?.army?.unitCount} left={b?.left}")
            // second build, to be abandoned
            let g4 = placeIn(PROV2, used)
            let o4 = B().order(g4?.army)
            check("second order ok", o4.ok, o4.reason)
            P.x2 <- g4?.x
            P.y2 <- g4?.y
            P.step = "save"
            P.ticks = 0
        }
        else if (st == "save" && P.ticks >= 150 && P.ticks % 150 == 0) {
            let ok = ::game.save("claude_build_test")
            say($"save -> {ok}")
            if (ok) {
                P.step = "reload"
                P.ticks = 0
                say($"load -> {::game.load("claude_build_test.sav")}")
            }
            else if (P.ticks >= 900) {
                say("FAIL save refused 6 times")
                say("DONE")
                P.step = "done"
            }
        }
        else if (st == "reload" && P.ticks >= 250) {
            let b = C.S().building?[PROV]
            let fo = fortAt(P.x, P.y)
            check("build survives save/load", b?.left == 5 && fo != null && fo.army != null, $"left={b?.left} fort={fo?.army?.unitCount}")
            // abandon the second build: its army dies
            let f2 = fortAt(P.x2, P.y2)
            let a2 = f2?.army
            for (local i = (a2?.unitCount ?? 0) - 1; i >= 0; --i)
                try { a2.unit(i)?.kill() } catch (_e) {}
            for (local i = (f2?.characterCount ?? 0) - 1; i >= 0; --i)
                try { f2.characterAt(i)?.kill() } catch (_e) {}
            say($"second fort army killed; fort now {fortAt(P.x2, P.y2)?.army?.unitCount}")
            endTurn()
            P.step = "t1"
        }
        else if (st == "t1" && newTurn()) {
            let b = C.S().building?[PROV]
            let fo = fortAt(P.x, P.y)
            let ch = fo?.characterAt(0)
            check("counts down + locked", b?.left == 4 && (ch?.movementPoints ?? -1) == 0, $"left={b?.left} mp={ch?.movementPoints}")
            check("abandoned build gone", !(PROV2 in C.S().building) && fortAt(P.x2, P.y2) == null && C.castleOf(PROV2) == null)
            // the turn-start wiring is proven above; the rest calls the turn pass directly (no more end turns)
            ::stratMap.findRegion(PROV).settlement.changeOwner(U.factionNamed("slave"), true)
            B().pass()
            let bp = C.S().building?[PROV]
            check("paused while the main town is lost", bp?.left == 4 && bp?.paused, $"left={bp?.left} paused={bp?.paused}")
            ::stratMap.findRegion(PROV).settlement.changeOwner(cw, true)
            bp.left = 1
            B().pass()
            P.step = "t3"
            P.ticks = 0
        }
        else if (st == "t3" && P.ticks >= 400) {
            let s = C.castleOf(PROV)
            let near = s != null && (s.tileX - P.x) * (s.tileX - P.x) <= 4 && (s.tileY - P.y) * (s.tileY - P.y) <= 4
            check("castle finished", near && s.level == 1 && s.fortificationLevel >= 1 && s.buildingOfChain("castle_keep")?.levelName == "keep_motte",
                $"{s?.name} at ({s?.tileX},{s?.tileY}) lvl={s?.level} walls={s?.fortificationLevel} keep={s?.buildingOfChain("castle_keep")?.levelName}")
            check("army inside, no fort, entry gone", (s?.army?.unitCount ?? 0) >= 2 && fortAt(P.x, P.y) == null && !(PROV in C.S().building)
                && (C.S().prov?[PROV]?.built ?? false), $"garrison={s?.army?.unitCount} disp={s?.displayName}")
            say("DONE")
            P.step = "done"
        }
    }
    catch (e) {
        say($"FAIL threw {e} at step {st}")
        say("DONE")
        P.step = "done"
    }
})
