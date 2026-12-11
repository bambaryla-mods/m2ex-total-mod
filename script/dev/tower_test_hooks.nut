// DEV TEST (2026-11-22) for the watchtower research (Task 4 of 2026-11-22-sejm-prices-generals-watchtowers-plan.md).
// To run: copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete the copy. Logs TOWERTEST: lines.
function say(msg) {
    error($"TOWERTEST: {msg}\n")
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
    let W = require("ss63.watchtower_range")
    let R = require("ss63.research")
    let D = require("ss63.research_data")
    let st = ::persistent.research
    let savedSteps = clone st.steps
    let savedActive = st.active

    let ids = D.proposals.map(@(p) p.id)
    check("tower_proposals", ids.indexof("rom_beacons") != null && ids.indexof("bri_lookouts") != null, $"{ids.len()}")

    st.steps = {}
    check("tower_base", W.apply() == 20)
    st.steps = { rom_beacons = 1 }
    check("tower_one", W.apply() == 23 && R.steps("rom_beacons") == 1)
    st.steps = { rom_beacons = 2, bri_lookouts = 2 }
    check("tower_max", W.apply() == 32)
    st.steps = { rom_beacons = 5, bri_lookouts = 5 }
    check("tower_cap", W.apply() == 32)

    // completing a step raises the range at once
    st.steps = {}
    W.apply()
    let now = ::game.campaign().turnNumber
    st.active = { id = "rom_beacons", school = "romanus", cost = "E", startTurn = now - 1, endTurn = now }
    R.complete()
    check("tower_complete", R.steps("rom_beacons") == 1 && W.lastApplied() == 23, $"steps {R.steps("rom_beacons")} range {W.lastApplied()}")

    st.steps = savedSteps
    st.active = savedActive
    W.apply()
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
