// DEV E2E (2026-11-27, plan docs/superpowers/plans/2026-11-27-castle-placement-rework.md Task 6). saves/claude_test.sav
// (turn 1, no castle state yet - what a new campaign has):
//   T1  Curland (no nation) and Belgrade (Serbia, nation) pass to the Commonwealth; a player castle ordered in Curland
//   T2  (real end turn) the owner snapshot arms a countdown for Belgrade only; Belgrade forced to rise next turn, the
//       Curland works set to finish next turn
//   T3  (real end turn) Belgrade's castle stands at/near its map site; Curland's player castle is finished; no
//       countdown or automatic castle for Curland
// Ends 2 turns: restore saves/Autosave.sav afterwards. Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.

let C = require("ss63.castles")
let D = require("ss63.castle_data")

function say(msg) {
    error($"ss63.e2e: {msg}\n")
}

function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}

const OTHER = "Curland_Province"
const NATION = "Belgrade_Province"
let P = { step = "wait", ticks = 0, cwTurns = 0, atEnd = 0 }

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == ::game.localFaction()?.name)
        P.cwTurns++
})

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
    try { require("ss63.map_overlays").mapOn.set(false) } catch (_e) {}
}

function freeTile(reg, cx, cy, minR, maxR) {
    for (local rad = minR; rad <= maxR; ++rad)
        for (local dx = -rad; dx <= rad; ++dx)
            for (local dy = -rad; dy <= rad; ++dy) {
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
                if (clear && dx * dx + dy * dy >= minR * minR)
                    return t
            }
    return null
}

function endTurn() {
    answerSchools()
    P.atEnd = P.cwTurns
    ::ui.events.clear()
    say($"endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}

function newTurn() {
    if (P.cwTurns == P.atEnd) {
        if (P.ticks % 1500 == 0 && ::ui.canEndTurn()) {
            answerSchools()
            ::ui.events.clear()
            say($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return false
    }
    return P.ticks > 400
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
            foreach (p in [OTHER, NATION])
                ::stratMap.findRegion(p).settlement.changeOwner(cw, true)
            let reg = ::stratMap.findRegion(OTHER)
            local ch = null
            for (local a = 0; a < cw.armyCount && ch == null; ++a) {
                let l = cw.army(a)?.leader
                if (l != null && l.settlement == null && l.fort == null)
                    ch = l
            }
            let t = freeTile(reg, reg.settlement.tileX, reg.settlement.tileY, 5, 12)
            ch.relocate(t.x, t.y)
            let r = require("ss63.castle_build").order(ch.army)
            check("T1 player castle ordered in Curland", r.ok, r.reason)
            endTurn()
            P.step = "t2"
        }
        else if (st == "t2" && newTurn()) {
            let cm = ::stratMap.findRegion(OTHER).settlement
            say($"T2 Curland owner={cm.owner?.name}")
            if (cm.owner?.name != cw.name)
                say($"T2 Curland lost during the AI turns; handed back -> {cm.changeOwner(cw, true)}")
            let due = C.S().due
            check("T2 countdown for the nation province only", (NATION in due) && !(OTHER in due), $"due: {", ".join(due.keys())}")
            if (NATION in due)
                due[NATION].turn = ::game.campaign().turnNumber + 1
            let b = C.S().building?[OTHER]
            check("T2 Curland works counting", b?.left == 4, $"left={b?.left}")
            if (b != null)
                b.left = 1
            endTurn()
            P.step = "t3"
        }
        else if (st == "t3" && newTurn()) {
            let cm = ::stratMap.findRegion(OTHER).settlement
            say($"T3 Curland owner={cm.owner?.name} works={C.S().building?[OTHER]?.left} paused={C.S().building?[OTHER]?.paused}")
            if (cm.owner?.name != cw.name) {
                say($"T3 Curland lost again; handed back -> {cm.changeOwner(cw, true)}; running the turn pass")
                require("ss63.castle_build").pass()
                P.step = "t3b"
                P.ticks = 0
                return
            }
            P.step = "t3b"
            P.ticks = 1000
        }
        else if (st == "t3b" && P.ticks >= 1000) {
            let site = D.prov[NATION].site
            let s = C.castleOf(NATION)
            let near = s != null && (s.tileX - site[0]) * (s.tileX - site[0]) <= 9 && (s.tileY - site[1]) * (s.tileY - site[1]) <= 9
            check("T3 Belgrade castle at its site", near, $"{s?.name} at ({s?.tileX},{s?.tileY}) site ({site[0]},{site[1]}) owner={s?.owner?.name} holder={C.S().prov?[NATION]?.holder}")
            let c = C.castleOf(OTHER)
            check("T3 Curland player castle finished", c != null && (C.S().prov?[OTHER]?.built ?? false) && !(OTHER in C.S().building) && (c.army?.unitCount ?? 0) > 0,
                $"{c?.name} lvl={c?.level} garrison={c?.army?.unitCount}")
            check("T3 no automatic castle business for Curland", !(OTHER in C.S().due) && (C.S().prov?[OTHER]?.holder ?? "") == "commonwealth",
                $"due={OTHER in C.S().due} holder={C.S().prov?[OTHER]?.holder}")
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
