// PARKED probe (2026-11-18). To rerun: copy to script/ss63/dev_hooks.nut, then delete the copy. AUTO=true tries to start a fight itself (did not work: attack orders accepted, no battle).
// TEMP PROBE (2026-11-18): do the HD battle cards get the native state / movement indicators (attacking, shooting,
// under fire, walking, running)? Campaign: relocates the first big army next to the nearest rebel field army and
// attacks it (Claude clicks Fight Battle). Battle: ends deployment, orders every rack unit at the closest enemy,
// and logs each card's state / movement / ammo whenever they change. Markers "RACKNUM". DELETE after testing.

let { cardManager } = require("game.ui")
let ui = require("game.ui")
let { abs, max } = require("math")

// false = log only (the user plays the battle). true = Claude's runs: pick a fight, end deployment, order attacks.
const AUTO = false
const MAX_LINES = 3000
local lines = 0
local frame = 0

function say(msg) {
    if (lines >= MAX_LINES)
        return
    lines++
    error($"RACKNUM f{frame} {msg}\n")
}

// --- campaign: pick a fight -----------------------------------------------------------------------------------------
local campFrame = 0
local attacked = false
local fightMine = null
local fightRebel = null
function pickFight() {
    campFrame++
    if (attacked || campFrame != 40)
        return
    attacked = true
    let me = ::game.localFaction()
    let rebels = ::game.campaign()?.factionByName("slave")
    if (me == null || rebels == null) {
        say("STAGE fight FAILED no faction")
        return
    }
    local mine = null
    for (local i = 0; i < me.characterCount; ++i) {
        let c = me.character(i)
        if ((c?.army?.unitCount ?? 0) >= 6 && c?.settlement == null) {
            mine = c
            break
        }
    }
    if (mine == null) {
        for (local i = 0; i < me.characterCount; ++i) {
            let c = me.character(i)
            if ((c?.army?.unitCount ?? 0) >= 6) {
                mine = c
                break
            }
        }
    }
    local best = null
    local bestD = 1000000
    for (local i = 0; i < rebels.characterCount; ++i) {
        let c = rebels.character(i)
        if (c?.army == null || c?.settlement != null || (c.army?.unitCount ?? 0) < 3)
            continue
        let d = (c.x - mine.x) * (c.x - mine.x) + (c.y - mine.y) * (c.y - mine.y)
        if (d < bestD) {
            bestD = d
            best = c
        }
    }
    if (best == null) {
        say("STAGE fight FAILED no rebel army")
        return
    }
    say($"mine {mine?.fullName} at {mine.x},{mine.y} units={mine.army.unitCount}; rebel at {best.x},{best.y} units={best.army.unitCount}")
    foreach (off in [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) {
        try {
            mine.relocate(best.x + off[0], best.y + off[1])
        }
        catch (e) {
            continue
        }
        if (abs(mine.x - best.x) <= 1 && abs(mine.y - best.y) <= 1)
            break
    }
    cardManager().selectedCharacter = mine
    say($"relocated to {mine.x},{mine.y}, mp={mine?.movementPoints}; rebel typeName={best?.typeName} fort={best?.fort}")
    fightMine = mine
    fightRebel = best
}

local battleSeen = false
function attackLater() {
    if (fightMine == null)
        return
    if (campFrame == 70) {
        try {
            ::game.camera.jumpTo(fightMine.x, fightMine.y)
        }
        catch (e) {
            say($"camera: {e}")
        }
    }
    if (campFrame == 90) {
        fightMine.movementPoints = max(80.0, fightMine.movementPointsPerTurn ?? 0.0)
        say($"mp now {fightMine.movementPoints}")
        let r = fightMine.army.attackArmy(fightRebel.army)
        say($"STAGE fight attackArmy={r} mine {fightMine.x},{fightMine.y} rebel {fightRebel.x},{fightRebel.y}")
    }
    if (campFrame == 200 && !battleSeen) {
        let units = []
        for (local i = 0; i < fightMine.army.unitCount; ++i)
            units.append(fightMine.army.unit(i))
        let r = fightMine.army.attackWith(units, fightRebel.x, fightRebel.y)
        say($"STAGE fight attackWith={r}")
    }
}

// --- battle ---------------------------------------------------------------------------------------------------------
local battleFrame = 0
local ordered = false
let last = {}
function battleProbe() {
    battleSeen = true
    frame++
    battleFrame++
    if (AUTO && battleFrame % 30 == 0 && !ordered) {
        let end = ui.element("end_deployment")
        if (end != null) {
            say($"pressing end_deployment -> {end.press()}")
        }
    }
    let cards = cardManager()
    let count = cards.rackCount
    if (AUTO && battleFrame == 200 && !ordered) {
        ordered = true
        local n = 0
        for (local i = 0; i < count; ++i) {
            let u = cards.rackUnit(i)
            if (u?.attackClosest(360.0, i % 2 == 0) ?? false)
                n++
        }
        say($"STAGE ordered {n}/{count} units to attackClosest")
    }
    foreach (at in [260, 340, 420, 560, 700, 900]) {
        if (battleFrame == at)
            say($"STAGE shot{at}")
    }
    for (local i = 0; i < count; ++i) {
        let f = cards.rackFace(i)
        let sig = $"state={f?.state?.picture} {f?.state?.width}x{f?.state?.height} fill={f?.stateFill} move={f?.movement?.picture} ammo={f?.ammo} battle={f?.battle} n={f?.number}"
        if (!(i in last) || last[i] != sig) {
            say($"[battle] card {i} {cards.rackUnit(i)?.type?.name} :: {sig}")
            last[i] <- sig
        }
    }
}

::events.on("campaignTick", function(...) {
    frame++
    if (AUTO) {
        pickFight()
        attackLater()
    }
})
::events.on("battleTick", @(...) battleProbe())
