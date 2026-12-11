// PARKED experiment (2026-11-30): does Region.devastatedTileCount wrap at 256, and can a write clear orphaned scorch?
// Runs on a COPY of a save (claude_devastation.sav); never saves. Copy to script/ss63/dev_hooks.nut, delete after.
function say(msg) {
    error($"DEVWRAP: {msg}\n")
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

function show(name, what) {
    let r = ::stratMap.findRegion(name)
    say($"{name} {what}: count {r.devastatedTileCount} scorched {scorched(name)} fertile {r.fertileTileCount}")
}

local tick = 0
local done = false

::events.on("campaignTick", function(...) {
    if (done || ++tick < 120)
        return
    done = true
    try {
        // 1. a clean big province: does a write above 255 wrap?
        let ishim = ::stratMap.findRegion("Ishim_Province")
        show("Ishim_Province", "before")
        ishim.devastatedTileCount = 300
        show("Ishim_Province", "after write 300")
        ishim.devastatedTileCount = 255
        show("Ishim_Province", "after write 255")
        ishim.devastatedTileCount = 0
        show("Ishim_Province", "after write 0")
        // 2. an orphaned province: can grow-then-shrink clear old scorch?
        let k = ::stratMap.findRegion("Kurgan_Province")
        show("Kurgan_Province", "before")
        k.devastatedTileCount = 255
        show("Kurgan_Province", "after write 255")
        k.devastatedTileCount = 0
        show("Kurgan_Province", "after write 0")
        say("done")
    }
    catch (e) {
        say($"failed: {e}")
    }
})
