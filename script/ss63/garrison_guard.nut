// Garrison guard (2026-12-16): keeps an AI turn from freezing on a garrison that has a commander.
// A general inside a town or fort normally commands nothing: his bodyguard is a unit of the unled garrison. If he is
// attached as its commander, the AI's do_turn asserts "Found a garrison which has a general - this should never happen"
// and starts over every frame, so the faction's turn never ends (turns 60 and 61: Khorgor of the Gnawing Swarm, a Cut
// the Root camp in a fort by Magdeburg).
// Likely reason: the AI orders him out and he cannot take the step, because evil_marches.pinAmbushes holds the camp at 0
// movement. Detaching him ended the turn once (turn 60); on turn 61 the AI attached him again at once. So: detach him
// first, and if he is back in command in the same turn, stand the whole stack on a free tile beside the fort. Pinned
// stacks in the open have never frozen a turn; the empty fort is packed up by fort_teardown.
// Only the AI faction whose turn it is, and only when the same stack is seen that way on two looks in a row: the engine
// may pass through this state for a moment while an army walks in or out.
// Not a UI module: no saved state.

let U = require("ss63.util")

const LOOK_EVERY = 30   // campaign ticks between two looks
const RING_MAX = 3

local ticks = 0
local seen = {}         // "army index:generation" of the last look
local turnOf = ""       // the faction turn `detached` belongs to
local detached = {}     // stacks already detached once this faction turn

function say(msg) {
    error($"ss63.garrison_guard: {msg}\n")
}

function freeTile(x, y) {
    let t = ::stratMap.tile(x, y)
    return t != null && t.isLand && !t.isImpassable && !t.hasSettlement && !t.hasArmy && !t.hasFort && !t.hasWatchtower
        && t.characterCount == 0
}

// Stand a fort's garrison in the open with `ch` at its head. He has to command the stack, or relocate takes him out
// alone (start_move.nut, posting.nut). Returns true when he is out.
function marchOut(ch) {
    let fort = ch?.fort
    let army = fort?.army
    if (army == null || ch.bodyguard?.army?.index != army.index)
        return false
    if (ch.army == null)
        ch.army = army
    let x = ch.x, y = ch.y
    for (local r = 1; r <= RING_MAX; ++r)
        for (local dx = -r; dx <= r; ++dx)
            for (local dy = -r; dy <= r; ++dy) {
                if ((dx != r && dx != -r && dy != r && dy != -r) || !freeTile(x + dx, y + dy))
                    continue
                let ok = ch.relocate(x + dx, y + dy)
                say($"{ch.record?.shortName} ({ch.record?.label}) marched out of the fort at {x},{y}: {ok}, now at {ch.x},{ch.y} with {ch.army?.unitCount} units, in fort {ch.fort != null}")
                if (ok && ch.fort == null)
                    return true
            }
    return false
}

function look() {
    let before = seen
    seen = {}
    let C = ::game.campaign()
    let f = C?.currentFaction
    if (f == null || f.name == ::game.localFaction()?.name || U.battlePending(null))
        return
    let now = $"{C.turnNumber}:{f.name}"
    if (now != turnOf) {
        turnOf = now
        detached = {}
    }
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        if (a == null || !a.valid || a.isNavy || a.leader == null || U.battlePending(a))
            continue
        if (a.inFort() == null && a.inSettlement() == null)
            continue
        let ch = a.leader
        let guard = ch.bodyguard?.army
        if (guard == null || guard.index != a.index)
            continue   // his men are not in this garrison: detaching him would strand him
        let key = $"{a.index}:{a.generation}"
        if (key in detached) {
            if (detached[key] == "out")
                continue   // tried everything
            if (a.inFort() != null) {
                detached[key] = "out"
                if (!marchOut(ch))
                    say($"{f.name}: {ch.record?.shortName} could not be marched out at {a.tileX},{a.tileY}")
                return   // the army list may have changed
            }
        }
        if (!(key in before)) {
            seen[key] <- true
            continue
        }
        ch.army = null
        if (!(key in detached))
            say($"{f.name}: {ch.record?.shortName} ({ch.record?.label}) commanded the garrison at {a.tileX},{a.tileY}, detached: {a.leader == null}")
        detached[key] <- "once"
    }
}

::events.on("campaignTick", function(...) {
    if (++ticks < LOOK_EVERY)
        return
    ticks = 0
    try {
        look()
    }
    catch (e) {
        seen = {}
        say($"look failed: {e}")
    }
})

::events.on("unloadCampaign", function(...) {
    ticks = 0
    seen = {}
    detached = {}
    turnOf = ""
})

return { look, marchOut }
