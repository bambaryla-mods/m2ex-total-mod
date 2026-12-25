// Player-built outposts (CORE module, 2026-11-27; docs/features/2026-11-27-castle-placement-rework-design.md 6.3).
//
// Since 2026-12-18 the works raise any of the seven kinds of outpost_rules.nut under a name the player types (Build menu,
// build_menu.nut). A fortress is the castle described below; the six open kinds dig in the same way and are founded as a
// village without walls (outposts.register). Each kind costs 2,500, a fortress in a realm-capital province 5,000.
//
// Castles rise by themselves only as a foreign legion's headquarters (castles.nut); anywhere else the player raises them: a
// Commonwealth general's army standing in a province whose main town we hold pays 2,500 (5,000 in a realm-capital
// province) and digs in on its own tile. User 2026-11-27: the castle goes on the army's own tile, "like a fort"; it
// took 5 turns; since 2026-12-24 (user) the army needs 10 points, chevrons + 1 a unit as in scars.nut, and builds in 5 turns,
// one less for every 5 points more, down to 1 (outpost_rules.workTurns). It cannot move meanwhile, nor can its units leave; same upkeep as the automatic castles (the Keep's).
//
// How (probes 2026-11-27, ledger .superpowers/sdd/2026-11-27-castle-placement-rework/progress.md):
//   order   pay, Character.createFort() under the general - the building site (the engine's own fort charge of the
//           culture is credited back, so the price stays 2,500 / 5,000). The stack is now fort.army.
//   pass    at every Commonwealth turn start: the fort gone or not ours = abandoned (forts can be deleted, secondary
//           settlements cannot: nothing stays on the map); main town lost = paused; else count down and re-lock
//           (movementPoints 0 - a moveTo is then refused; the units' own points too, so none can be led out).
//   finish  last turn: the stack steps one tile off (fort.army.moveTo) - an empty fort is deleted (fort_teardown, or here);
//           then foundSettlement(level 1, or 3 in a realm-capital province) on the freed tile (else the nearest within 2
//           IN THE SAME PROVINCE), the Keep,
//           the stack back in. A full refusal refunds the price.
//
// Since 2026-12-24 (user): one fortress per province; one foundry, monastery and mustering grounds per region (outpost_rules
// LIMIT, works under way count; what already stood stays). Villages, inns and manors are not limited. They cannot touch another settlement or fort. The
// engine raises a fort on a border or dense forest tile but no settlement: canBuild refuses those, or the castle slid into
// the next province.
//
// State: ::persistent.castles.building[key] = { name, left, level, cost, x, y, paused, phase }

let U = require("ss63.util")
let C = require("ss63.castles")
let D = require("ss63.castle_data")
let O = require("ss63.outposts")
let R = require("ss63.outpost_rules")

const CW = "commonwealth"

let armies = {}   // key -> the building stack while it steps out for the swap (never saved: an engine reference)
let waits = {}    // key -> { ticks, clear }: campaign ticks the swap has run, and those since the stack left the fort
const SWAP_WAIT = 300
const SETTLE = 60       // campaign ticks between two step-off orders, and between the step off and the founding

function say(msg) {
    error($"ss63.castle_build: {msg}\n")
}

function builds() {
    return C.S().building
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

// the name of works: typed by the player; works from before 2026-12-18 are castles without one
function shownOf(key, b) {
    return b?.shown ?? C.castleTitle(key)
}

function kindOf(b) {
    return b?.kind ?? "fortress"
}

// the main town's English name
function townOf(prov) {
    return D.prov?[prov]?.name ?? ::stratMap.findRegion(prov)?.settlement?.name ?? prov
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

function denseForest(t) {
    return t.groundType == ::Enum.StrategyGroundType.denseForest
}

// no settlement can stand on the tile
function badGround(x, y) {
    let t = ::stratMap.tile(x, y)
    if (t == null || !t.isLand || t.isImpassable || t.hasRiver || t.isBorder || denseForest(t))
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

// "" or why no more of this kind may be raised: outpost_rules.LIMIT, over what we hold and what we are building
function limitReason(kindId, prov) {
    let by = R.LIMIT?[kindId]
    if (by == null || prov == null)
        return ""
    let regionOf = @(p) U.realms().byProvince?[p]?.name ?? p
    let same = by == "province" ? @(p) p == prov : @(p) regionOf(p) == regionOf(prov)
    let provs = O.held(kindId).map(@(s) ::stratMap.region(s.regionId)?.name)
    foreach (key, b in builds())
        if (kindOf(b) == kindId)
            provs.append(C.provOf(key))
    if (provs.findindex(@(p) p != null && same(p)) == null)
        return ""
    return $"only one {R.kindOf(kindId).label.tolower()} per {by}"
}

// --- queries ----------------------------------------------------------------------------------------------------------
// { ok, reason, cost, prov, points, turns }; reason "" when ok
function canBuild(army, kindId = "fortress") {
    let out = { ok = false, reason = "no general", cost = 0, prov = null, points = 0, turns = 0 }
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
    out.cost = R.cost(kindId, D.prov?[prov]?.capital ?? false)
    out.points = require("ss63.scars").armyPoints(army)
    out.turns = R.workTurns(out.points)
    if (reg?.faction?.name != CW)
        out.reason = "not our province"
    else if (limitReason(kindId, prov) != "")
        out.reason = limitReason(kindId, prov)
    else if (out.turns == 0)
        out.reason = $"the army is too weak, {out.points} of {R.WORK_POINTS} points"
    else if (engineRefusal(army) != "")
        out.reason = engineRefusal(army)
    else if (t.isBorder)
        out.reason = "on the province border"
    else if (denseForest(t))
        out.reason = "dense forest"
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

// [{ prov, kind, title, name, left, paused, x, y }]
function buildsList() {
    let out = []
    foreach (key, b in builds())
        out.append({ prov = C.provOf(key), kind = kindOf(b), title = shownOf(key, b), name = b.name, left = b.left, paused = b?.paused ?? false, x = b.x, y = b.y })
    out.sort(@(a, b) a.prov <=> b.prov || a.title <=> b.title)
    return out
}

// --- ordering -----------------------------------------------------------------------------------------------------------
function lock(fo) {
    if (fo?.army != null)
        try { require("ss63.freeze").zeroArmy(fo.army) } catch (e) { say($"lock failed: {e}") }
    for (local i = 0; i < (fo?.characterCount ?? 0); ++i) {
        let ch = fo.characterAt(i)
        if (ch != null)
            try { U.setMovement(ch, 0.0) } catch (_e) {}
    }
}

// { ok, reason }; an empty name gets the first one outpost_names.nut proposes
function order(army, kindId = "fortress", name = "") {
    let c = canBuild(army, kindId)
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
    let castle = kindId == "fortress"
    let level = !castle ? 0 : (D.prov?[c.prov]?.capital ?? false) ? 3 : 1
    let typed = R.cleanName(name)
    let shown = typed != "" ? typed : require("ss63.outpost_names").proposals(kindId, c.prov, ch)[0]
    let key = castle ? C.nextKey(c.prov) : O.nextKey(c.prov)
    let internal = castle ? C.nameFor(key, main?.name ?? c.prov) : $"{main?.name ?? c.prov}_{key.slice(key.indexof("@") + 1)}_{kindId}"
    builds()[key] <- { name = internal, kind = kindId, shown, left = c.turns, level, cost = c.cost, x, y, paused = false, phase = "build" }
    say($"{key}: {kindId} ordered at ({x},{y}) for {c.cost}, level {level}, {c.turns} turns, {c.points} points")
    return { ok = true, reason = "" }
}

// --- the turn -----------------------------------------------------------------------------------------------------------
function abandon(prov, b, why) {
    builds().$rawdelete(prov)
    say($"{prov}: {kindOf(b)} works abandoned ({why})")
    let shown = shownOf(prov, b)
    letter($"castle_build_lost_{prov}_{turnNow()}", "faction_troubled", $"{shown} will not be built",
        $"The works on the {R.kindOf(kindOf(b)).label.tolower()} {shown} are lost: {why}. What was spent on them is gone.", b.x, b.y)
}

function refuse(prov, b) {
    builds().$rawdelete(prov)
    let f = U.factionNamed(CW)
    f.money = f.money + b.cost
    say($"{prov}: no settlement site at or near ({b.x},{b.y}); refunded {b.cost}")
    let shown = shownOf(prov, b)
    letter($"castle_build_refused_{prov}_{turnNow()}", "faction_troubled", $"No ground for {shown}",
        $"When the {R.kindOf(kindOf(b)).label.tolower()} was to go up, the ground chosen for {shown} would not take it. The {b.cost} florins have been returned.", b.x, b.y)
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

// the tiles to try: the fort's own, then the nearest within 2, never one of another province
function sites(key, b) {
    let rid = ::stratMap.findRegion(C.provOf(key))?.index
    let out = []
    for (local i = -2; i <= 2; ++i)
        for (local j = -2; j <= 2; ++j) {
            let t = ::stratMap.tile(b.x + i, b.y + j)
            if (t != null && t.regionId == rid && ((i == 0 && j == 0) || !badGround(t.x, t.y)))
                out.append({ x = t.x, y = t.y, d = i * i + j * j })
        }
    out.sort(@(p, q) p.d <=> q.d || p.x <=> q.x || p.y <=> q.y)
    return out
}

// the tiles next to the works the stack can step on, open ground first, fords last. A river away from its ford and dense
// forest take no army (test 2026-12-18).
function offTiles(b) {
    let out = []
    for (local i = -1; i <= 1; ++i)
        for (local j = -1; j <= 1; ++j) {
            let t = ::stratMap.tile(b.x + i, b.y + j)
            if ((i != 0 || j != 0) && t != null && t.isLand && !t.isImpassable && !crowded(t) && t.characterCount == 0
                    && (!t.hasRiver || t.hasCrossing) && !denseForest(t))
                out.append({ x = t.x, y = t.y, ford = t.hasRiver ? 1 : 0 })
        }
    out.sort(@(p, q) p.ford <=> q.ford || p.x <=> q.x || p.y <=> q.y)
    return out
}

// orders the stack in the fort onto a neighbouring tile, the n-th time onto the n-th one; false when there is none
function stepOff(prov, b, fo, n) {
    let off = offTiles(b)
    if (off.len() == 0)
        return false
    // the lock (movementPoints 0) would refuse the step off: give the builders their legs back first, the units before the
    // characters (writing a unit's points rebuilds its general's)
    let full = fo.army.leader?.movementPointsPerTurn ?? 1.0
    for (local i = 0; i < fo.army.unitCount; ++i) {
        let u = fo.army.unit(i)
        if (u != null && (u.movePoints ?? 0) < full)
            try { u.movePoints = full } catch (e) { say($"{prov}: unit points: {e}") }
    }
    for (local i = 0; i < fo.characterCount; ++i) {
        let ch = fo.characterAt(i)
        if (ch != null)
            try { U.setMovement(ch, ch.movementPointsPerTurn ?? 1.0) } catch (_e) {}
    }
    armies[prov] <- fo.army.moveTo(off[n % off.len()].x, off[n % off.len()].y, false)
    return true
}

// The fort reads empty as soon as the step off is ordered, but stacks walk one after another: with several works finishing
// in one turn the later ones still stand on their tile. Founding under a stack swallows it and leaves its general as
// governor when he marches on, and the map then does not draw him (2026-12-24, Cato and Rostam).
function occupied(b) {
    let t = ::stratMap.tile(b.x, b.y)
    return t != null && (t.hasArmy || t.characterCount > 0)
}

// the fort is gone and its stack still stands there (order swallowed, or a load in between): order it off again
function stepOffAgain(prov, b, n) {
    let ch = ::stratMap.tile(b.x, b.y)?.character
    let army = ch?.army
    let off = offTiles(b)
    if (army == null || ch.faction?.name != CW || off.len() == 0)
        return
    let full = ch.movementPointsPerTurn ?? 1.0
    for (local i = 0; i < army.unitCount; ++i) {
        let u = army.unit(i)
        if (u != null && (u.movePoints ?? 0) < full)
            try { u.movePoints = full } catch (e) { say($"{prov}: unit points: {e}") }
    }
    try { U.setMovement(ch, full) } catch (_e) {}
    let t = off[n % off.len()]
    armies[prov] <- army.moveTo(t.x, t.y, false)
}

// a governor who is not in his town: left behind by the founding bug above. The post is cleared; he is drawn again from
// his next march on.
function clearStaleGovernors() {
    let cw = U.factionNamed(CW)
    for (local i = 0; i < (cw?.settlementCount ?? 0); ++i) {
        let s = cw.settlement(i)
        let g = s?.governor
        if (g == null || !g.valid || (g.x == s.tileX && g.y == s.tileY))
            continue
        s.governor = null
        say($"{s.name}: {g.record?.label} at {g.x},{g.y} was still its governor, post cleared: {s.governor == null}")
    }
}

// the builders march into their castle; a message that opens swallows the order, so it is given until they are in
function enterJob(prov, army, s) {
    local ticks = 0
    return function() {
        if (::ui.events.anyOpen())
            return false
        if (!army.valid || !s.valid || s.army?.index == army.index || ticks >= SWAP_WAIT)
            return true
        if (ticks++ % SETTLE == 0)
            try { army.moveTo(s.tileX, s.tileY, true) } catch (e) { say($"{prov}: back in failed: {e}") }
        return false
    }
}

// the stack steps off, the fort goes, the castle is founded on the freed tile and the stack goes in. Returns false while
// waiting (whenSafe re-queues it): for the step off to finish and the empty fort to go - founding while the stack is
// still moving off the tile crashed the game (test 2026-11-27), so the ground only changes once it has settled. A message
// that opens meanwhile swallows the order: it is given again until the stack is out.
function swap(prov) {
    let b = builds()?[prov]
    if (b == null)
        return true
    let cw = U.factionNamed(CW)
    if (!(prov in waits))
        waits[prov] <- { ticks = 0, clear = 0 }
    let w = waits[prov]
    let still = fortAt(b.x, b.y)
    if (still?.army != null) {
        w.clear = 0
        if (w.ticks++ % SETTLE == 0) {
            if (!stepOff(prov, b, still, w.ticks / SETTLE)) {
                say($"{prov}: no free tile next to the fort; trying next turn")
                waits.$rawdelete(prov)
                b.phase = "build"
                b.left = 1
                return true
            }
            return false    // never delete the fort in the tick of the order: its events are still under way (crash, test 2026-12-18)
        }
    }
    else if (occupied(b)) {
        w.clear = 0
        if (++w.ticks % SETTLE == 0 && still == null) {
            stepOffAgain(prov, b, w.ticks / SETTLE)
            return false    // no fort to go back to: wait for the tile, however long the queue of marching stacks is
        }
    }
    else {
        w.clear++
        w.ticks++
    }
    if (still != null && still.army == null && still.characterCount == 0)
        try { cw.deleteFort(still) } catch (_e) {}
    if (fortAt(b.x, b.y) != null || w.clear < SETTLE) {
        if (w.ticks < SWAP_WAIT || (still == null && occupied(b)))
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
    let kindId = kindOf(b)
    let castle = kindId == "fortress"
    local s = null
    foreach (t in sites(prov, b)) {
        s = cw.foundSettlement(t.x, t.y, b.name, b.level, castle, true)
        if (s != null)
            break
    }
    if (s == null) {
        refuse(prov, b)
        return true
    }
    let keep = castle ? s.createBuilding(C.KEEP_LEVELS[C.keepIndex(s.level)]) : null
    let shown = shownOf(prov, b)
    O.register(s, kindId, shown, C.provOf(prov))
    let army = armies?[prov]
    if (prov in armies)
        armies.$rawdelete(prov)
    if (army != null && army.valid)
        U.whenSafe("castle_build.enter", enterJob(prov, army, s))
    if (castle)
        C.S().prov[prov] <- { name = b.name, holder = CW, risen = turnNow(), built = true }
    builds().$rawdelete(prov)
    say($"{prov}: {kindId} finished: {s.name} lvl {s.level} at ({s.tileX},{s.tileY}), keep {keep?.levelName}, garrison {s.army?.unitCount}")
    letter($"castle_build_done_{prov}", "settlement_taken", $"{shown} stands", castle
        ? $"The walls are up and the garrison is in. {shown} raises volunteers now. Its upkeep grows with its keep, 70 to 270 florins a turn."
        : $"The last roof is on and the builders have moved in. {R.kindOf(kindId).effect} It has no walls: keep troops there.", s.tileX, s.tileY)
    try { require("ss63.city_names").refresh() } catch (_e) {}
    C.convertCulture()
    return true
}

// while a message scroll is open no army moves: the swap waits for the player to close it (the letter of one castle kept the
// builders of the next in their fort, test 2026-12-18)
function swapJob(prov) {
    return @() ::ui.events.anyOpen() ? false : swap(prov)
}

// another campaign is loaded: the stacks belong to the old one
::events.on("unloadCampaign", function(...) {
    armies.clear()
    waits.clear()
})

function pass() {
    foreach (prov, b in clone builds()) {
        if ((b?.phase ?? "build") == "swap")
            continue
        let fo = fortAt(b.x, b.y)
        if (fo == null || fo.army == null) {
            abandon(prov, b, "the army that was building them is gone")
            continue
        }
        if (::stratMap.findRegion(C.provOf(prov))?.settlement?.owner?.name != CW) {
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
    U.whenSafe("castle_build.governors", clearStaleGovernors)
    foreach (prov, b in builds())
        if ((b?.phase ?? "") == "swap")
            U.whenSafe("castle_build.swap", swapJob(prov))
})

::events.on("FactionTurnStart", function(e) {
    let f = e?.faction
    if (f != null && f.name == CW && f.name == ::game.localFaction()?.name) {
        foreach (_, b in builds())       // at once: pass waits for a quiet moment
            if ((b?.phase ?? "build") == "build")
                lock(fortAt(b.x, b.y))
        U.whenSafe("castle_build", pass)
    }
})

return { canBuild, limitReason, order, pass, buildsList, sites, badGround, townOf }
