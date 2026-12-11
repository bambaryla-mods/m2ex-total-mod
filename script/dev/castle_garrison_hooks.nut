// DEV TEST (2026-11-30, plan docs/superpowers/plans/2026-11-30-evil-castle-garrisons.md Tasks 1-2) on
// saves/claude_garrison_test.sav (a copy of the user's Quicksave, turn 95). Ends 3 turns: back up saves/Autosave.sav
// first and restore it afterwards. Copy to script/ss63/dev_hooks.nut to run; DELETE after testing.
//   T1  sizes: a capital and a non-capital evil castle rise with 16 / 8; topUpEvil refills an evil castle once, never a
//       slave one, and a second call adds nothing
//   T2  3 real end turns: evil garrisons keep their units and have 0 movement at each CW turn start; a castle handed to
//       the Commonwealth is no longer pinned

let C = require("ss63.castles")
let D = require("ss63.castle_data")
let U = require("ss63.util")

let evilStuck = {}   // province -> pinned non-general units, read at the holder's own turn start (after the pin)
let evilFree = {}    // province -> non-general units still able to move then
local genLabel = null
local genProv = null
local genMoves = -1
let P = { step = "wait", ticks = 0, cwTurns = 0, atEnd = -1, pinned = [], cwProv = null, sizes = {}, slaveProv = null }

function say(msg) {
    error($"ss63.gtest: {msg}\n")
}
function check(tag, ok, info = "") {
    say($"{ok ? "PASS" : "FAIL"} {tag} {info}")
}
function count(prov) {
    return C.castleOf(prov)?.army?.unitCount ?? 0
}
function trimTo(prov, n) {
    let a = C.castleOf(prov)?.army
    while (a != null && a.valid && a.unitCount > n)
        a.unit(a.unitCount - 1).kill()
}
function moving(prov) {
    let a = C.castleOf(prov)?.army
    local m = 0
    for (local k = 0; k < (a?.unitCount ?? 0); ++k)
        if ((a.unit(k)?.movePoints ?? 0) > 0)
            m++
    return m
}
// non-general units with no movement (the pinned garrison) / with movement
function stuck(prov, wantMoving = false) {
    let a = C.castleOf(prov)?.army
    local m = 0
    for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
        let u = a.unit(k)
        if (u == null || (u.isGeneralUnit ?? 0) == 1)
            continue
        if (((u.movePoints ?? 0) > 0) == wantMoving)
            m++
    }
    return m
}
let LEADER = { forest = "Gor Herd", undead = "Grave guard", hell = "Hell Axe Marauders" }
function alive(name) {
    let f = U.factionNamed(name)
    return f != null && (f.settlementCount ?? 0) > 0
}

// an unrisen nation province whose zone faction lives, not ours; capital = true / false
function pick(capital, used) {
    foreach (p, d in D.prov) {
        if (!(d?.nation ?? false) || (d?.capital ?? false) != capital || p in C.S().prov || used.indexof(p) != null)
            continue
        let z = d?.zone
        if ((z != "forest" && z != "undead") || !alive(z))
            continue
        // the castle rises beside a main town we or its own holder hold (no third party storming it in the test)
        let own = ::stratMap.findRegion(p)?.faction?.name
        if (own != "commonwealth" && own != z)
            continue
        return { p, z }
    }
    return null
}

function phase1() {
    local hasApi = true
    try { C.garrisonSize } catch (_e) { hasApi = false }
    check("api garrisonSize/fillGarrison/topUpEvil", hasApi)
    let used = []
    let cap = pick(true, used)
    if (cap != null) used.append(cap.p)
    let small = pick(false, used)
    if (small != null) used.append(small.p)
    let other = pick(false, used)
    if (other != null) used.append(other.p)
    let sl = pick(false, used)
    if (cap == null || small == null || other == null || sl == null) {
        say($"FAIL no test provinces cap={cap?.p} small={small?.p} other={other?.p} slave={sl?.p}")
        return
    }
    foreach (x in [cap, small, other])
        C.rise(x.p, x.z, { mission = false })
    C.rise(sl.p, "slave", { mission = false })
    check("capital castle 16", count(cap.p) == 16, $"{cap.p} lvl={C.castleOf(cap.p)?.level} units={count(cap.p)}")
    check("small castle 8", count(small.p) == 8, $"{small.p} lvl={C.castleOf(small.p)?.level} units={count(small.p)}")
    if (hasApi) {
        check("garrisonSize capital", C.garrisonSize(C.castleOf(cap.p)) == 16)
        check("garrisonSize small", C.garrisonSize(C.castleOf(small.p)) == 8)
    }
    // top-up once: evil refilled, slave left alone, a second call adds nothing
    trimTo(small.p, 2)
    trimTo(sl.p, 2)
    C.S().garrisonV2 <- false
    local added = -1
    try { added = C.topUpEvil() } catch (e) { say($"FAIL topUpEvil threw {e}") }
    check("top-up evil refilled", count(small.p) == 8, $"units={count(small.p)} added={added}")
    check("top-up skips slave", count(sl.p) == 2, $"units={count(sl.p)}")
    local again = -1
    try { again = C.topUpEvil() } catch (e) { say($"FAIL topUpEvil(2) threw {e}") }
    check("top-up runs once", again == 0 && count(small.p) == 8, $"again={again} units={count(small.p)}")
    P.pinned = [cap.p, small.p]
    foreach (p in P.pinned)
        P.sizes[p] <- count(p)
    // a visitor in the small castle: 2 extra units above its 8 (as a general's field units merge in) must stay free,
    // and a general created on the castle tile (he takes the stack) must keep his movement
    let gs = C.castleOf(small.p)
    gs.army.createUnit(LEADER[small.z], 0, 0, 0, -1)
    gs.army.createUnit(LEADER[small.z], 0, 0, 0, -1)
    genProv = small.p
    local gch = null
    foreach (sub in [-1, 31]) {
        if (gch != null)
            break
        try { gch = gs.owner.createCharacter("named character", 30, "Test", "Warden", sub, "", gs.tileX, gs.tileY) } catch (e) { say($"createCharacter threw {e}") }
    }
    if (gch != null) {
        try { gch.createArmy() } catch (e) { say($"createArmy threw {e}") }
        genLabel = require("ss63.labels").ensureLabel(gch.record)
    }
    say($"visitor in {small.p}: general={genLabel} stack leader={gs.army?.leader?.record?.fullName} units={gs.army?.unitCount}")
    // handed to us: never pinned again
    let cw = ::game.campaign().factionByName("commonwealth")
    say($"changeOwner {other.p} -> {C.castleOf(other.p)?.changeOwner(cw, true)}")
    P.cwProv = other.p
    if (hasApi)
        check("pinEvil skips non-evil", C.pinEvil(cw) == 0 && C.pinEvil(::game.campaign().factionByName("slave")) == 0)
    // prices.healStuck: a CW castle frozen by nothing thaws on sync; under an active Sejm freeze it stays frozen
    let ours = C.castleOf(other.p)
    let ord = ::persistent.orders
    let keepUntil = ord.freezeUntil
    ord.freezeUntil = ::game.campaign().turnNumber + 5
    ours.recruitPoolFrozen = true
    require("ss63.prices").sync()
    check("healStuck waits for the Sejm freeze", ours.recruitPoolFrozen == true)
    ord.freezeUntil = keepUntil
    require("ss63.prices").sync()
    check("healStuck thaws a stuck castle", ours.recruitPoolFrozen == false)
    say($"test castles: pinned {P.pinned}, cw {P.cwProv}, slave {sl.p}")
}

function turnChecks() {
    foreach (p in P.pinned) {
        let s = C.castleOf(p)
        check($"T{P.cwTurns} {p} kept units", count(p) >= P.sizes[p], $"owner={s?.owner?.name} units={count(p)}/{P.sizes[p]}")
        check($"T{P.cwTurns} {p} garrison pinned in its own turn", (evilStuck?[p] ?? -1) >= P.sizes[p], $"stuck={evilStuck?[p]}/{P.sizes[p]} free={evilFree?[p]}")
    }
    if (P.cwTurns == 1 && genProv != null) {
        say($"INFO T1 test general movementPoints={genMoves} (the engine puts no created general inside the castle; leader rule is code-only)")
        check("T1 units above the garrison stay free", (evilFree?[genProv] ?? 0) >= 2, $"free={evilFree?[genProv]}")
    }
    let s = C.castleOf(P.cwProv)
    check($"T{P.cwTurns} {P.cwProv} (ours) free", s?.owner?.name != "commonwealth" || count(P.cwProv) == 0 || moving(P.cwProv) > 0,
        $"owner={s?.owner?.name} moving={moving(P.cwProv)}/{count(P.cwProv)}")
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name == "commonwealth")
        P.cwTurns++
    foreach (p in P.pinned)
        if (C.castleOf(p)?.owner?.name == e?.faction?.name) {
            evilStuck[p] <- stuck(p)
            evilFree[p] <- stuck(p, true)
            if (p == genProv && genLabel != null)
                genMoves = ::game.campaign().findCharacterByLabel(genLabel)?.character?.movementPoints ?? -1
        }
})

function endTurn() {
    P.atEnd = P.cwTurns
    ::ui.events.clear()
    say($"endTurn -> {::ui.endTurn()}")
    P.ticks = 0
}

::events.on("campaignTick", function(...) {
    if (::game.localFaction() == null)
        return
    ++P.ticks
    if (P.step == "wait" && P.ticks >= 250) {
        try { phase1() } catch (e) { say($"FAIL phase1 threw {e}") }
        P.step = "turns"
        P.left <- 3
        endTurn()
        return
    }
    if (P.step != "turns")
        return
    if (P.cwTurns == P.atEnd) {
        if (P.ticks % 3000 == 0 && ::ui.canEndTurn()) {
            ::ui.events.clear()
            say($"stuck? endTurn -> {::ui.endTurn()}")
        }
        return
    }
    if (P.ticks < 300)
        return
    try { turnChecks() } catch (e) { say($"FAIL turnChecks threw {e}") }
    if (--P.left > 0)
        endTurn()
    else {
        P.step = "done"
        say("DONE")
    }
})
