// PARKED experiment (2026-11-30): does a negative Region.devastatedTileCount clear orphaned scorch (Kurgan)?
// Runs on a COPY of a save (claude_devastation.sav); never saves. Copy to script/ss63/dev_hooks.nut, delete after.
function say(msg) {
    error($"DEVNEG: {msg}\n")
}

function scorched(name) {
    local n = 0
    for (local x = 1380; x <= 1640; ++x)
        for (local y = 690; y <= 960; ++y) {
            let t = ::stratMap.tile(x, y)
            if (t != null && t.isScorched && ::stratMap.region(t.regionId)?.name == name)
                n++
        }
    return n
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    let k = ::stratMap.findRegion("Kurgan_Province")
    say($"before: count {k.devastatedTileCount} scorched {scorched("Kurgan_Province")}")
    foreach (v in [-1, -255, -2304]) {
        try {
            k.devastatedTileCount = v
            say($"write {v}: count {k.devastatedTileCount} scorched {scorched("Kurgan_Province")}")
        }
        catch (e) {
            say($"write {v} threw: {e}")
        }
    }
    say("done")
})
