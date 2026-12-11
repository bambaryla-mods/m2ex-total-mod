// Player-built castles (CORE module, 2026-11-27; docs/features/2026-11-27-castle-placement-rework-design.md 6.3).
//
// Outside the nation provinces (where castles rise by themselves, castles.nut) the player raises castles: a
// Commonwealth general's army standing in a province whose main town we hold pays 2,500 (5,000 in a realm-capital
// province) and digs in on its own tile. User 2026-11-27: the castle goes on the army's own tile, "like a fort"; it
// takes 5 turns; the army is building and cannot move; same upkeep as the automatic castles (the Keep's).
//
// How (probes 2026-11-27, ledger .superpowers/sdd/2026-11-27-castle-placement-rework/progress.md):
//   order   pay, Character.createFort() under the general - the building site (the engine's own fort charge of the
//           culture is credited back, so the price stays 2,500 / 5,000). The stack is now fort.army.
//   pass    at every Commonwealth turn start: the fort gone or not ours = abandoned (forts can be deleted, secondary
//           settlements cannot: nothing stays on the map); main town lost = paused; else count down and re-lock
//           (movementPoints 0 - a moveTo is then refused).
//   finish  turn 5: the stack steps one tile off (fort.army.moveTo) - an empty fort is deleted (fort_teardown, or here);
//           then foundSettlement(level 1, or 3 in a realm-capital province) on the freed tile (else within 2), the Keep,
//           the stack back in. A full refusal refunds the price.
//
// State: ::persistent.castles.building[prov] = { name, left, level, cost, x, y, paused, phase }

let U = require("ss63.util")
let C = require("ss63.castles")
let D = require("ss63.castle_data")

const CW = "commonwealth"
const COST_MOTTE = 2500
const COST_CASTLE = 5000
const BUILD_TURNS = 5

let armies = {}   // prov -> the building stack while it steps out for the swap (never saved: an engine reference)
let waits = {}    // prov -> campaign ticks the swap has waited for the empty fort to go
const SWAP_WAIT = 300
const SETTLE = 60       // campaign ticks between the step off and the founding

function say(msg) {
    error($"ss63.castle_build: {msg}\n")
}

function builds() {
    return C.S().building
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function letter(key, picture, title, body, x, y) {
    try { require("ss63.letters").send(key, picture, title, body, { annal = "realm", x, y }) }
    catch (e) { say($"letter failed: {e}") }
}

function fortAt(x, y) {
    let cw = U.factionNamed(CW)
    for (local k = 0; k < (cw?.fortCount ?? 0); ++k) {
        let fo = cw.fort(k)
        if (fo != null && fo.x == x && fo.y == y)
            return fo
    }
    return null
}

// a tile next to which the engine refuses a settlement
function crowded(t) {
    return t != null && (t.hasSettlement || t.hasFort || t.hasPort || t.hasWatchtower)
}

function badGround(x, y) {
    let t = ::stratMap.tile(x, y)
    if (t == null || !t.isLand || t.isImpassable || t.hasRiver)
        return true
    for (local i = -1; i <= 1; ++i)
        for (local j = -1; j <= 1; ++j)
            if ((i != 0 || j != 0) && crowded(::stratMap.tile(x + i, y + j)))
                return true
    return false
}

// the engine's own fort check for this stack (fieldConstructionTest 0 = fort): "" when it would raise one. The price is
// checked separately (the fort's own 500 is covered by it and given back).
function engineRefusal(army) {
    local r = null
    try { r = army.fieldConstructionTest(0) } catch (_e) { return "" }
    let E = ::Enum.FieldConstruction
    if (r == E.ok || r == E.notEnoughMoney)
        return ""
    if (r == E.notNamedCharacter)
        return "needs a named general"
    if (r == E.noGeneral)
        return "no general"
    if (r == E.sieging)
        return "besieging"
    if (r == E.inSeaRegion)
        return "at sea"
    if (r == E.inEnemyTerritory)
        return "in enemy territory"
    if (r == E.invalidTile)
        return "bad ground"
    return "the engine will not raise a fort here"
}

// --- queries ----------------------------------------------------------------------------------------------------------
// { ok, reason, cost, prov }; reason "" when ok
function canBuild(army) {
    let out = { ok = false, reason = "no general", cost = 0, prov = null }
    if (army == null || !army.valid)
        return out
    if (army.isNavy ?? false) {
        out.reason = "at sea"
        return out
    }
    let t = ::stratMap.tile(army.tileX, army.tileY)
    if (t != null && (t.hasSettlement || t.hasFort)) {
        out.reason = "inside a settlement or fort"
        return out
    }
    let ch = army.leader
    if (ch == null || ch.faction?.name != CW)
        return out
    if (t == null || !t.isLand) {
        out.reason = "at sea"
        return out
    }
    let reg = ::stratMap.region(t.regionId)
    let prov = reg?.name
    out.prov = prov
    out.cost = (D.prov?[prov]?.capital ?? false) ? COST_CASTLE : COST_MOTTE
    if (reg?.faction?.name != CW)
        out.reason = "not our province"
    else if (C.isNationProv(prov))
        out.reason = "nation province"
    else if ((prov in C.S().prov) || C.castleOf(prov) != null)
        out.reason = "has a castle"
    else if (prov in builds())
        out.reason = "building already"
    else if (engineRefusal(army) != "")
        out.reason = engineRefusal(army)
    else if (badGround(t.x, t.y))
        out.reason = "bad ground"
    else if ((ch.faction.money ?? 0) < out.cost)
        out.reason = "too poor"
    else {
        out.ok = true
        out.reason = ""
    }
    return out
}

// [{ prov, name, left, paused, x, y }]
function buildsList() {
    let out = []
    foreach (p, b in builds())
        out.append({ prov = p, name = b.name, left = b.left, paused = b?.paused ?? false, x = b.x, y = b.y })
    out.sort(@(a, b) a.prov <=> b.prov)
    return out
}

// --- ordering -----------------------------------------------------------------------------------------------------------
function lock(fo) {
    for (local i = 0; i < (fo?.characterCount ?? 0); ++i) {
        let ch = fo.characterAt(i)
        if (ch != null)
            try { U.setMovement(ch, 0.0) } catch (_e) {}
    }
}

// { ok, reason }
function order(army) {
    let c = canBuild(army)
    if (!c.ok)
        return { ok = false, reason = c.reason }
    let ch = army.leader
    let f = ch.faction
    let x = army.tileX
    let y = army.tileY
    let main = ::stratMap.findRegion(c.prov)?.settlement
    // the fort first (the engine wants its own 500 in the treasury), then the price: the whole cost, the engine's
    // charge taken back
    let before = f.money
    let fo = ch.createFort()
    if (fo == null) {
        f.money = before
        say($"{c.prov}: createFort refused at ({x},{y}), nothing charged")
        return { ok = false, reason = "the fort could not be raised" }
    }
    f.money = before - c.cost
    lock(fo)
    let level = (D.prov?[c.prov]?.capital ?? false) ? 3 : 1
    builds()[c.prov] <- { name = $"{main?.name ?? c.prov}_Castle", left = BUILD_TURNS, level, cost = c.cost, x, y, paused = false, phase = "build" }
    say($"{c.prov}: castle ordered at ({x},{y}) for {c.cost}, level {level}, {BUILD_TURNS} turns")
    return { ok = true, reason = "" }
}

// --- the turn -----------------------------------------------------------------------------------------------------------
function abandon(prov, b, why) {
    builds().$rawdelete(prov)
    say($"{prov}: castle build abandoned ({why})")
    let shown = C.castleTitle(prov)
    letter($"castle_build_lost_{prov}_{turnNow()}", "faction_troubled", $"The {shown} will not be built",
        $"The works at the {shown} are lost: {why}. What was spent on them is gone.", b.x, b.y)
}

function refuse(prov, b) {
    builds().$rawdelete(prov)
    let f = U.factionNamed(CW)
    f.money = f.money + b.cost
    say($"{prov}: no settlement site at or near ({b.x},{b.y}); refunded {b.cost}")
    let shown = C.castleTitle(prov)
    letter($"castle_build_refused_{prov}_{turnNow()}", "faction_troubled", $"No ground for the {shown}",
        $"When the walls were to go up, the ground at the {shown} would not take them. The {b.cost} florins have been returned.", b.x, b.y)
}

// lock whoever is in the fort at (x, y) once the stack has walked back in (a few ticks later)
function relockJob(x, y) {
    local ticks = 0
    return function() {
        if (++ticks < SETTLE)
            return false
        lock(fortAt(x, y))
        return true
    }
}

// the stack steps off, the fort goes, the castle is founded on the freed tile and the stack goes in. Returns false while
// waiting (whenSafe re-queues it): for the step off to finish and the empty fort to go - founding while the stack is
// still moving off the tile crashed the game (test 2026-11-27), so the ground only changes once it has settled.
function swap(prov) {
    let b = builds()?[prov]
    if (b == null)
        return true
    let cw = U.factionNamed(CW)
    let fo = fortAt(b.x, b.y)
    if (fo != null && fo.army != null && !(prov in armies)) {
        local off = null
        for (local i = -1; i <= 1 && off == null; ++i)
            for (local j = -1; j <= 1 && off == null; ++j) {
                let t = ::stratMap.tile(b.x + i, b.y + j)
                if ((i != 0 || j != 0) && t != null && t.isLand && !t.isImpassable && !crowded(t) && t.characterCount == 0)
                    off = t
            }
        if (off == null) {
            say($"{prov}: no free tile next to the fort; trying next turn")
            b.phase = "build"
            b.left = 1
            return true
        }
        // the lock (movementPoints 0) would refuse the step off: give the builders their legs back first
        for (local i = 0; i < fo.characterCount; ++i) {
            let ch = fo.characterAt(i)
            if (ch != null)
                try { U.setMovement(ch, ch.movementPointsPerTurn ?? 1.0) } catch (_e) {}
        }
        armies[prov] <- fo.army.moveTo(off.x, off.y, false)
        waits[prov] <- 0
        return false
    }
    waits[prov] <- (waits?[prov] ?? 0) + 1
    let still = fortAt(b.x, b.y)
    if (still != null && still.army == null && still.characterCount == 0)
        try { cw.deleteFort(still) } catch (_e) {}
    if (fortAt(b.x, b.y) != null || waits[prov] < SETTLE) {
        if (waits[prov] < SWAP_WAIT)
            return false
        say($"{prov}: the fort would not clear (army {fortAt(b.x, b.y)?.army?.unitCount}, {fortAt(b.x, b.y)?.characterCount} inside); the army goes back in, trying again next turn")
        waits.$rawdelete(prov)
        let a = armies?[prov]
        if (prov in armies)
            armies.$rawdelete(prov)
        // the stack stepped off: back into its fort, and locked once it is in (review 2026-11-27)
        if (a != null && a.valid && fortAt(b.x, b.y)?.army == null) {
            try { a.moveTo(b.x, b.y, true) } catch (e) { say($"{prov}: back into the fort failed: {e}") }
            U.whenSafe("castle_build.relock", relockJob(b.x, b.y))
        }
        b.phase = "build"
        b.left = 1
        return true
    }
    waits.$rawdelete(prov)
    local s = cw.foundSettlement(b.x, b.y, b.name, b.level, true, true)
    for (local i = -2; i <= 2 && s == null; ++i)
        for (local j = -2; j <= 2 && s == null; ++j)
            if ((i != 0 || j != 0) && !badGround(b.x + i, b.y + j))
                s = cw.foundSettlement(b.x + i, b.y + j, b.name, b.level, true, true)
    if (s == null) {
        refuse(prov, b)
        return true
    }
    let keep = s.createBuilding(C.KEEP_LEVELS[C.keepIndex(s.level)])
    let main = ::stratMap.findRegion(prov)?.settlement
    s.displayName = C.castleTitle(prov, main)
    let army = armies?[prov]
    if (prov in armies)
        armies.$rawdelete(prov)
    if (army != null && army.valid && (s.army == null || s.army.index != army.index))
        try { army.moveTo(s.tileX, s.tileY, true) } catch (e) { say($"{prov}: back in failed: {e}") }
    C.S().prov[prov] <- { name = b.name, holder = CW, risen = turnNow(), built = true }
    builds().$rawdelete(prov)
    say($"{prov}: castle finished: {s.name} lvl {s.level} at ({s.tileX},{s.tileY}), keep {keep?.levelName}, garrison {s.army?.unitCount}")
    letter($"castle_build_done_{prov}", "settlement_taken", $"The {C.castleTitle(prov, main)} stands",
        $"The walls are up and the garrison is in. The {C.castleTitle(prov, main)} raises volunteers now, and costs its upkeep like any castle.", s.tileX, s.tileY)
    try { require("ss63.city_names").refresh() } catch (_e) {}
    C.convertCulture()
    return true
}

function swapJob(prov) {
    return @() swap(prov)
}

function pass() {
    foreach (prov, b in clone builds()) {
        if ((b?.phase ?? "build") == "swap")
            continue
        let fo = fortAt(b.x, b.y)
        if (fo == null || fo.army == null) {
            abandon(prov, b, "the army that was building them is gone")
            continue
        }
        if (::stratMap.findRegion(prov)?.settlement?.owner?.name != CW) {
            lock(fo)    // still building: the army stays (review 2026-11-27)
            b.paused = true
            say($"{prov}: build paused, main town not ours ({b.left} left)")
            continue
        }
        b.paused = false
        b.left--
        lock(fo)
        if (b.left > 0)
            continue
        b.phase = "swap"
        U.whenSafe("castle_build.swap", swapJob(prov))
    }
}

// a load with a swap half done (the job queue is not saved): pick it up again
U.onMapReady("castle_build", function() {
    foreach (prov, b in builds())
        if ((b?.phase ?? "") == "swap")
            U.whenSafe("castle_build.swap", swapJob(prov))
})

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f != null && f.name == CW && f.name == ::game.localFaction()?.name)
        U.whenSafe("castle_build", pass)
})

return { canBuild, order, pass, buildsList, COST_MOTTE, COST_CASTLE, BUILD_TURNS }
