// Reward units (TESTWUP phase 3, 2026-11-27; docs/superpowers/specs/2026-11-27-testwup-phase3-design.md).
// give(types, n, army, x, y, why): n units drawn at random from `types` for the Commonwealth. They fill `army` while it is
// valid and has room (< 20 units); the rest go to the garrison of the Commonwealth settlement nearest (x, y). Types the
// game does not know are skipped. Creation runs in U.whenSafe (rewards can fire inside PostBattle). Returns the display
// names of the units that will be given (decided now, created when safe).
let U = require("ss63.util")

const CW = "commonwealth"
const MAX_STACK = 20

function say(msg) {
    error($"ss63.reward_units: {msg}\n")
}

local seed = 0
function rnd(n) {
    if (seed == 0) {
        local s = 9137
        try { s = s ^ ::clock().tointeger() } catch (_e) {}
        try { s = s ^ ((::game.campaign()?.turnNumber ?? 0) * 7919) } catch (_e) {}
        seed = s == 0 ? 1 : s
    }
    seed = (seed * 1103515245 + 12345) & 0x7fffffff
    return (seed >> 8) % n
}

function cheb(ax, ay, bx, by) {
    let dx = ax - bx
    let dy = ay - by
    let adx = dx < 0 ? -dx : dx
    let ady = dy < 0 ? -dy : dy
    return adx > ady ? adx : ady
}

// Commonwealth towns and castles (no open outposts), nearest to (x, y) first
function townsByDistance(f, x, y) {
    let out = []
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s != null && !require("ss63.outposts").isOpen(s))
            out.append({ s, d = cheb(x, y, s.tileX, s.tileY) })
    }
    out.sort(@(a, b) a.d <=> b.d)
    return out.map(@(e) e.s)
}

// the nearest town whose garrison has room takes the unit; true when placed
function toTown(towns, t) {
    foreach (s in towns) {
        let g = s.army ?? s.createGarrisonArmy()
        if (g != null && g.unitCount < MAX_STACK && g.createUnit(t, 0, 0, 0, -1) != null)
            return true
    }
    return false
}

function create(f, picks, army, x, y, why, onDone = null) {
    local inArmy = 0
    local inTown = 0
    let towns = townsByDistance(f, x, y)
    foreach (t in picks) {
        if (army != null && army.valid && army.unitCount < MAX_STACK && army.createUnit(t, 0, 0, 0, -1) != null) {
            inArmy++
            continue
        }
        if (toTown(towns, t))
            inTown++
        else
            say($"{why}: no room for {t} in any Commonwealth town")
    }
    say($"{why}: {inArmy} in the army, {inTown} in a town")
    if (onDone != null) {
        try { onDone(inArmy + inTown, picks.len()) } catch (e) { say($"{why}: onDone failed: {e}") }
    }
}

// onDone(placed, wanted), optional: called once the units have been created (knightly orders refund what found no room)
function give(types, n, army, x, y, why, onDone = null) {
    let f = U.factionNamed(CW)
    if (f == null)
        return []
    let known = types.filter(@(t) ::units.get(t) != null)
    if (known.len() < types.len())
        say($"{why}: unknown unit types skipped: {", ".join(types.filter(@(t) ::units.get(t) == null))}")
    if (known.len() == 0 || f.settlementCount == 0 && (army == null || !army.valid)) {
        say($"{why}: nothing to give (no known type or nowhere to put it)")
        return []
    }
    let picks = []
    for (local i = 0; i < n; ++i)
        picks.append(known[rnd(known.len())])
    U.whenSafe("reward_units", @() create(f, picks, army, x, y, why, onDone), army)
    return picks.map(@(t) ::units.get(t)?.displayName ?? t)
}

// make(army) -> Unit? in the garrison of the Commonwealth settlement nearest (x, y) that has room (company_survival)
function toNearestTown(f, x, y, make) {
    foreach (s in townsByDistance(f, x, y)) {
        let g = s.army ?? s.createGarrisonArmy()
        if (g != null && g.unitCount < MAX_STACK) {
            let u = make(g)
            if (u != null)
                return u
        }
    }
    return null
}

return { give, toNearestTown, townsByDistance }
