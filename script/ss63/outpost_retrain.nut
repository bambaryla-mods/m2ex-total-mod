// Retraining of knightly orders in monasteries and of legions on mustering grounds (CORE module, 2026-12-18;
// docs/superpowers/specs/2026-12-18-outposts-design.md). Retrain-only recruitment pools on the two hidden marker buildings:
// the game's own Retrain tab offers the damaged units, at its own price, and nothing new can be recruited. A unit keeps its
// name and chevrons (probe 2026-12-18). The building database is not saved, and it outlives a loaded save in the same
// session: install() looks at what is there before it adds.

let U = require("ss63.util")
let RL = require("ss63.legion_rules")

const POOL = 4.0     // units at once, and back again every turn
const RECRUIT_LIST = 1     // of a level's three capability lists
const WHO = "factions { commonwealth, }"

function orderUnits() {
    let out = {}
    foreach (o in require("ss63.orders_data").ORDERS)
        foreach (u in o.units)
            out[u] <- true
    foreach (u in require("ss63.chronicle_data").WISH_UNITS)     // the Oathkeepers: no order to buy, but one to retrain (user 2026-12-24)
        out[u] <- true
    return out
}

function legionUnits() {
    let out = {}
    foreach (line in RL.LINES)
        foreach (tier in RL.TIERS)
            foreach (role in RL.ROLES)
                out[RL.unitType(line, tier, role)] <- true
    return out
}

function fill(chain, types) {
    let level = ::buildings.level(::buildings.byName(chain), 0)
    let there = {}
    for (local i = 0; i < ::buildings.capabilityCount(level, RECRUIT_LIST); ++i)
        there[::buildings.capabilityPayload(::buildings.capability(level, RECRUIT_LIST, i))] <- true
    local n = 0
    foreach (t, _ in types) {
        let i = ::units.indexOf(t)
        if (i < 0 || i in there)
            continue
        if (::buildings.addRecruitPool(level, i, POOL, POOL, POOL, 0, true, WHO) != null)
            n++
        else
            error($"ss63.outpost_retrain: {chain}: {t} refused\n")
    }
    return n
}

// pools added: 0 when all are there
function install() {
    return fill("outpost_monastery", orderUnits()) + fill("outpost_muster", legionUnits())
}

U.onMapReady("outpost_retrain", function() {
    try { install() } catch (e) { error($"ss63.outpost_retrain: {e}\n") }
})

return { install }
