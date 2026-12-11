// The battle ledger (CORE module, 2026-11-19; FEATURES_army.md 1.2). Turns each finished battle the Commonwealth fought
// into one plain record, so the army features (honours) do not each parse the battle. Subscribers: onBattle(name, fn(rec)).
//
// Per-unit rows come from the first source that works (recorded per row in `source`):
//   1 "stats"  BattleSide.armyStats(a).unitStats(k) read at PostBattle ("Battle only": may read empty there, probe P1)
//   2 "live"   the same rows copied every 60 battle ticks and at BattleFinished (fought battles only)
//   3 "snap"   the units as they were at PreBattlePanelOpen against now: men lost and chevrons gained only
// Guards: a record is kept only when a Commonwealth army stands within NEAR tiles of the battle tile, or a snapshotted
// unit changed (letters_world found battle side lists unreliable far from the player, 2026-11-18); and once per battle
// on a key WITHOUT the turn number (a stale battle.recent() replayed a turn later would pass util's own key).
//
// Unit keys: a numbered regiment's name stem ("3. Brygada Toruńska", the name without an honour suffix); a general's
// company "bg:<label>" (labels.ensureLabel), because unit_names renames bodyguards when their general is renamed.
//
//   rec = { key, turn, year, x, y, kind, auto, place = { internal, shown, gen }, enemies = [names],
//           cw = { side, result, success, D, R, E, ER, odds, cost,
//                  units = [ { key, name, type, isBg, general, start, end, killed, lost, routed, xpGained, source } ] } }

let U = require("ss63.util")

const CW = "commonwealth"
const NEAR = 2
const LIVE_EVERY = 60
const SEEN_KEEP = 32

function say(msg) {
    error($"ss63.ledger: {msg}\n")
}

function P() {
    return U.saved("ledger", { seen = [] })
}

let subs = []
function onBattle(name, fn) {
    subs.append({ name, fn })
}

// --- unit keys ------------------------------------------------------------------------------------------------------
let SUFFIXES = [" spod ", " of ", " ("]
function stemOf(name) {
    if (name == null)
        return ""
    local cut = name.len()
    foreach (s in SUFFIXES) {
        let i = name.indexof(s)
        if (i != null && i > 0 && i < cut)
            cut = i
    }
    return name.slice(0, cut)
}

function unitKey(u) {
    if (u == null || !u.valid)
        return null
    let g = u.general
    if (g != null) {
        let l = require("ss63.labels").ensureLabel(g.record)
        return l == "" ? null : $"bg:{l}"
    }
    let st = stemOf(u.name ?? "")
    return st == "" ? null : st
}

function isBgKey(key) {
    return key != null && key.len() > 3 && key.slice(0, 3) == "bg:"
}

function cwFaction() {
    return U.factionNamed(CW)
}

// the live unit with that key, or null (a few hundred units, once per call)
function findUnit(key) {
    let f = cwFaction()
    if (f == null || key == null)
        return null
    let isBg = isBgKey(key)
    let label = isBg ? key.slice(3) : null
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null)
            continue
        for (local i = 0; i < army.unitCount; ++i) {
            let u = army.unit(i)
            if (u == null || !u.valid)
                continue
            if (isBg) {
                if ((u.general?.record?.label ?? "") == label)
                    return u
            }
            else if (u.general == null && stemOf(u.name ?? "") == key)
                return u
        }
    }
    return null
}

// --- capture ----------------------------------------------------------------------------------------------------------
local snap = {}   // key -> { name, type, men, xp, army }  (prebattle)
local live = {}   // key -> row                             (fought battles)
local tick = 0

function cwSideOf(b, cwId) {
    for (local s = 0; s < b.sideCount; ++s)
        if (b.side(s)?.hasFaction(cwId))
            return s
    return -1
}

function rowOf(bu) {
    let u = bu.unit
    let key = unitKey(u)
    if (key == null)
        return null
    return {
        key, name = u?.name ?? "", type = u?.type?.name ?? "", isBg = u?.general != null,
        general = u?.general?.record?.displayName ?? "",
        start = bu.soldiersStart ?? 0, end = bu.soldiersEnd ?? 0, killed = bu.soldiersKilled ?? 0,
        lost = bu.soldiersLost ?? 0, routed = (bu.hasRouted ?? 0) != 0, xpGained = bu.experienceGained ?? 0
    }
}

function statRows(b, s) {
    let out = []
    let side = b.side(s)
    for (local a = 0; a < side.armyCount; ++a) {
        let st = side.armyStats(a)
        if (st == null)
            continue
        for (local k = 0; k < st.unitCount; ++k) {
            let bu = st.unitStats(k)
            if (bu == null)
                continue
            let r = rowOf(bu)
            if (r != null)
                out.append(r)
        }
    }
    return out
}

::events.on("PreBattlePanelOpen", function(...) {
    try {
        let f = cwFaction()
        let b = ::battle.recent()
        if (f == null || b == null)
            return
        try { require("ss63.unit_names").sweep() } catch (_e) {}
        let s = cwSideOf(b, f.id)
        if (s < 0)
            return
        snap = {}
        live = {}
        let side = b.side(s)
        for (local a = 0; a < side.armyCount; ++a) {
            let army = side.armySlot(a)?.army
            if (army == null || army.faction?.name != CW)
                continue
            for (local i = 0; i < army.unitCount; ++i) {
                let u = army.unit(i)
                let key = unitKey(u)
                if (key != null)
                    snap[key] <- { name = u.name ?? "", type = u.type?.name ?? "", men = u.soldiers, xp = u.experience ?? 0, army }
            }
        }
    }
    catch (e) {
        say($"snapshot failed: {e}")
    }
})

::events.on("PreBattleWithdrawal", function(...) {
    snap = {}
    live = {}
})

function copyLive() {
    let f = cwFaction()
    let b = ::battle.current()
    if (f == null || b == null)
        return
    let s = cwSideOf(b, f.id)
    if (s < 0)
        return
    foreach (r in statRows(b, s))
        live[r.key] <- r
}

::events.on("battleTick", function(...) {
    if (++tick % LIVE_EVERY != 0)
        return
    try { copyLive() } catch (e) { say($"live copy failed: {e}") }
})
::events.on("BattleFinished", function(...) {
    try { copyLive() } catch (e) { say($"final copy failed: {e}") }
})

// --- the record -----------------------------------------------------------------------------------------------------
function nearestSettlement(x, y) {
    let c = ::game.campaign()
    local best = null
    local bestD = 1 << 30
    for (local i = 0; i < c.settlementCount; ++i) {
        let s = c.settlement(i)
        if (s == null)
            continue
        let dx = s.tileX - x
        let dy = s.tileY - y
        let d = (dx < 0 ? -dx : dx) > (dy < 0 ? -dy : dy) ? (dx < 0 ? -dx : dx) : (dy < 0 ? -dy : dy)
        if (d < bestD) {
            bestD = d
            best = s
        }
    }
    return best
}

function placeOf(b) {
    local s = null
    if (b.conflictType == 3 || b.conflictType == 4)
        s = b.residence()?.settlement
    if (s == null)
        s = nearestSettlement(b.strategyX, b.strategyY)
    if (s == null)
        return { internal = "", shown = "", gen = null }
    let shown = require("ss63.city_names").baseOf(s) ?? s.name
    return { internal = s.name, shown, gen = require("ss63.city_genitive_data")?[shown] }
}

function cwNear(f, x, y) {
    for (local a = 0; a < f.armyCount; ++a) {
        let army = f.army(a)
        if (army == null || army.tileX == null)
            continue
        let dx = army.tileX - x
        let dy = army.tileY - y
        if (dx <= NEAR && dx >= -NEAR && dy <= NEAR && dy >= -NEAR)
            return true
    }
    return false
}

function snapRows() {
    let out = []
    foreach (key, s in snap) {
        let u = findUnit(key)
        let men = u?.soldiers ?? 0
        out.append({
            key, name = s.name, type = s.type, isBg = isBgKey(key), general = "",
            start = s.men, end = men, killed = 0, lost = s.men - men > 0 ? s.men - men : 0, routed = false,
            xpGained = u == null ? 0 : (u.experience ?? 0) - s.xp
        })
    }
    return out
}

function build(b, f) {
    let s = cwSideOf(b, f.id)
    if (s < 0)
        return null
    let x = b.strategyX
    let y = b.strategyY
    let ss = ::battle.sideStrength(s)
    let key = $"{x},{y}:{ss?.deployed}/{ss?.remaining}/{ss?.enemyDeployed}/{ss?.enemyRemaining}"
    let seen = P().seen
    if (seen.indexof(key) != null)
        return null
    if (!cwNear(f, x, y) && snap.len() == 0) {
        say($"skip (no CW near {x},{y})")
        return null
    }
    seen.append(key)
    if (seen.len() > SEEN_KEEP)
        seen.remove(0)

    local rows = statRows(b, s)
    local source = "stats"
    local useful = false
    foreach (r in rows)
        if (r.start > 0)
            useful = true
    if (!useful && live.len() > 0) {
        rows = []
        foreach (_k, r in live)
            rows.append(r)
        source = "live"
    }
    else if (!useful) {
        rows = snapRows()
        source = "snap"
    }
    foreach (r in rows)
        r.source <- source

    let side = b.side(s)
    let enemies = []
    for (local o = 0; o < b.sideCount; ++o) {
        if (o == s)
            continue
        let os = b.side(o)
        for (local k = 0; k < os.factionCount; ++k) {
            let n = os.faction(k)?.name
            if (n != null && enemies.indexof(n) == null)
                enemies.append(n)
        }
    }
    let D = ss?.deployed ?? 0
    let R = ss?.remaining ?? 0
    let E = ss?.enemyDeployed ?? 0
    let ER = ss?.enemyRemaining ?? 0
    let c = ::game.campaign()
    return {
        key, turn = c.turnNumber, year = c.year, x, y, kind = b.conflictType, auto = b.wasAutoResolved,
        place = placeOf(b), enemies,
        cw = {
            side = s, result = side.result, success = side.success, D, R, E, ER,
            odds = D > 0 ? E.tofloat() / D : 0.0, cost = D > 0 ? (D - R).tofloat() / D : 0.0, units = rows
        }
    }
}

U.onBattleEnd("battle_ledger", function(b) {
    let f = cwFaction()
    if (f == null)
        return
    local rec = null
    try {
        rec = build(b, f)
    }
    catch (e) {
        say($"build failed: {e}")
    }
    snap = {}
    live = {}
    if (rec == null)
        return
    say($"battle at {rec.place.shown} ({rec.x},{rec.y}) kind {rec.kind} result {rec.cw.result} odds {rec.cw.odds} cost {rec.cw.cost} units {rec.cw.units.len()} ({rec.cw.units.len() > 0 ? rec.cw.units[0].source : "-"})")
    foreach (sub in subs) {
        try {
            sub.fn(rec)
        }
        catch (e) {
            say($"{sub.name} failed: {e}")
        }
    }
})

::events.on("unloadCampaign", function(...) {
    snap = {}
    live = {}
})

return { onBattle, unitKey, stemOf, findUnit, isBgKey }
