// A general's company outlives him (2026-11-27, user; docs/superpowers/specs/2026-11-27-wish-company-design.md).
// When a Commonwealth general dies a natural death inside a stack, the engine keeps his company (a captain takes over).
// When he dies ALONE, the army and the company vanish. keep(d) - called by annals.nut for every natural death, with
// d.company = { type, men, exp, armour, name, x, y } recorded at characterDied - recreates the company in the garrison
// of the nearest Commonwealth settlement with room, unless a unit of that name still exists. Returns nothing; the
// creation runs in U.whenSafe a few ticks later.
let U = require("ss63.util")

const CW = "commonwealth"

function say(msg) {
    error($"ss63.company_survival: {msg}\n")
}

// label -> { type, men, exp, armour, name } of every Commonwealth general's company. At characterDied the engine has
// already detached the bodyguard, so annals.nut reads it from here (refreshed at the Commonwealth's turn start and end,
// and when the map opens; deaths come at turn boundaries, so the snapshot is at most a turn old).
let snap = {}
function snapshot() {
    let f = U.factionNamed(CW)
    if (f == null)
        return
    snap.clear()
    let labels = require("ss63.labels")
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        for (local k = 0; k < (a?.unitCount ?? 0); ++k) {
            let u = a.unit(k)
            let g = u?.general
            if (g == null || (u.name ?? "") == "")
                continue
            try {
                let l = labels.ensureLabel(g.record)
                if (l != "")
                    snap[l] <- { type = u.type.name, men = u.soldiers, exp = u.experience ?? 0, armour = u.armourLevel ?? 0, name = u.name }
            } catch (_e) {}
        }
    }
}
function companyOf(label) {
    try {
        if (require("ss63.legions").wasLegatus(label))   // a Legatus sent home takes his company with him (2026-12-03)
            return null
    }
    catch (_e) {}
    return snap?[label]
}
::events.on("FactionTurnStart", function(e) { if (e?.faction?.name == CW) snapshot() })
::events.on("FactionTurnEnd", function(e) { if (e?.faction?.name == CW) snapshot() })
U.onMapOpen("company_survival", snapshot)

function exists(f, name) {
    for (local i = 0; i < f.armyCount; ++i) {
        let a = f.army(i)
        for (local k = 0; k < (a?.unitCount ?? 0); ++k)
            if (a.unit(k)?.name == name)
                return true
    }
    return false
}

function keep(d) {
    let c = d?.company
    if (c == null || c.name == "" || ::units.get(c.type) == null)
        return
    U.whenSafe("company_survival", function() {
        let f = U.factionNamed(CW)
        if (f == null || exists(f, c.name))
            return
        let u = require("ss63.reward_units").toNearestTown(f, c.x, c.y,
            @(g) g.createUnit(c.type, c.exp, c.armour, 0, c.men))
        if (u == null) {
            say($"{c.name}: no Commonwealth town with room, the company is lost")
            return
        }
        u.name = c.name
        say($"{c.name} ({c.type}, {c.men} men, exp {c.exp}) kept in {u.army?.inSettlement()?.name ?? "a garrison"}")
    })
}

return { keep, snapshot, companyOf }
