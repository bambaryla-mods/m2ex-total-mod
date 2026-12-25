// DEV (2026-12-14): saves a fresh campaign as claude_agreements_test for the Foreign Legion Agreements tests.
let U = require("ss63.util")
local t = 0
::events.on("campaignTick", function(...) {
    if (t < 0 || ::game.campaign() == null || !U.mapUp())
        return
    if (++t < 400)
        return
    let ok = ::game.save("claude_agreements_test")
    error($"AGR: save -> {ok}\n")
    if (ok) {
        t = -1
        error("AGR: === DONE\n")
    }
    else
        t = 300
})
