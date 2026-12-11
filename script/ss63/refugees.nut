// Elven / Orc / Eneidain Refugees (batch 2, user 2026-12-03): the Commonwealth's refugee companies open once an elven / orc
// faction has bordered the player (neighbours.nut, 2026-12-06; it was first contact before). The EDB lines
// (_session_tools/tw_build/batch2_recruit.py) require event_counter REFUGEE_ELF 1 / REFUGEE_ORC 1; this module sets them.
// Once open they stay open (counters are saved by the engine). Checked on map ready and at every Commonwealth turn start.

let U = require("ss63.util")
let N = require("ss63.neighbours")

const CW = "commonwealth"
let GATES = {
    REFUGEE_ELF = ["eldar", "galadhrim", "silvan", "lindon", "noldor"]
    REFUGEE_ORC = ["yrch", "goblins", "uruks", "ondonti", "scros", "tanarukk"]
    // Eneidain Refugees (2026-12-07, _session_tools/tw_build/eneidain_refugees.py): the Eneidain realms
    REFUGEE_ENEIDAIN = ["gondor", "arnor", "amroth"]
}

function say(msg) {
    error($"ss63.refugees: {msg}\n")
}

function check() {
    N.scan()
    let c = ::game.campaign()
    foreach (counter, facs in GATES) {
        if ((c.getEventCounter(counter) ?? 0) >= 1)
            continue
        foreach (f in facs)
            if (N.wasNeighbour(f)) {
                c.setEventCounter(counter, 1)
                say($"{counter} opened (bordered {f})")
                break
            }
    }
}

::events.on("FactionTurnStart", function(e) {
    if (e?.faction?.name != CW)
        return
    try {
        check()
    }
    catch (err) {
        say($"turn start failed: {err}")
    }
})

U.onMapReady("refugees", function() {
    try {
        check()
    }
    catch (err) {
        say($"map ready failed: {err}")
    }
})

return { check, GATES }
