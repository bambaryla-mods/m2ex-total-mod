// DEV (2026-12-03): puts the King's Legion settle window, then the Chronicle's Reigns page, on screen for screenshots.
// THROWAWAY SAVE. Logs "LEGSHOT settle" and "LEGSHOT reigns" when each is up, "LEGSHOT DONE" at the end.
let U = require("ss63.util")

function say(msg) {
    error($"LEGSHOT {msg}\n")
}

local ticks = 0
::events.on("campaignTick", function(...) {
    if (!U.mapUp())
        return
    ++ticks
    try {
        if (ticks == 250) {
            let LG = require("ss63.legions")
            let k = U.factionNamed("commonwealth").leader
            let sch = U.saved("schools", { prov = {} })
            local n = 0
            for (local i = 0; i < ::stratMap.regionCount() && n < 3; ++i) {
                let r = ::stratMap.region(i)
                if (r != null && r.faction?.name == "commonwealth" && r.settlement != null) {
                    sch.prov[r.name] <- { s = "polonus", done = true }
                    n++
                }
            }
            if (require("ss63.cw_generals").schoolOf(k) == null)
                require("ss63.schools").learn(k, "polonus", null)
            let st = LG.state()
            st.pending = null
            st.done = {}
            st.active = []
            LG.onCrowned(k, "heir", { rank = 4 })
            foreach (i in [0, 1, 2])
                LG.setCount(1, "Professional", "Heavy Cavalry", 1)
            LG.muster()
            let L = st.active.top()
            L.wins = 9
            L.losses = 1
            L.raised = ::game.campaign().turnNumber - 20
            LG.turnTick()
            LG.setShare(0, 10)
            require("ss63.legion_window").openSettle()
        }
        if (ticks == 330)
            say("settle")
        if (ticks == 900) {
            let LW = require("ss63.legion_window")
            if (LW.isOpen())
                require("ss63.legions").settle()
            require("ss63.chronicle_book").openBook("reigns")
        }
        if (ticks == 980) {
            say("reigns")
            say("DONE")
        }
    }
    catch (e) {
        say($"error {e}")
        say("DONE")
    }
})
