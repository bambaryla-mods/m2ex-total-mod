// New-general posting (CORE module, 2026-12-10).
//
// A Commonwealth general who first appears inside a town that already has a governor (a son come of age, an adopted
// or married-in man, a Sejm officer) is sent to the nearest Commonwealth town without one, and the engine makes him
// its governor. A general who appears in a town nobody governs already governs it and stays. With no ungoverned town
// he stays too.
//
// How (probes 2026-12-10, script/dev/governor_probe_hooks.nut): Character.relocate alone takes him out WITHOUT his
// bodyguard (it stays in the old garrison), so the move is three steps, one job at a time:
//   1. Faction.splitArmy puts his bodyguard on a free tile beside the town as his own one-unit stack (a short walk;
//      the engine refuses some neighbours, so each is tried);
//   2. a moment after that walk has ended, relocate that stack beside the target town;
//   3. a normal move order into the town: entering a town with no governor makes him its governor.
// Runs only on the Commonwealth's own turn and never while a battle is pending. A general short of movement points
// waits for the next turn start; one still not moved a turn later is dropped.
//
// State (saved): ::persistent.posting = { queue = {label -> turn queued} }. The job in progress is not saved: a load
// in the middle of one leaves him in his own stack beside a town, and the queue entry is then dropped.

let U = require("ss63.util")

const FACTION = "commonwealth"
const STACK_MAX = 20
const MIN_MP = 10.0          // a one-tile step into a town costs a few points; a fresh general has the full pool
const SPLIT_TICKS = 300      // the split walk ended within 90 ticks in the probe
const SETTLE_TICKS = 60      // a move order given as the walk reaches its tile is refused (test 2026-12-10)
const RETRY_TICKS = 30
const TRIES = 5
const ENTER_TICKS = 400      // the step into the town took under 300

function say(msg) {
    error($"ss63.posting: {msg}\n")
}

function P() {
    return U.saved("posting", { queue = {} })
}

function turnNow() {
    return ::game.campaign()?.turnNumber ?? 0
}

function nameOf(ch) {
    return ch?.record?.shortName ?? "?"
}

let NEIGHBOURS = [[0, 1], [1, 0], [0, -1], [-1, 0], [1, 1], [-1, 1], [1, -1], [-1, -1]]

function freeTile(x, y) {
    let t = ::stratMap.tile(x, y)
    return t != null && t.isLand && !t.isImpassable && !t.hasSettlement && !t.hasArmy && !t.hasFort && !t.hasWatchtower
        && t.characterCount == 0
}

// a free land tile next to the town, or null
function besideTown(s) {
    foreach (d in NEIGHBOURS) {
        let x = s.tileX + d[0], y = s.tileY + d[1]
        if (freeTile(x, y))
            return [x, y]
    }
    return null
}

// the general's own town when he only visits it: it is the Commonwealth's, someone else governs it, his bodyguard is
// in its garrison and nobody besieges it. Otherwise null.
function postedFrom(ch) {
    if (ch == null || !ch.valid || !ch.isGeneral() || ch.bodyguard == null || ch.faction?.name != FACTION)
        return null
    let s = ch.settlement
    if (s == null || s.owner?.name != FACTION || s.governor == null || s.governor.index == ch.index)
        return null
    if ((s.siegeCount ?? 0) > 0 || s.army == null || ch.bodyguard.army?.index != s.army.index)
        return null
    let prov = ::stratMap.region(s.regionId)?.name
    if (prov != null && require("ss63.freeze").left($"sett:{prov}") > 0)
        return null              // the garrison is held in place (Rush, lair clearing): it does not let him go
    return s
}

// the nearest Commonwealth town or castle (no open outpost) with no governor, room for one more unit and no siege, or null
function nearestOpen(from) {
    let f = U.factionNamed(FACTION)
    if (f == null)
        return null
    local best = null, bestD = 0
    for (local i = 0; i < f.settlementCount; ++i) {
        let s = f.settlement(i)
        if (s == null || s.index == from.index || s.governor != null || (s.siegeCount ?? 0) > 0 || require("ss63.outposts").isOpen(s))
            continue
        if ((s.army?.unitCount ?? 0) >= STACK_MAX || besideTown(s) == null)
            continue
        let dx = s.tileX - from.tileX, dy = s.tileY - from.tileY
        let d = dx * dx + dy * dy
        if (best == null || d < bestD) {
            best = s
            bestD = d
        }
    }
    return best
}

// --- queue ---------------------------------------------------------------------------------------------------------

// allegiance.detect calls this for every general it sees for the first time
// a man sent to his place on purpose (Sejm officers, 2026-12-24) is never posted elsewhere
function keep(label) {
    let st = P()
    if (!("stay" in st))
        st.stay <- {}
    st.stay[label] <- true
    if (label in st.queue)
        st.queue.$rawdelete(label)
}

function queue(label) {
    if (label != null && label != "" && !(label in P().queue) && !(label in (P()?.stay ?? {})))
        P().queue[label] <- turnNow()
}

function drop(label) {
    if (label in P().queue)
        P().queue.$rawdelete(label)
}

// --- the job -------------------------------------------------------------------------------------------------------
local job = null   // { label, ch, target, stage (1 walk out, 2 settle + move in, 3 entering), tile, ticks, tries }

function finish(msg) {
    if (job != null) {
        say($"{nameOf(job.ch)}: {msg}")
        drop(job.label)
    }
    job = null
}

function start() {
    let st = P()
    foreach (label, turn in clone st.queue) {
        let ch = ::game.campaign()?.findCharacterByLabel(label)?.character
        let src = postedFrom(ch)
        if (src == null) {
            drop(label)            // not a visitor in a governed town (any more): nothing to do
            continue
        }
        let target = nearestOpen(src)
        if (target == null) {
            drop(label)
            continue
        }
        if ((ch.movementPoints ?? 0) < MIN_MP) {
            if (turnNow() > turn + 1)
                drop(label)        // waited a turn start and still cannot step: leave him where he is
            continue
        }
        // the engine refuses some free neighbours as the split's step out of the town (probe 2026-12-10: Beshbalik
        // took north, not south or east), so each one is tried
        local out = null
        foreach (d in NEIGHBOURS) {
            let x = src.tileX + d[0], y = src.tileY + d[1]
            if (out == null && freeTile(x, y) && ch.faction.splitArmy([ch.bodyguard], x, y) != null)
                out = [x, y]
        }
        if (out == null) {
            say($"{nameOf(ch)}: no way out of {src.name}")
            drop(label)
            continue
        }
        job = { label, ch, target, stage = 1, tile = out, ticks = 0, tries = 0 }
        say($"{nameOf(ch)}: leaves {src.name} for {target.name}")
        return
    }
}

function step() {
    let ch = job.ch
    if (!ch.valid || ch.bodyguard == null)
        return finish("gone before he arrived")
    job.ticks++
    if (job.stage == 1) {
        if ((ch.x != job.tile[0] || ch.y != job.tile[1]) && job.ticks < SPLIT_TICKS)
            return                                     // the split walk is still under way
        job.stage = 2
        job.ticks = 0
        return
    }
    if (job.stage == 2) {
        if (job.ticks < SETTLE_TICKS + job.tries * RETRY_TICKS)
            return
        local t = job.target
        if (t.governor != null || t.owner?.name != FACTION || (t.siegeCount ?? 0) > 0 || (t.army?.unitCount ?? 0) >= STACK_MAX)
            t = nearestOpen(t)                         // taken meanwhile: the next nearest from there
        if (t == null || besideTown(t) == null)
            return finish("no open town left, stays in the field")
        job.target = t
        // as with the split, not every neighbour is a legal step into the town: try each until the order is taken
        local moved = false
        foreach (d in NEIGHBOURS) {
            let x = t.tileX + d[0], y = t.tileY + d[1]
            if (!moved && freeTile(x, y) && ch.relocate(x, y))
                moved = ch.moveTo(t.tileX, t.tileY)
        }
        if (!moved) {
            if (++job.tries < TRIES)
                return
            return finish($"waits outside {t.name}: the move order was refused")
        }
        job.stage = 3
        job.ticks = 0
        return
    }
    let t = job.target
    if (t.governor?.index == ch.index)
        return finish($"governs {t.name}")
    if (job.ticks < ENTER_TICKS)
        return
    for (local i = 0; i < (t.characterCount ?? 0); ++i)
        if (t.character(i)?.index == ch.index && t.governor == null) {
            t.governor = ch
            return finish($"appointed to {t.name}")
        }
    finish($"did not reach {t.name}")
}

local ticks = 0
::events.on("campaignTick", function(...) {
    ++ticks
    if (job == null && (ticks % 20 != 0 || P().queue.len() == 0))
        return
    if (U.battlePending(null) || ::game.campaign()?.currentFaction?.name != FACTION)
        return
    try {
        if (job == null)
            start()
        else
            step()
    }
    catch (e) {
        say($"failed: {e}")
        if (job != null)
            drop(job.label)
        job = null
    }
})

::events.on("unloadCampaign", function(...) {
    job = null
})

return { queue, keep, postedFrom, nearestOpen }
