// Undead collapse (2026-11-30, kept alone on 2026-12-01 when the battle doctrines were dropped).
//   An undead unit (any EDU type the undead faction owns, battle_roster_data.nut, whoever fields it, player included)
//   that routs falls dead on the spot, all but one man, who flees. The killing goes through soldiersInBattle (the
//   engine's casualty path, lands a second or so later); Unit.kill() in battle crashes the game, and so did writing 0
//   here (2026-12-14, Tomb Skeleton Horsemen: riders still followed a route the engine had dropped with the unit).
//   Elite undead keep lock_morale in the EDU and never rout.
// Not a UI module: event handlers only, no saved state. Per-battle state lives in B and is rebuilt for each battle.

let RD = require("ss63.battle_roster_data")
let battleApi = require("game.battle")

const POLL_SECS = 0.5      // battle seconds between checks
const SCAN_SECS = 20.0     // armies are re-read this often (reinforcements arrive mid-battle)
const PHASE_CONFLICT = 5   // Battle.phase: conflict
const SURVIVORS = 1        // men left alive in a collapsed unit; never 0 (crash, see above)

function say(msg) {
    error($"ss63 undead: {msg}\n")
}

function isUndeadType(typeName) {
    return typeName != null && (typeName in RD.undead)
}

local B = null   // { battle, lastT, nextPoll, nextScan, undead = { key -> { u, faction } }, collapsed = {}, broken }

function unitKey(u) {
    return $"{u.index}:{u.generation}"
}

function scan(b) {
    for (local i = 0; i < (b.sideCount ?? 0); ++i) {
        let side = b.side(i)
        for (local j = 0; j < (side?.armyCount ?? 0); ++j) {
            let army = side.armySlot(j)?.army
            if (army == null || !army.valid)
                continue
            for (local k = 0; k < (army.unitCount ?? 0); ++k) {
                let u = army.unit(k)
                if (u == null || !isUndeadType(u.type?.name))
                    continue
                let key = unitKey(u)
                if (!(key in B.undead))
                    B.undead[key] <- { u, faction = army.faction?.name }
            }
        }
    }
}

function collapse() {
    let routing = ::Enum.UnitMorale.routing
    foreach (key, e in B.undead) {
        if (key in B.collapsed)
            continue
        let u = e.u
        if (!u.valid || u.isDead)
            continue
        let men = u.soldiersInBattle ?? 0
        if (men <= SURVIVORS || u.morale != routing)
            continue
        B.collapsed[key] <- true
        u.soldiersInBattle = SURVIVORS
        say($"collapse {u.type?.name} ({e.faction}) men={men}")
    }
}

::events.on("battleTick", function(...) {
    let b = battleApi.current()
    if (b == null)
        return
    let phase = b.phase ?? 0
    let t = (b.secondsPassed ?? 0.0).tofloat()
    // A new battle: the engine reuses the Battle object between battles, so a rewinding clock counts too.
    if (B == null || B.battle.index != b.index || B.battle.generation != b.generation || t + 1.0 < B.lastT)
        B = { battle = b, lastT = 0.0, nextPoll = 0.0, nextScan = 0.0, undead = {}, collapsed = {}, broken = false }
    B.lastT = t
    if (B.broken || phase != PHASE_CONFLICT || t < B.nextPoll)
        return
    B.nextPoll = t + POLL_SECS
    try {
        if (t >= B.nextScan) {
            B.nextScan = t + SCAN_SECS
            scan(b)
        }
        collapse()
    }
    catch (e) {
        B.broken = true
        say($"stopped for this battle: {e}")
    }
})

::events.on("campaignTick", function(...) {
    if (B != null)
        B = null
})

::events.on("BattleConflictPhaseCommenced", function(...) {
    B = null
})

return { isUndeadType }
