// PARKED experiment (2026-11-30): can Tile.setDevastationLevel clear an orphaned scorched tile (Kurgan)?
// Runs on a COPY of a save (claude_devastation.sav); never saves. Copy to script/ss63/dev_hooks.nut, delete after.
function say(msg) {
    error($"DEVLEVEL: {msg}\n")
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    try {
        local picked = []
        for (local x = 1440; x <= 1487 && picked.len() < 3; ++x) {
            let t = ::stratMap.tile(x, 829)
            if (t != null && t.isScorched && ::stratMap.region(t.regionId)?.name == "Kurgan_Province")
                picked.append(t)
        }
        foreach (i, t in picked) {
            say($"tile {t.x},{t.y}: scorched {t.isScorched} level {t.devastationLevel}")
            if (i == 0) {
                say($"  set 0 -> {t.setDevastationLevel(0)}: scorched {t.isScorched} level {t.devastationLevel}")
            }
            else if (i == 1) {
                say($"  set 1 -> {t.setDevastationLevel(1)}: scorched {t.isScorched} level {t.devastationLevel}")
                say($"  set 0 -> {t.setDevastationLevel(0)}: scorched {t.isScorched} level {t.devastationLevel}")
            }
        }
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
