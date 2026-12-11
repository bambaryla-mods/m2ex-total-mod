// DEV (2026-11-22): opens the Sejm window on a fake terms motion (price "tax", sizes 1-3) with one running Sejm price,
// for a screenshot. Copy to script/ss63/dev_hooks.nut, launch with autoload_test.lua, delete after.
let U = require("ss63.util")
local done = false
local wait = 0
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (done || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    if (++wait < 60)
        return
    done = true
    try {
        let S = require("ss63.sejm")
        let f = U.factionNamed("commonwealth")
        ::persistent.schools.prov[::stratMap.region(f.capital.regionId).name] <- { s = "burgher", done = true }
        require("ss63.schools").applyHidden()
        let now = c.turnNumber
        let rid = S.voters()[0]
        ::persistent.sejm.motion = { boon = "build", raised = now - 2, halves = [[rid]], votes = { [rid] = { yes = true, p = 1.0, school = "burgher" } },
            state = "terms", decider = "burgher", maxSize = 3, termsUntil = now + 2, price = "tax" }
        require("ss63.prices").charge("sejm", "burgher", "order", 3)
        require("ss63.sejm_window").openWindow()
        error("SEJMUI: === DONE\n")
    }
    catch (e) {
        error($"SEJMUI: ERROR {e}\n")
        error("SEJMUI: === DONE\n")
    }
})
