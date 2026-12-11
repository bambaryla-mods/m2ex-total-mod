// DEV (2026-11-22): only marks the map as up and the UI modules loaded, for a clean-launch log check. No game changes.
let U = require("ss63.util")
local t = 0
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (t < 0 || c == null || !U.mapUp())
        return
    if (++t == 200) {
        t = -1
        error("CLEAN: === DONE\n")
    }
})
