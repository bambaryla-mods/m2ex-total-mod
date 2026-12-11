// DEV TEST (2026-11-22): a new Commonwealth general is schooled (and named) by the province he first appeared in only
// SCHOOL_DELAY (2) turns later, not at once. Copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete.
function say(msg) {
    error($"DELAYTEST: {msg}\n")
}

let U = require("ss63.util")
local done = false
local fails = 0

function check(name, ok, detail = "") {
    if (ok)
        say($"PASS {name}")
    else {
        fails++
        say($"FAIL {name} {detail}")
    }
}

function myTurnReady() {
    let c = ::game.campaign()
    return c != null && U.mapUp() && c.currentFaction?.id == ::game.localFaction()?.id && ::ui.canEndTurn()
}

function run() {
    let G = require("ss63.cw_generals")
    let f = U.factionNamed("commonwealth")
    let A = f.capital
    ::persistent.schools.prov[::stratMap.region(A.regionId).name] <- { s = "polonus", done = true }
    require("ss63.schools").applyHidden()
    let now = ::game.campaign().turnNumber

    let army = require("ss63.spawn").spawnNear(f, A.tileX, A.tileY, "Volunteer Infantry BG",
        { type = ::Enum.CharacterType.namedCharacter, family = false, age = 30, radius = 4 })
    let rec = army.leader.record
    let engineName = rec.displayName
    G.scan()
    let label = rec.label
    let due = ::persistent.cwGenerals?.due?[label]
    check("delay_not_at_once", G.schoolOf(rec) == null && rec.displayName == engineName, $"school {G.schoolOf(rec)} name {rec.displayName}")
    check("delay_recorded", due != null && due.id == "polonus" && due.turn == now + 2, $"{due?.id} {due?.turn} want {now + 2}")
    G.scan()
    check("delay_still_waiting", G.schoolOf(rec) == null)

    // two turns on: schooled by the province he appeared in, and named from its pool
    ::persistent.cwGenerals.due[label].turn = now
    G.scan()
    check("delay_schooled", G.schoolOf(rec) == "Polonus" && rec.displayName != engineName, $"school {G.schoolOf(rec)} name {rec.displayName}")
    check("delay_cleared", !(label in ::persistent.cwGenerals.due) && (label in ::persistent.cwGenerals.seen))
    army.leader.kill()
    say($"=== DONE fails={fails}")
}

::events.on("campaignTick", function(...) {
    if (done || !myTurnReady())
        return
    done = true
    try {
        run()
    }
    catch (e) {
        say($"ERROR {e}")
        say($"=== DONE fails=error")
    }
})
