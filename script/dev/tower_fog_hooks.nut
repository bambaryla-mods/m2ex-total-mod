// DEV (2026-11-22): range 20 at a Commonwealth watchtower (TOWERFOG: A), then 32 (TOWERFOG: B), for two screenshots.
let U = require("ss63.util")
local t = 0
local tw = null
::events.on("campaignTick", function(...) {
    let c = ::game.campaign()
    if (t < 0 || c == null || !U.mapUp() || c.currentFaction?.id != ::game.localFaction()?.id || !::ui.canEndTurn())
        return
    ++t
    try {
        if (t == 60) {
            let f = U.factionNamed("commonwealth")
            for (local i = 0; i < f.watchtowerCount && tw == null; ++i)
                tw = f.watchtower(i)
            ::game.setWatchtowerRange(20)
            ::game.camera.moveTo(tw.x, tw.y)
            error($"TOWERFOG: A tower at {tw.x},{tw.y} of {f.watchtowerCount}\n")
        }
        else if (t == 400) {
            ::game.setWatchtowerRange(32)
            error("TOWERFOG: B\n")
        }
        else if (t == 700) {
            t = -1
            error("TOWERFOG: === DONE\n")
        }
    }
    catch (e) {
        t = -1
        error($"TOWERFOG: ERROR {e}\n")
        error("TOWERFOG: === DONE\n")
    }
})
